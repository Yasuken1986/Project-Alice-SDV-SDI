import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from alice_sdv_sdi import prueba_b


class TechnicalReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.report_path = self.root / "saved.json"
        self.output = self.root / "review.json"
        self.report = {
            "schema": "alice-prueba-b-preflight-v1", "song_id": "Synthetic MATA report",
            "status": "REVIEW_REQUIRED", "audio_written": False,
            **dict.fromkeys(("samplewise_compatibility", "acoustic_alignment", "phase_fidelity",
                             "polarity", "scale"), "NOT_VERIFIED"),
            "sources": {"mix": self.source("mix", "PRE", 16)}, "branches": {},
        }
        for engine, stem, role in (("SDV", "instrumental", "instrumental_estimate"),
                                    ("SDI", "vocals", "full_vocal_estimate")):
            items = {}
            self.report["branches"][engine] = {"decision": "ABSTAIN", "candidates": items}
            for slug, family in prueba_b._FAMILIES.items():
                sid = f"{slug}:{stem}"
                self.report["sources"][sid] = self.source(sid, "POST_COMPLEMENT", 16)
                items[slug] = {
                    "family": family.value, "required_role": role, "recipe_id": "direct",
                    "source": sid, "status": "MISSING_PROVENANCE",
                    "provenance": {"status": "PARTIAL", "provider": "MVSEP", "model": family.value,
                                   "model_id": "mt_171", "slot": stem, "pass_id": None,
                                   "semantics_ref": None},
                }

    def source(self, sid, stage, frames):
        path = str(self.root / f"{sid}.wav")
        sha = "a" * 64
        return {
            "stage": stage, "path": path, "status": "OK",
            "m1": {"status": "complete", "sha256": sha, "sample_rate": 44100,
                   "expected_frames": frames, "completed_frames": frames,
                   "info": {"frames": frames, "channels": 2, "sample_rate": 44100}},
            "observations": [
                {"source": path, "sha256": sha, "method": method, "version": "1", "state": "OK",
                 "unit": "amplitude", "channel": channel, "measured_frames": frames,
                 "region": {"name": "song", "start": 0, "end": frames}, "value": value}
                for channel, rms, peak in (("L", 0.25, 0.5), ("R", 0.125, 0.25))
                for method, value in (("rms", rms), ("sample_peak", peak))
            ],
        }

    def _save(self):
        self.report_path.write_text(json.dumps(self.report), encoding="utf-8")

    def test_all_partials_are_reviewable_without_touching_audio_or_decisions(self):
        self._save()
        original = self.report_path.read_bytes()
        real_open = Path.open
        opened = []

        def json_only(path, *args, **kwargs):
            self.assertIn(path, (self.report_path, self.output))
            opened.append(path)
            return real_open(path, *args, **kwargs)

        with (patch.object(Path, "open", json_only),
              patch.object(prueba_b, "prepare", side_effect=AssertionError("prepare called")),
              patch("mata.observers.analyze", side_effect=AssertionError("analyze called")),
              patch("mata.streaming.read_audio", side_effect=AssertionError("audio reader called"))):
            prueba_b.evaluate(self.report_path, self.output)
        self.assertCountEqual(opened, [self.report_path, self.output])
        result = json.loads(self.output.read_text())
        self.assertEqual(result["schema"], "alice-prueba-b-technical-review-v1")
        self.assertFalse(result["generation_authorized"])
        self.assertFalse(result["audio_written"])
        self.assertEqual(result["mix"]["levels"]["L"]["rms"], 0.25)
        for key in ("samplewise_compatibility", "acoustic_alignment", "phase_fidelity", "polarity", "scale"):
            self.assertEqual(result[key], "NOT_VERIFIED")
        for engine, branch in result["branches"].items():
            self.assertEqual(branch["decision"], "ABSTAIN")
            for slug, row in branch["candidates"].items():
                self.assertEqual(row["eligibility"], "ELIGIBLE_FOR_REVIEW")
                self.assertEqual(row["provenance"], self.report["branches"][engine]["candidates"][slug]["provenance"])
                self.assertEqual(row["candidate_status"], "MISSING_PROVENANCE")
                self.assertEqual(row["evidence"]["levels"]["R"], {"rms": 0.125, "sample_peak": 0.25})
                self.assertNotIn("operations", row)
        self.assertEqual(self.report_path.read_bytes(), original)
        self.assertEqual(set(self.root.iterdir()), {self.report_path, self.output})

    def test_blocks_bad_inputs_individually_and_keeps_other_sources_reviewable(self):
        sources = self.report["sources"]
        sources["bs-roformer-124:instrumental"]["observations"][0]["sha256"] = "b" * 64
        sources["mel-band-roformer:instrumental"] = self.source(
            "mel-band-roformer:instrumental", "POST_COMPLEMENT", 12)
        sources["bs-polarformer:instrumental"]["observations"][0]["region"]["end"] = 15
        sources["subroformer:instrumental"]["m1"]["completed_frames"] = 15
        self.report["branches"]["SDI"]["candidates"]["subroformer"]["provenance"]["slot"] = "instrumental"
        self._save()
        prueba_b.evaluate(self.report_path, self.output)
        branches = json.loads(self.output.read_text())["branches"]
        for slug, fragment in (("bs-roformer-124", "observation"), ("mel-band-roformer", "differs"),
                               ("bs-polarformer", "observation"), ("subroformer", "coverage")):
            row = branches["SDV"]["candidates"][slug]
            self.assertEqual(row["eligibility"], "BLOCKED")
            self.assertIn(fragment, row["issue"])
            self.assertNotIn("evidence", row)
        self.assertEqual(branches["SDI"]["candidates"]["subroformer"]["eligibility"], "BLOCKED")
        self.assertEqual(branches["SDI"]["candidates"]["mel-band-roformer"]["eligibility"], "ELIGIBLE_FOR_REVIEW")

    def test_missing_mix_measurements_block_every_candidate(self):
        self.report["sources"]["mix"]["observations"].pop()
        self._save()
        prueba_b.evaluate(self.report_path, self.output)
        result = json.loads(self.output.read_text())
        self.assertIsNone(result["mix"])
        self.assertIn("sample peak", result["mix_issue"])
        for branch in result["branches"].values():
            for row in branch["candidates"].values():
                self.assertEqual(row["eligibility"], "BLOCKED")

    def test_cli_runs_without_site_packages_and_will_not_overwrite(self):
        self._save()
        command = [sys.executable, "-S", "-m", "alice_sdv_sdi.prueba_b", "evaluate",
                   "--report", str(self.report_path), "--output", str(self.output)]
        run = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        original = self.output.read_bytes()
        retry = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(retry.returncode, 1)
        self.assertEqual(self.output.read_bytes(), original)
