from contextlib import ExitStack, redirect_stderr, redirect_stdout
import ctypes
import errno
import hashlib
from io import StringIO
import os
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from alice_sdv_sdi import termux_cli
from alice_sdv_sdi.wav_adapter import _header
from mata.streaming import read_audio


class LocalCLI(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = self.root / "output"
        self.output.mkdir(mode=0o700)
        self.job = self.root / "job.json"
        self.frames = 4099
        self.pairs = {"mix": (8, -10), "rr_b": (2, -3), "rr_a": (4, -6),
                      "rr_d": (1, -2), "k_e": (3, -8), "k_c": (2, -1), "k_d": (4, -6)}
        self.paths = {sid: self.root / f"{sid} original.wav" for sid in self.pairs}
        for sid, (left, right) in self.pairs.items():
            self.write(sid, left, right)
        self.job.write_text(json.dumps({sid: p.name for sid, p in self.paths.items()}))

    def write(self, sid, left, right, frames=None):
        if frames is None:
            frames = self.frames
        body = struct.pack("<ff", left, right) * frames
        self.paths[sid].write_bytes(_header(len(body)) + body)

    def invoke(self, mode):
        return subprocess.run(
            [sys.executable, "-S", "-m", "alice_sdv_sdi.termux_cli", mode,
             "--job", str(self.job), "--output", str(self.output)],
            capture_output=True, text=True, timeout=20,
        )

    def test_prepare_and_check_without_third_party_packages(self):
        for mode in ("prepare", "check"):
            with self.subTest(mode=mode):
                result = self.invoke(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["phase_fidelity"], "NOT_VERIFIED")
                self.assertEqual(report["acoustic_alignment"], "NOT_VERIFIED")
                self.assertEqual(report["inputs"]["mix"]["sha256"],
                                 hashlib.sha256(self.paths["mix"].read_bytes()).hexdigest())
                self.assertEqual(set(report["routes"]), {"rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d"})
        self.assertFalse(list(self.output.iterdir()))

    def test_run_four_formulas_and_no_overwrite(self):
        before = {sid: path.read_bytes() for sid, path in self.paths.items()}
        result = self.invoke("run")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = {"SDV_rr-b.wav": (6, -7), "SDV_rr-a-minus-d.wav": (5, -6),
                    "SDI_k-e.wav": (5, -2), "SDI_k-c-plus-d.wav": (2, -3)}
        self.assertEqual({p.name for p in self.output.iterdir()}, expected.keys())
        for name, pair in expected.items():
            blocks = []
            observed = read_audio(self.output / name, lambda block: blocks.extend(block.frames()))
            self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                              observed.info.channels, observed.info.frames), ("FLOAT", 44100, 2, self.frames))
            self.assertEqual(blocks, [pair] * self.frames)
        outputs = {p.name: p.read_bytes() for p in self.output.iterdir()}
        result = self.invoke("run")
        self.assertEqual(result.returncode, 1)
        self.assertIn("output already exists", result.stderr)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, outputs)
        self.assertEqual({sid: path.read_bytes() for sid, path in self.paths.items()}, before)

    def invoke_shared(self, *, failure=None, race=False):
        shared_root = self.root / "emulated"
        self.output = shared_root / "0" / "Download" / "Resultados_RR-MK"
        self.output.mkdir(parents=True, exist_ok=True)
        self.output.chmod(0o775)
        home = self.root / "home"
        home.mkdir(exist_ok=True)
        stderr = StringIO()
        atomic = termux_cli._atomic_publish
        libc = ctypes.CDLL(None, use_errno=True)
        with ExitStack() as stack:
            stack.enter_context(patch.object(termux_cli, "_EMULATED_STORAGE", shared_root))
            stack.enter_context(patch.object(atomic, "_android", return_value=True))
            stack.enter_context(patch.object(Path, "home", return_value=home))
            stack.enter_context(patch.object(ctypes, "CDLL", return_value=libc))
            stack.enter_context(redirect_stdout(StringIO()))
            stack.enter_context(redirect_stderr(stderr))
            if failure == "permission":
                stack.enter_context(patch.object(atomic, "_probe", side_effect=PermissionError(
                    errno.EACCES, os.strerror(errno.EACCES), self.output)))
            if failure == "unsupported":
                stack.enter_context(patch.object(atomic, "_probe", side_effect=OSError(
                    errno.EOPNOTSUPP, os.strerror(errno.EOPNOTSUPP), self.output)))
            if failure == "space":
                real_fsync = os.fsync

                def sync(fd):
                    if ".alice-delivery-" in os.readlink(f"/proc/self/fd/{fd}"):
                        os.ftruncate(fd, 1)
                        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
                    real_fsync(fd)

                stack.enter_context(patch.object(os, "fsync", side_effect=sync))
            if race:
                move = atomic._native_rename()

                def occupy_then_move(source, target):
                    if target.suffix == ".wav":
                        target.write_bytes(b"another writer")
                    move(source, target)

                stack.enter_context(patch.object(atomic, "_native_rename", return_value=occupy_then_move))
            status = termux_cli.main(["run", "--job", str(self.job), "--output", str(self.output)])
        self.assertEqual(list(home.iterdir()), [])
        return status, stderr.getvalue()

    def test_shared_output_publishes_the_same_four_wavs(self):
        private = self.invoke("run")
        self.assertEqual(private.returncode, 0, private.stderr)
        expected = {p.name: p.read_bytes() for p in self.output.iterdir()}
        self.assertEqual(len(expected), 4)
        originals = {sid: p.read_bytes() for sid, p in self.paths.items()}
        status, error = self.invoke_shared()
        self.assertEqual(status, 0, error)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, expected)
        status, error = self.invoke_shared()
        self.assertEqual(status, 1, error)
        self.assertIn("output already exists", error)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, expected)
        self.assertEqual({sid: p.read_bytes() for sid, p in self.paths.items()}, originals)

    def test_shared_output_rejects_permission_and_unsupported_mount(self):
        for failure in ("permission", "unsupported"):
            with self.subTest(failure=failure):
                status, error = self.invoke_shared(failure=failure)
                self.assertEqual(status, 1, error)
                self.assertIn("Cannot publish safely", error)
                self.assertIn("Permission denied" if failure == "permission" else "not supported", error)
                self.assertEqual(list(self.output.iterdir()), [])

    def test_shared_output_disk_full_removes_incomplete_copy(self):
        status, error = self.invoke_shared(failure="space")
        self.assertEqual(status, 1, error)
        self.assertIn("No space left on device", error)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_shared_output_rejects_collision_at_commit(self):
        status, error = self.invoke_shared(race=True)
        self.assertEqual(status, 1, error)
        self.assertIn("FileExistsError", error)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()},
                         {"SDV_rr-b.wav": b"another writer"})

    def test_flac_mix_preserves_stereo_arithmetic(self):
        import soundfile

        soundfile.write(self.paths["mix"], [(0.25, -0.5)] * self.frames,
                        44100, format="FLAC", subtype="PCM_16")
        completed = subprocess.run(
            [sys.executable, "-m", "alice_sdv_sdi.termux_cli", "run",
             "--job", str(self.job), "--output", str(self.output)],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        with soundfile.SoundFile(self.output / "SDV_rr-b.wav") as audio:
            self.assertEqual(tuple(audio.read(1)[0]), (-1.75, 2.5))

    def test_mismatched_length_and_nonfinite_or_truncated_input(self):
        for issue in ("length", "nonfinite", "truncated"):
            with self.subTest(issue=issue):
                self.write("k_d", float("nan") if issue == "nonfinite" else 4, -6,
                           frames=8 if issue == "length" else self.frames)
                if issue == "truncated":
                    p = self.paths["k_d"]
                    p.write_bytes(p.read_bytes()[:-1])
                result = self.invoke("run")
                self.assertEqual(result.returncode, 1)
                self.assertFalse(list(self.output.iterdir()))

    def test_changed_source_is_rejected_and_temporaries_removed(self):
        original = termux_cli._prepare

        def changed(job):
            plan = original(job)
            self.write("rr_b", 1, -1)
            return plan

        with patch.object(termux_cli, "_prepare", changed), patch("builtins.print"):
            result = termux_cli.main(["run", "--job", str(self.job), "--output", str(self.output)])
        self.assertEqual(result, 1)
        self.assertFalse(list(self.output.iterdir()))

    def test_write_failure_cleans_unpublished_output(self):
        with patch("alice_sdv_sdi.route_integration._WavStaging.write",
                   side_effect=OSError("forced write failure")), patch("builtins.print"):
            result = termux_cli.main(["run", "--job", str(self.job), "--output", str(self.output)])
        self.assertEqual(result, 1)
        self.assertFalse(list(self.output.iterdir()))
