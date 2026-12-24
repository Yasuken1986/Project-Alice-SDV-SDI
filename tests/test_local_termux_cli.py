import hashlib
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

    def invoke(self, mode, *options):
        return subprocess.run(
            [sys.executable, "-S", "-m", "alice_sdv_sdi.termux_cli", mode,
             "--job", str(self.job), "--output", str(self.output), *options],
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

    def test_each_recipe_runs_with_only_its_operands(self):
        cases = (
            ("rr-b", ("rr_b",), "SDV", (6, -7)),
            ("rr-a-minus-d", ("rr_a", "rr_d"), "SDV", (5, -6)),
            ("k-e", ("k_e",), "SDI", (5, -2)),
            ("k-c-plus-d", ("k_c", "k_d"), "SDI", (2, -3)),
        )
        for route, stems, branch, expected in cases:
            with self.subTest(route=route):
                sources = ("mix", *stems)
                self.job.write_text(json.dumps({sid: self.paths[sid].name for sid in sources}))
                before = set(self.output.iterdir())
                result = self.invoke("run", "--route", route)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout.splitlines()[0])
                self.assertEqual(set(report["routes"]), {route})
                self.assertEqual(set(report["inputs"]), set(sources))
                target = self.output / f"{branch}_{route}.wav"
                self.assertEqual(set(self.output.iterdir()) - before, {target})
                frames = []
                observed = read_audio(target, lambda block: frames.extend(block.frames()))
                self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                                  observed.info.channels), ("FLOAT", 44100, 2))
                self.assertEqual(frames, [expected] * self.frames)

    def test_shared_job_ignores_unselected_inputs_and_outputs(self):
        self.paths["rr_a"].unlink()
        self.paths["k_c"].unlink()
        self.write("k_e", float("nan"), -8)
        first = self.invoke("run", "--route", "rr-b")
        self.assertEqual(first.returncode, 0, first.stderr)
        sdv = self.output / "SDV_rr-b.wav"
        prior = sdv.read_bytes()
        self.write("k_e", 3, -8)
        self.paths["rr_b"].unlink()
        second = self.invoke("run", "--route", "k-e")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(sdv.read_bytes(), prior)
        self.assertEqual({p.name for p in self.output.iterdir()}, {"SDV_rr-b.wav", "SDI_k-e.wav"})

    def test_missing_operand_and_multiple_selections_do_not_fall_back(self):
        self.job.write_text(json.dumps({sid: self.paths[sid].name for sid in ("mix", "rr_b", "k_e", "k_c")}))
        missing = self.invoke("run", "--route", "k-c-plus-d")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("k-c-plus-d: missing required inputs: k_d", missing.stderr)
        multiple = self.invoke("run", "--route", "rr-b", "--route", "k-e")
        self.assertEqual(multiple.returncode, 2)
        self.assertFalse(list(self.output.iterdir()))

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

        def changed(job, route):
            plan = original(job, route)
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
