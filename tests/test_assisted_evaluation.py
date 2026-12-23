"""Synthetic JSON contracts. No audio files or candidate renderings."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi.assisted_evaluation import evaluate


def digest(label):
    return hashlib.sha256(label.encode()).hexdigest()


def read_record(sid):
    return {"sha256": digest(sid), "status": "complete", "expected_frames": 100,
            "completed_frames": 100, "info": {"frames": 100, "sample_rate": 44100, "channels": 2}}


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.dossier = {"schema": "alice-prueba-b-dossier-v1", "song_id": "synthetic",
                        "mix": {"stage": "PRE", "status": "OK", "m1": read_record("mix"),
                                "observations": [{"method": "rms", "state": "OK", "sha256": digest("mix")}]},
                        "base": {}, "support": {}, "decisions": {"SDV": "ABSTAIN", "SDI": "ABSTAIN"}}
        self.declarations = {"schema": "alice-assisted-declarations-v1", "song_id": "synthetic",
                             "mix_sha256": digest("mix"), "artifacts": {}}
        self.contrasts = {"schema": "alice-assisted-contrasts-v1", "song_id": "synthetic",
                          "mix_sha256": digest("mix"), "branches": {"SDV": {}, "SDI": {}}}
        self.s02 = None
        for branch, family, mt, letter, role, slot, scope in (
            ("SDV", "Reverb Removal", "mt_9", "B", "instrumental", "instrum", "INSTRUMENTAL_ESTIMATE"),
            ("SDI", "MVSEP Karaoke", "mt_8", "E", "vocal", "vocals-full", "FULL_VOCAL_ESTIMATE"),
        ):
            sid = f"base-{branch}"
            self.declare(sid, mt, scope)
            self.dossier["base"][branch] = {"family": family, "stems": {letter: {
                "source_id": sid, "group": "BASE", "family": family,
                "destination": branch, "role": role, "slot": slot, "mix_ref": "mix",
                "input": {"sha256": digest(sid), "path": f"/not-present/{sid}.wav"},
                "saved_mata": {"read": read_record(sid), "state": "OK"},
                "provenance": {"status": "PARTIAL", "model_id": mt},
            }}}
        self.aux("SDV", "bs-roformer-124", "BS-Roformer", "mt_171")
        self.aux("SDI", "bs-roformer-124", "BS-Roformer", "mt_171")

    def declare(self, sid, mt, scope):
        self.declarations["artifacts"][sid] = {
            "sha256": digest(sid), "model_id": mt, "mix_sha256": digest("mix"),
            "semantic_scope": scope, "semantics_ref": f"synthetic:{sid}",
        }

    def aux(self, branch, slug, family, mt):
        vocal = branch == "SDI"
        role = "vocals" if vocal else "instrumental"
        sid = f"{slug}:{role}"
        self.declare(sid, mt, "FULL_VOCAL_ESTIMATE" if vocal else "INSTRUMENTAL_ESTIMATE")
        self.dossier["support"].setdefault(slug, {})[role] = {
            "source_id": sid, "group": "SUPPORT", "family": family, "catalog_model_id": mt,
            "destination": branch, "role": role, "mix_ref": "mix",
            "provenance": {"status": "PARTIAL", "model_id": mt, "slot": role},
            "evidence": {"status": "OK", "m1": read_record(sid),
                         "observations": [{"method": "rms", "state": "OK", "sha256": digest(sid)}]},
        }
        criteria = (("vocal_contamination", "instrumental_body_and_attacks", "instrumental_tails_and_stereo")
                    if vocal else ("instrumental_leakage", "vocal_identity", "vocal_tails_and_space"))
        contrast = {
            "review_ref": "synthetic:review",
            "mix_sha256": digest("mix"), "base_sha256": digest(f"base-{branch}"), "auxiliary_sha256": digest(sid),
            "scope": {"start_frame": 0, "end_frame": 100, "channels": ["L", "R"]},
            "configuration": {"method": "ANCHORED_LINEAR_EXPERIMENT_V1",
                              "parameters": {"ratio": "3:1"}, "fixed_conditions": {"protocol": "fixture"}},
            "criteria": {name: {"state": "SUPPORTS_REVIEW", "for": [
                {"kind": "LISTENING_OBSERVATION", "ref": f"synthetic:{name}", "note": "fixture"}]}
                         for name in criteria},
        }
        self.contrasts["branches"][branch][sid] = contrast
        return contrast

    def run_evaluation(self):
        def write(name, data):
            path = self.root / f"{name}.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return path
        paths = {"dossier_path": write("dossier", self.dossier),
                 "declarations_path": write("declarations", self.declarations),
                 "contrasts_path": write("contrasts", self.contrasts)}
        if self.s02 is not None:
            paths["s02_path"] = write("s02", self.s02)
        original = Path.read_bytes

        def require_json(path):
            self.assertIn(path, paths.values())
            return original(path)
        with patch.object(Path, "read_bytes", require_json):
            return evaluate(**paths)

    def test_unique_review_in_each_branch_never_authorizes(self):
        result = self.run_evaluation()
        self.assertFalse(result["audio_written"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["generation_authorized"])
        self.assertEqual(result["mix_pre"]["methods"], ["rms"])
        for branch in result["branches"].values():
            self.assertEqual(branch["decision"], "SELECT_FOR_REVIEW")
            plan, = branch["review_plans"]
            self.assertEqual(branch["selected"], plan["sha256"])
            self.assertEqual(len(plan["auxiliaries"]), 1)
            self.assertEqual(plan["s06"], "UNREPRESENTABLE_OPERATION")
            for record in (branch, branch["base_plan"], plan):
                self.assertFalse(record["execution_authorized"])
                self.assertFalse(record["generation_authorized"])

    def test_two_defensible_alternatives_and_independent_branch(self):
        alternate = self.aux("SDV", "subroformer", "SubRoformer", "mt_189")
        del self.contrasts["branches"]["SDV"]["subroformer:instrumental"]
        earlier = self.run_evaluation()["branches"]
        self.contrasts["branches"]["SDV"]["subroformer:instrumental"] = alternate
        after = self.run_evaluation()["branches"]
        self.assertEqual(after["SDI"], earlier["SDI"])
        self.assertEqual(after["SDV"]["decision"], "PRESENT_ALTERNATIVES")
        self.assertIsNone(after["SDV"]["selected"])
        plans = after["SDV"]["review_plans"]
        self.assertEqual(len(plans), 2)
        self.assertEqual({p["auxiliaries"][0]["source_id"] for p in plans},
                         {"bs-roformer-124:instrumental", "subroformer:instrumental"})
        self.assertEqual(len({p["sha256"] for p in plans}), 2)

    def test_configuration_and_actual_inputs_change_fingerprint(self):
        first = self.run_evaluation()["branches"]["SDV"]["selected"]
        item = self.contrasts["branches"]["SDV"]["bs-roformer-124:instrumental"]
        item["configuration"]["parameters"]["ratio"] = "4:1"
        second = self.run_evaluation()["branches"]["SDV"]["selected"]
        self.assertNotEqual(first, second)
        self.declarations["artifacts"]["base-SDV"]["semantics_ref"] = "synthetic:updated-source"
        third = self.run_evaluation()["branches"]["SDV"]["selected"]
        self.assertNotEqual(second, third)
        self.assertEqual(third, self.run_evaluation()["branches"]["SDV"]["selected"])

    def test_missing_base_blocks_only_its_branch_and_mt81_absence_is_neutral(self):
        del self.declarations["artifacts"]["base-SDV"]
        branches = self.run_evaluation()["branches"]
        self.assertEqual(branches["SDV"]["decision"], "ABSTAIN")
        self.assertEqual(branches["SDI"]["decision"], "SELECT_FOR_REVIEW")
        self.assertEqual(branches["SDI"]["catalog_availability"]["mt_81"], "UNKNOWN")

    def test_metric_only_stays_unknown_and_s02_preference_is_context(self):
        criterion = self.contrasts["branches"]["SDV"]["bs-roformer-124:instrumental"]["criteria"]["vocal_identity"]
        criterion["for"][0]["kind"] = "MEASURED_FACT"
        self.s02 = {"schema": "S02-level1-report-v2", "song_id": "synthetic",
                    "mix": {"sha256": digest("mix")}, "generation_authorized": False,
                    "inputs": {"dossier": {"sha256": digest(json.dumps(self.dossier))}},
                    "branches": {"SDV": {"decision": "SELECT_FOR_REVIEW", "rules": {"R1": {"status": "PRESENT"}}}}}
        out = self.run_evaluation()["branches"]["SDV"]
        self.assertEqual(out["s02_context"]["use"], "CONTEXT_ONLY")
        self.assertEqual(out["decision"], "ABSTAIN")
        self.assertIsNotNone(out["base_plan"])
        item, = out["assessments"].values()
        self.assertEqual(item["criteria"]["vocal_identity"]["state"], "UNKNOWN")
        self.assertEqual(item["auxiliary_post"]["methods"], ["rms"])

    def test_reviewed_material_contradiction_abstains(self):
        settings = self.contrasts["branches"]["SDV"]["bs-roformer-124:instrumental"]
        settings["criteria"]["vocal_identity"]["against"] = [
            {"kind": "LISTENING_OBSERVATION", "ref": "synthetic:counter", "note": "conflicting fixture"}]
        out = self.run_evaluation()["branches"]["SDV"]
        self.assertEqual(out["decision"], "ABSTAIN")
        self.assertIn("MATERIAL_RISK_OR_CONTRADICTION", out["reasons"])
        item, = out["assessments"].values()
        self.assertEqual(item["criteria"]["vocal_identity"]["state"], "RISK")
        self.assertEqual(out["review_plans"], [])

    def test_reject_crossed_role_partial_voice_and_foreign_contrast(self):
        self.dossier["support"]["bs-roformer-124"]["instrumental"]["destination"] = "SDI"
        self.declarations["artifacts"]["bs-roformer-124:vocals"]["semantic_scope"] = "LEAD_ONLY"
        out = self.run_evaluation()["branches"]
        for branch in out.values():
            self.assertEqual(branch["decision"], "ABSTAIN")
            self.assertIn("AUXILIARY_IDENTITY_OR_SCOPE_UNVERIFIED", branch["reasons"])
        self.dossier["support"]["bs-roformer-124"]["instrumental"]["destination"] = "SDV"
        self.contrasts["branches"]["SDV"]["bs-roformer-124:instrumental"]["base_sha256"] = digest("foreign")
        out = self.run_evaluation()["branches"]["SDV"]
        self.assertIn("CONTRAST_SCOPE_OR_IDENTITY_MISMATCH", out["reasons"])

    def test_coverage_or_controls_outside_reference_abstains(self):
        other = self.aux("SDV", "subroformer", "SubRoformer", "mt_189")
        other["configuration"]["fixed_conditions"]["protocol"] = "different"
        self.assertIn("INCONSISTENT_COMPARISON_CONDITIONS", self.run_evaluation()["branches"]["SDV"]["reasons"])
        row = self.dossier["support"]["subroformer"]["instrumental"]["evidence"]["m1"]
        row["completed_frames"] -= 1
        out = self.run_evaluation()["branches"]["SDV"]
        self.assertEqual(out["decision"], "ABSTAIN")
        self.assertIn("AUXILIARY_COVERAGE_INCOMPLETE", out["reasons"])

    def test_no_reviewed_contrast_does_not_turn_metrics_into_a_plan(self):
        self.contrasts["branches"] = {}
        for branch in self.run_evaluation()["branches"].values():
            self.assertEqual(branch["decision"], "ABSTAIN")
            self.assertIsNotNone(branch["base_plan"])
            self.assertEqual(branch["review_plans"], [])


if __name__ == "__main__":
    unittest.main()
