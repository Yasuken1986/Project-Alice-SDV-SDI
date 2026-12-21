import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from alice_sdv_sdi import prueba_b


class EnrichTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.job, self.report, self.out = (root / name for name in ("job.json", "old.json", "new.json"))
        example = Path(__file__).resolve().parents[1] / "docs/validacion/elis-prueba-b.example.json"
        self.config = json.loads(example.read_text())
        self.saved = {
            "schema": "alice-prueba-b-preflight-v1", "song_id": self.config["song_id"],
            "status": "REVIEW_REQUIRED", "audio_written": False, "provenance": "USER_DECLARED",
            **dict.fromkeys(("samplewise_compatibility", "acoustic_alignment", "phase_fidelity",
                             "polarity", "scale"), "NOT_VERIFIED"),
            "sources": {}, "branches": {},
        }

        def source(source_id, relative):
            self.saved["sources"][source_id] = {
                "path": str(root / relative), "status": "OK",
                "m1": {"sha256": "a" * 64, "info": {"frames": 11411904, "channels": 2}},
                "observations": [{"region": {"start": 0, "end": 11411904}, "channel": "L", "value": 0.125}],
            }

        source("mix", self.config["mix"])
        for route, path in self.config["prueba_a"].items():
            source(f"prueba-a:{route}", path)
        for branch, stem, role in (("SDV", "instrumental", "instrumental_estimate"),
                                   ("SDI", "vocals", "full_vocal_estimate")):
            candidates = {}
            self.saved["branches"][branch] = {"decision": "ABSTAIN", "candidates": candidates}
            for slug, family in prueba_b._FAMILIES.items():
                source_id = f"{slug}:{stem}"
                source(source_id, self.config["families"][slug][stem]["path"])
                candidates[slug] = {
                    "family": family.value, "required_role": role, "recipe_id": "direct",
                    "source": source_id, "status": "MISSING_PROVENANCE",
                    "missing_fields": ["pass_id"], "pass": {}, "native_stem": None,
                }

    def _write(self):
        self.job.write_text(json.dumps(self.config), encoding="utf-8")
        self.report.write_text(json.dumps(self.saved), encoding="utf-8")

    def test_only_nested_provenance_changes_and_only_json_is_opened(self):
        for spec in self.config["families"].values():
            for slot in ("instrumental", "vocals"):
                spec[slot]["semantics_ref"] = f"fixture:verified-{slot}"
        self.config["families"]["subroformer"]["vocals"]["semantics_ref"] = None
        self._write()
        original = self.report.read_bytes()
        real_open = Path.open
        opened = []

        def json_only(path, *args, **kwargs):
            self.assertIn(path, (self.report, self.job, self.out))
            opened.append(path)
            return real_open(path, *args, **kwargs)

        with (patch.object(Path, "open", json_only),
              patch.object(prueba_b, "prepare", side_effect=AssertionError("prepare called")),
              patch("mata.observers.analyze", side_effect=AssertionError("analyze called")),
              patch("mata.streaming.read_audio", side_effect=AssertionError("audio reader called"))):
            prueba_b.enrich(self.report, self.job, self.out)
        self.assertCountEqual(opened, [self.report, self.job, self.out])
        result = json.loads(self.out.read_text())
        for engine, slot in (("SDV", "instrumental"), ("SDI", "vocals")):
            for slug, candidate in result["branches"][engine]["candidates"].items():
                declared = self.config["families"][slug]
                p = candidate.pop("provenance")
                self.assertEqual(p["model_id"], declared["model_id"])
                self.assertEqual((p["provider"], p["model"], p["slot"]), ("MVSEP", declared["model"], slot))
                self.assertEqual(p["version"], "2024.10" if slug == "mel-band-roformer" else None)
                self.assertIsNone(p["pass_id"])
                self.assertIsNone(p["checkpoint"])
                self.assertIsNone(p["config_sha256"])
                self.assertEqual(p["semantics_ref"], declared[slot].get("semantics_ref"))
                self.assertEqual(p["status"], "PARTIAL" if p["semantics_ref"] is None else "IDENTIFIED")
        self.assertEqual(result, self.saved)
        self.assertEqual(self.report.read_bytes(), original)

    def test_path_only_and_explicit_nulls_both_report_unknown(self):
        for slug, spec in self.config["families"].items():
            stems = {slot: {"path": spec[slot]["path"]} for slot in ("instrumental", "vocals")}
            if slug == "subroformer":
                for stem in stems.values():
                    stem.update(slot=None, semantics_ref=None)
                stems.update(provider=None, model=None, model_id=None, pass_id=None,
                             checkpoint=None, version=None, config_sha256=None)
            self.config["families"][slug] = stems
        self._write()
        prueba_b.enrich(self.report, self.job, self.out)
        result = json.loads(self.out.read_text())
        for branch in result["branches"].values():
            self.assertEqual(branch["decision"], "ABSTAIN")
            for candidate in branch["candidates"].values():
                provenance = candidate["provenance"]
                self.assertEqual(provenance["status"], "UNKNOWN")
                self.assertTrue(all(value is None for key, value in provenance.items() if key != "status"))

    def test_legacy_report_via_cli_preserves_absent_flags(self):
        del self.saved["polarity"], self.saved["scale"]
        self._write()
        command = [sys.executable, "-S", "-m", "alice_sdv_sdi.prueba_b", "enrich",
                   "--report", str(self.report), "--job", str(self.job), "--output", str(self.out)]
        run = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(self.out.read_text())
        self.assertNotIn("polarity", result)
        self.assertNotIn("scale", result)
        self.assertEqual(result["branches"]["SDI"]["decision"], "ABSTAIN")

    def test_refuses_inputs_and_existing_output_as_destinations(self):
        self._write()
        for path in (self.report, self.job):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "differ"):
                prueba_b.enrich(self.report, self.job, path)
        self.out.write_text("keep")
        with self.assertRaises(FileExistsError):
            prueba_b.enrich(self.report, self.job, self.out)
        self.assertEqual(self.out.read_text(), "keep")

    def test_rejects_invalid_or_unmatched_inputs_without_output(self):
        config, saved = copy.deepcopy(self.config), copy.deepcopy(self.saved)
        for label, mutate in (
            ("schema", lambda: self.saved.update(schema="other")),
            ("song", lambda: self.config.update(song_id="Different song")),
            ("branch", lambda: self.saved["branches"]["SDI"].update(decision="CHOOSE")),
            ("state", lambda: self.saved.update(scale="VERIFIED")),
            ("candidates", lambda: self.saved["branches"]["SDI"].update(candidates=[])),
            ("family", lambda: self.config["families"].update(other={})),
            ("model_id", lambda: self.config["families"]["subroformer"].update(model_id="fake")),
            ("configuration digest", lambda: self.config["families"]["subroformer"].update(config_sha256="fake")),
            ("null path", lambda: self.config["families"]["subroformer"]["vocals"].update(path=None)),
            ("file mismatch", lambda: self.config["families"]["subroformer"]["vocals"].update(path="else.wav")),
        ):
            with self.subTest(label=label):
                self.config, self.saved = copy.deepcopy(config), copy.deepcopy(saved)
                mutate()
                self._write()
                with self.assertRaises(ValueError):
                    prueba_b.enrich(self.report, self.job, self.out)
                self.assertFalse(self.out.exists())
