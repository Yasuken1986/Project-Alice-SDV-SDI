import json
from pathlib import Path
import unittest
from unittest.mock import patch

from alice_sdv_sdi import prueba_b as b
from alice_sdv_sdi.prueba_b_dossier import dossier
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
