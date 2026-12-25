"""Exercise the local campaign with generated stereo WAV, never musical inputs."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi import route_integration, termux_cli
from alice_sdv_sdi.wav_adapter import _header
from mata.streaming import _inspect_wav


class ConsensusCampaign(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.song = self.root / "Tristán - Río 夜" / "CodeRabbit_Audios"
        self.song.mkdir(parents=True)
        self.named_job = self.song / "Tristán - Río 夜.json"
        self.legacy_job = self.song / "trabajo.json"
        self.scratch = self.root / "scratch"
        self.scratch.mkdir(mode=0o700)
        template = Path(__file__).resolve().parents[1] / "docs/validacion/prueba-b-local.example.json"
        data = json.loads(template.read_text())
        data["mix"] = "Elís - La canción 夜.wav"
        inputs = {data["mix"]: (8., -10.), data["rr_b"]: (2., -3.), data["k_e"]: (3., -4.)}
        for branch, center in (("SDV", (2., -3.)), ("SDI", (3., -4.))):
            for i, guide in zip((-2, -1, 1, 2), data["consensus"][branch]["guides"].values(), strict=True):
                inputs[guide["path"]] = (center[0] + i, center[1] + 2 * i)
        for filename, frame in inputs.items():
            payload = struct.pack("<ff", *frame) * 4101
            (self.song / filename).write_bytes(_header(len(payload)) + payload)
        self.legacy_job.write_text(json.dumps(data))

    def invoke(self, *options, expect_summary=True, mode="campaign"):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = termux_cli.main(
                [mode, "--song-dir", str(self.song), "--output", str(self.scratch), *options])
        self.progress = stderr.getvalue()
        if not expect_summary:
            self.assertEqual(stdout.getvalue(), "")
            return code, None
        self.assertTrue(stdout.getvalue(), stderr.getvalue())
        return code, json.loads(stdout.getvalue())

    def test_all_six_wavs_and_manifests_and_safe_repeat(self):
        self.legacy_job.rename(self.named_job)
        self.legacy_job.write_text("invalid legacy JSON")
        originals = {p: p.read_bytes() for p in self.song.iterdir()}
        code, summary = self.invoke()
        self.assertEqual(code, 0)
        self.assertEqual((summary["status"], summary["completed"]), ("COMPLETE", 6))
        campaign = Path(summary["campaign"])
        self.assertEqual(campaign, self.song / "Prueba_B" / "Tristán - Río 夜")
        self.assertEqual(json.loads((campaign / "campaign_summary.json").read_text()), summary)
        self.assertIn("PRUEBA B — Tristán - Río 夜", self.progress)
        self.assertIn("6/6 resultados completados (100%) | Estado: CAMPAÑA COMPLETADA", self.progress)
        self.assertEqual(self.progress.count("Estado: PREPARANDO ENTRADAS"), 6)
        self.assertEqual(self.progress.count("Estado: INICIANDO WAV"), 6)
        self.assertEqual(self.progress.count("WAV █████████░ 99% | Frames: 4,096 / 4,101"), 6)
        self.assertEqual(self.progress.count("WAV ██████████ 100% | Frames: 4,101 / 4,101"), 6)
        self.assertRegex(self.progress, r"Tiempo: \d{2}:\d{2}")
        finished = [line for line in self.progress.splitlines() if line.endswith("Estado: COMPLETADO")]
        self.assertEqual(len(finished), 6)
        for count, (line, row) in enumerate(zip(finished, summary["results"], strict=True), 1):
            self.assertIn(f"{count}/6 resultados completados ({count * 100 // 6}%)", line)
            self.assertIn(f"{row['method']} / {row['branch']}", line)
        self.assertEqual({p.relative_to(campaign).as_posix() for p in campaign.rglob("*.wav")}, {
            f"{method}/{name}"
            for method in ("weighted_mean", "median", "huber")
            for name in ("Tristán - Río 夜_[SDV].wav", "Tristán - Río 夜_[SDI].wav")
        })
        for method in ("weighted_mean", "median", "huber"):
            report = json.loads((campaign / method / "execution_report.json").read_text())
            self.assertEqual((report["method"], report["status"], report["completed"]),
                             (method, "COMPLETE", 2))
            self.assertEqual([row["branch"] for row in report["results"]], ["SDV", "SDI"])
            for row in report["results"]:
                branch = row["branch"]
                wav = campaign / method / f"Tristán - Río 夜_[{branch}].wav"
                self.assertEqual(row["wav"], str(wav))
                self.assertEqual(row["manifest"], str(wav.with_suffix(".json")))
                manifest = json.loads(wav.with_suffix(".json").read_text())
                self.assertEqual((manifest["branch"], manifest["consensus_method"]), (branch, method))
                self.assertEqual(manifest["result"]["sha256"], hashlib.sha256(wav.read_bytes()).hexdigest())
                with wav.open("rb") as stream:
                    offset, info = _inspect_wav(stream, wav.stat().st_size)
                    self.assertEqual((info.subtype, info.sample_rate, info.channels, info.frames),
                                     ("FLOAT", 44100, 2, 4101))
                    stream.seek(offset)
                    expected = (6., -7.) if branch == "SDV" else (5., -6.)
                    self.assertEqual(stream.read(), struct.pack("<ff", *expected) * 4101)
        before = {p: p.read_bytes() for p in campaign.rglob("*") if p.is_file()}
        code, _ = self.invoke(expect_summary=False)
        self.assertEqual(code, 1)
        self.assertIn("FileExistsError", self.progress)
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)
        self.assertFalse(list(self.scratch.iterdir()))

    def test_pair_delivers_both_branches_for_each_method_in_its_own_directory(self):
        # The Mix has a different filename; the song folder supplies the exact title.
        title = "Theatre Of Tragedy - Highlights"
        renamed = self.song.parent.rename(self.root / title)
        self.song = renamed / "CodeRabbit_Audios"
        root = self.song / "Prueba_B" / title
        wav_names = {
            "SDV": "Theatre Of Tragedy - Highlights_[SDV].wav",
            "SDI": "Theatre Of Tragedy - Highlights_[SDI].wav",
        }
        for method in ("weighted_mean", "median", "huber"):
            with self.subTest(method=method):
                code, report = self.invoke("--method", method, mode="pair")
                self.assertEqual((code, report["status"], report["completed"], report["expected"]),
                                 (0, "COMPLETE", 2, 2))
                directory = root / method
                report_path = directory / "execution_report.json"
                self.assertEqual(json.loads(report_path.read_text()), report)
                self.assertEqual([row["branch"] for row in report["results"]], ["SDV", "SDI"])
                expected = {report_path}
                for row in report["results"]:
                    wav = directory / wav_names[row["branch"]]
                    manifest = wav.with_suffix(".json")
                    self.assertEqual((row["wav"], row["manifest"]), (str(wav), str(manifest)))
                    record = json.loads(manifest.read_text())
                    self.assertEqual((record["branch"], record["consensus_method"]), (row["branch"], method))
                    self.assertEqual(record["result"]["file"], wav_names[row["branch"]])
                    self.assertEqual(record["result"]["sha256"], hashlib.sha256(wav.read_bytes()).hexdigest())
                    expected.update((wav, manifest))
                self.assertEqual(set(directory.iterdir()), expected)
                self.assertIn("2/2 resultados completados (100%) | Estado: PAREJA COMPLETADA", self.progress)
        self.assertEqual({p.name for p in root.iterdir()}, {"weighted_mean", "median", "huber"})
        self.assertFalse(list(self.scratch.iterdir()))

    def test_pair_failure_keeps_delivered_branch_and_refuses_to_overwrite_it(self):
        (self.song / "mt_171-V.wav").unlink()
        code, report = self.invoke("--method", "weighted_mean", mode="pair")
        self.assertEqual((code, report["status"], report["completed"]), (1, "INCOMPLETE", 1))
        self.assertEqual([row["status"] for row in report["results"]], ["COMPLETE", "FAILED"])
        sdv, sdi = report["results"]
        self.assertIn("mt_171-V.wav", sdi["error"])
        directory = Path(sdv["wav"]).parent
        report_path = directory / "execution_report.json"
        self.assertEqual(json.loads(report_path.read_text()), report)
        self.assertEqual(set(directory.iterdir()), {Path(sdv["wav"]), Path(sdv["manifest"]), report_path})
        self.assertNotIn("PAREJA COMPLETADA", self.progress)
        before = {p: p.read_bytes() for p in directory.iterdir()}
        with patch.object(termux_cli, "_run_route", side_effect=AssertionError("must not start")):
            code, _ = self.invoke("--method", "weighted_mean", mode="pair", expect_summary=False)
        self.assertEqual(code, 1)
        self.assertIn("FileExistsError", self.progress)
        self.assertEqual({p: p.read_bytes() for p in directory.iterdir()}, before)
        self.assertFalse(list(self.scratch.iterdir()))

    def test_paired_prepare_and_check_read_both_branches_without_rendering(self):
        self.legacy_job.rename(self.named_job)
        with patch.object(termux_cli, "_run_route", side_effect=AssertionError("must not render")):
            for mode in ("prepare", "check"):
                with self.subTest(mode=mode):
                    code, report = self.invoke("--method", "huber", mode=mode)
                    self.assertEqual((code, report["status"], report["method"]),
                                     (0, "LOCAL_INPUTS_PREPARED", "huber"))
                    self.assertEqual(set(report["branches"]), {"SDV", "SDI"})
                    self.assertIn("rr_b", report["branches"]["SDV"]["inputs"])
                    self.assertIn("k_e", report["branches"]["SDI"]["inputs"])
        self.assertFalse((self.song / "Prueba_B").exists())
        self.assertFalse(list(self.scratch.iterdir()))

    def test_explicit_campaign_job_takes_priority(self):
        explicit = self.root / "elegido.json"
        self.legacy_job.rename(explicit)
        self.named_job.write_text("invalid named JSON")
        self.legacy_job.write_text("invalid legacy JSON")
        code, summary = self.invoke("--job", str(explicit))
        self.assertEqual((code, summary["status"], summary["completed"]), (0, "COMPLETE", 6))
        code, _ = self.invoke("--job", str(self.root / "missing.json"), expect_summary=False)
        self.assertEqual(code, 1)
        self.assertIn(str(self.root / "missing.json"), self.progress)

    def test_missing_campaign_job_lists_both_paths_without_creating_results(self):
        self.legacy_job.unlink()
        # An output-style manifest is never considered a campaign configuration.
        (self.song / f"{self.song.parent.name}_[SDV].json").write_text("{}")
        before = set(self.song.iterdir())
        code, _ = self.invoke(expect_summary=False)
        self.assertEqual(code, 1)
        self.assertIn(str(self.named_job), self.progress)
        self.assertIn(str(self.legacy_job), self.progress)
        self.assertIn("--job", self.progress)
        self.assertEqual(set(self.song.iterdir()), before)

    def test_missing_sdi_guide_keeps_sdv_and_records_errors(self):
        (self.song / "mt_171-V.wav").unlink()
        code, summary = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual((summary["status"], summary["completed"]), ("INCOMPLETE", 3))
        self.assertEqual(len(summary["results"]), 6)
        for row in summary["results"]:
            if row["branch"] == "SDV":
                self.assertEqual(row["status"], "COMPLETE")
                self.assertTrue(Path(row["wav"]).is_file())
            else:
                self.assertEqual(row["status"], "FAILED")
                self.assertIn("mt_171-V.wav", row["error"])
                self.assertNotIn("wav", row)
        self.assertEqual(len(list(Path(summary["campaign"]).rglob("*.wav"))), 3)
        self.assertFalse(list(self.scratch.iterdir()))
        self.assertEqual(self.progress.count("Estado: FALLÓ"), 3)
        self.assertIn("3/6 resultados completados (50%) | Estado: CAMPAÑA INCOMPLETA", self.progress)
        self.assertNotIn("6/6 resultados completados", self.progress)

    def test_failed_manifest_does_not_leave_a_partial_result(self):
        write_json = termux_cli._write_json

        def fail_one(stream, data):
            if data.get("branch") == "SDI" and data.get("consensus_method") == "median":
                stream.write('{"status":')
                raise OSError("simulated manifest write failure")
            return write_json(stream, data)

        with patch.object(termux_cli, "_write_json", side_effect=fail_one):
            code, summary = self.invoke()
        self.assertEqual((code, summary["status"], summary["completed"]), (1, "INCOMPLETE", 5))
        median = Path(summary["campaign"]) / "median"
        self.assertEqual({p.name for p in median.iterdir()},
                         {"Tristán - Río 夜_[SDV].wav", "Tristán - Río 夜_[SDV].json",
                          "execution_report.json"})
        report = json.loads((median / "execution_report.json").read_text())
        self.assertEqual((report["status"], report["completed"]), ("INCOMPLETE", 1))
        self.assertIn("simulated manifest write failure", report["results"][1]["error"])

    def test_interruption_reports_only_blocks_actually_written(self):
        write = route_integration._WavStaging.write

        def interrupt_on_second_block(session, start, data):
            if start:
                raise KeyboardInterrupt
            return write(session, start, data)

        with patch.object(route_integration._WavStaging, "write", interrupt_on_second_block):
            code, summary = self.invoke()
        self.assertEqual((code, summary["status"], summary["completed"]), (130, "INTERRUPTED", 0))
        self.assertEqual([row["status"] for row in summary["results"]], ["INTERRUPTED"] + ["NOT_RUN"] * 5)
        self.assertIn("Frames: 4,096 / 4,101", self.progress)
        self.assertNotIn("Frames: 4,101 / 4,101", self.progress)
        self.assertIn("weighted_mean / SDV | Estado: INTERRUMPIDO", self.progress)
        self.assertIn("0/6 resultados completados (0%) | Estado: CAMPAÑA INTERRUMPIDA", self.progress)
        self.assertFalse(list(Path(summary["campaign"]).rglob("*.wav")))
        self.assertFalse(list(self.scratch.iterdir()))

    def test_wav_progress_coalesces_blocks_but_always_reports_the_last(self):
        stderr = StringIO()
        with redirect_stderr(stderr), patch.object(
            termux_cli, "monotonic", side_effect=[100, 100.1, 100.2, 101.5, 101.7]
        ):
            report = termux_cli._wav_progress(2, "median", "SDI")
            for frames in (20, 40, 70, 100):
                report(frames, 100)
        self.assertEqual(len(stderr.getvalue().splitlines()), 3)
        self.assertIn("Frames: 20 / 100", stderr.getvalue())
        self.assertNotIn("Frames: 40 / 100", stderr.getvalue())
        self.assertIn("Frames: 70 / 100", stderr.getvalue())
        self.assertIn("Frames: 100 / 100 | Tiempo: 00:01", stderr.getvalue())
