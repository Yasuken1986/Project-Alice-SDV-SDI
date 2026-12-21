import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from alice_sdv_sdi import prueba_b as b
from alice_sdv_sdi.prueba_b_dossier import dossier
from mata.streaming import AudioInfo, Block, Result, Status
import test_prueba_b_evaluate as evaluate


class DossierTests(unittest.TestCase):
    def setUp(self):
        fixture = evaluate.TechnicalReviewTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        for branch in fixture.report["branches"].values():
            for slug, row in branch["candidates"].items():
                row["provenance"]["model_id"] = {
                    "bs-roformer-124": "mt_171", "mel-band-roformer": "mt_4",
                    "bs-polarformer": "mt_163", "subroformer": "mt_189",
                }[slug]
        fixture._save()
        self.fixture = fixture
        self.check = fixture.root / "check.json"
        self.mata = fixture.root / "mata.json"
        self.data = {"status": "LOCAL_CHECKS_PASSED", "inputs": {}, "routes": {"rr-b": {"run_id": "local-run"}}}
        for sid in ("mix", "rr_a", "rr_b", "rr_d", "k_e", "k_c", "k_d"):
            self.data["inputs"][sid] = {
                "path": str(fixture.root / f"{sid}.wav"), "sha256": "a" * 64,
                "frames": 16, "channels": 2, "sample_rate": 44100,
            }
        self.check.write_text(json.dumps(self.data))
        src = fixture.source("rr_b", "POST_BASE", 16)
        self.mata.write_text(json.dumps({"rr_b": {"source": src["path"], "state": src["status"],
                                                "read": src["m1"], "observations": src["observations"]}}))

    def test_cli_combines_14_stems_and_reads_only_json(self):
        f = self.fixture
        opened = set()
        original = Path.open

        def json_only(path, *args, **kwargs):
            self.assertIn(path, (f.report_path, f.output, self.check, self.mata))
            opened.add(path)
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", json_only):
            self.assertEqual(b.main(["dossier", "--report", str(f.report_path), "--base-check",
                                     str(self.check), "--base-mata", str(self.mata),
                                     "--output", str(f.output)]), 0)
        self.assertEqual(opened, {f.report_path, f.output, self.check, self.mata})
        out = json.loads(f.output.read_text())
        self.assertEqual(out["coverage"], dict(base_registered=6, base_with_saved_levels=1,
                                               support_with_saved_levels=8, expected_stems=14))
        rr, karaoke = out["base"]["SDV"], out["base"]["SDI"]
        self.assertEqual(rr["stems"]["D"]["slot"], "noreverb")
        self.assertEqual(karaoke["stems"]["D"]["slot"], "vocals-lead")
        self.assertEqual(rr["stems"]["B"]["saved_prueba_a_runs"], {"rr-b": "local-run"})
        self.assertIsNone(rr["stems"]["B"]["provenance"]["pass_id"])
        self.assertIn("SDV-2 = M - A + D", [r["equation"] for r in rr["relations"]])
        self.assertIn("SDV-2 = M - A + C", [r["equation"] for r in karaoke["relations"]])
        self.assertEqual(rr["relations"][0]["unregistered_symbols"], ["C"])
        row = out["support"]["bs-roformer-124"]["instrumental"]
        self.assertEqual(row["provenance"]["status"], "PARTIAL")
        self.assertEqual(row["comparison"]["reference_levels"]["B"]["status"], "DESCRIPTIVE_ONLY")
        self.assertEqual(row["comparison"]["status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(out["decisions"], {"SDV": "ABSTAIN", "SDI": "ABSTAIN"})
        self.assertFalse(out["audio_written"])
        self.assertFalse(out["generation_authorized"])
        with self.assertRaises(FileExistsError):
            dossier(f.report_path, f.output)

    def test_missing_and_wrong_mix_do_not_fill_base_slots(self):
        f = self.fixture
        dossier(f.report_path, f.output)
        self.assertEqual(json.loads(f.output.read_text())["coverage"]["base_registered"], 0)
        self.data["inputs"]["mix"]["sha256"] = "b" * 64
        self.check.write_text(json.dumps(self.data))
        other = f.root / "other.json"
        dossier(f.report_path, other, base_check=self.check)
        out = json.loads(other.read_text())
        self.assertEqual(out["base_mix_binding"], "MIX_MISMATCH")
        self.assertIsNone(out["base"]["SDV"]["stems"]["B"]["input"])
        self.assertEqual(out["coverage"]["support_with_saved_levels"], 8)

    def test_base_mata_cannot_be_reassigned_to_a_different_file(self):
        self.data["inputs"]["rr_b"]["sha256"] = "c" * 64
        self.check.write_text(json.dumps(self.data))
        f = self.fixture
        with self.assertRaisesRegex(ValueError, "base MATA does not match"):
            dossier(f.report_path, f.output, base_check=self.check, base_mata=self.mata)
        self.assertFalse(f.output.exists())

    def _base_command(self):
        f = self.fixture
        f.report["spectrum_config"] = {
            "window_frames": 8, "hop_frames": 4, "fft_frames": 16, "window": "sine",
            "bands": [{"name": "low", "low_hz": 0, "high_hz": 5512.5}],
        }
        f._save()
        job = f.root / "trabajo_elis.json"
        job.write_text(json.dumps({sid: Path(row["path"]).name
                                   for sid, row in self.data["inputs"].items()}))
        out = f.root / "elis-mata-base.json"
        return out, ["base-mata", "--job", str(job), "--report", str(f.report_path),
                     "--output", str(out)]

    def _read_synthetic(self, path, consume, *, block_frames):
        self.assertEqual(block_frames, 4096)
        sid = Path(path).stem
        self.assertNotEqual(sid, "mix")
        info = AudioInfo("WAV", "FLOAT", 32, 44100, 2, 16, 172, 32)
        frames = struct.pack("<ff", 0.5, -0.25) * 16
        consume(Block(0, 0, 16, 44100, frames, info=info))
        return Result(Status.COMPLETE, 16, 16, 1, sample_rate=44100,
                      sha256=self.data["inputs"][sid]["sha256"], info=info)

    def test_base_launcher_round_trips_real_observer_output_into_dossier(self):
        f = self.fixture
        out, command = self._base_command()
        before = {p: p.read_bytes() for p in f.root.iterdir()}
        with patch("mata.observers.read_audio", side_effect=self._read_synthetic) as reader:
            self.assertEqual(b.main(command), 0)
        expected = ("rr_a", "rr_b", "rr_d", "k_e", "k_c", "k_d")
        self.assertEqual(tuple(Path(call.args[0]).stem for call in reader.call_args_list), expected)
        payload = json.loads(out.read_text())
        self.assertEqual(tuple(payload), expected)
        for sid, analysis in payload.items():
            self.assertEqual(analysis["source"], self.data["inputs"][sid]["path"])
            self.assertEqual(analysis["read"]["sha256"], self.data["inputs"][sid]["sha256"])
            self.assertEqual(analysis["read"]["info"]["channels"], 2)
            self.assertEqual(analysis["read"]["info"]["sample_rate"], 44100)
            rms = {row["channel"]: row["value"] for row in analysis["observations"]
                   if row["method"] == "rms"}
            self.assertEqual((rms["L"], rms["R"]), (0.5, 0.25))
            spectrum = next(row for row in analysis["observations"] if row["method"] == "mean_periodogram")
            self.assertEqual(spectrum["grid"]["config"], f.report["spectrum_config"])
        only_json = set(before) | {out, f.output}
        original = Path.open

        def json_only(path, *args, **kwargs):
            self.assertIn(path, only_json)
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", json_only):
            self.assertEqual(b.main(["dossier", "--report", str(f.report_path), "--base-check",
                                     str(self.check), "--base-mata", str(out),
                                     "--output", str(f.output)]), 0)
        self.assertEqual(set(f.root.iterdir()), only_json)
        self.assertTrue(all(p.read_bytes() == data for p, data in before.items()))
        self.assertEqual(json.loads(f.output.read_text())["coverage"]["base_with_saved_levels"], 6)

    def test_incomplete_last_stem_does_not_publish_json(self):
        out, command = self._base_command()

        def read(path, consume, **kwargs):
            if Path(path).stem == "k_d":
                return Result(Status.INCOMPLETE, 16, 0, 0, reason="synthetic read interrupted")
            return self._read_synthetic(path, consume, **kwargs)

        with (patch("mata.observers.read_audio", side_effect=read),
              patch.object(b.sys, "stderr") as stderr):
            self.assertEqual(b.main(command), 1)
        diagnostic = "".join(call.args[0] for call in stderr.write.call_args_list)
        self.assertIn("k_d", diagnostic)
        self.assertIn("synthetic read interrupted", diagnostic)
        self.assertFalse(out.exists())

    def test_existing_output_is_not_overwritten_or_analyzed(self):
        out, command = self._base_command()
        out.write_text("existing")
        with (patch("mata.observers.read_audio", side_effect=AssertionError("unexpected read")),
              patch.object(b.sys, "stderr")):
            self.assertEqual(b.main(command), 1)
        self.assertEqual(out.read_text(), "existing")
