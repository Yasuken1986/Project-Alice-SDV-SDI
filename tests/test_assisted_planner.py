"""Contract tests: fixtures are JSON metadata, never audio."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi.assisted_planner import plan


def sha(label):
    return hashlib.sha256(label.encode()).hexdigest()


class PlannerTest(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.mix = sha("mix")
        self.dossier = {
            "schema": "alice-prueba-b-dossier-v1", "song_id": "fixture",
            "mix": {"stage": "PRE", "status": "OK", "path": "/absent/mix.flac",
                    "m1": {"sha256": self.mix}},
            "base": {}, "support": {}, "decisions": {"SDV": "ABSTAIN", "SDI": "ABSTAIN"},
        }
        self.declarations = {"schema": "alice-assisted-declarations-v1", "song_id": "fixture",
                             "mix_sha256": self.mix, "artifacts": {}}
        self.review = {"schema": "alice-prueba-b-technical-review-v1", "song_id": "fixture",
                       "mix": {"sha256": self.mix}, "branches": {}}
        for branch, family, model, slot, native, role, scope in (
            ("SDV", "Reverb Removal", "mt_9", "B", "instrum", "instrumental", "INSTRUMENTAL_ESTIMATE"),
            ("SDI", "MVSEP Karaoke", "mt_8", "E", "vocals-full", "vocal", "FULL_VOCAL_ESTIMATE"),
        ):
            sid = f"base-{branch}"
            row = {"source_id": sid, "group": "BASE", "family": family,
                   "destination": branch, "role": role, "slot": native, "mix_ref": "mix",
                   "provenance": {"status": "ROLE_DECLARED", "pass_id": None},
                   "input": {"path": f"/absent/{sid}.wav", "sha256": sha(sid)}}
            self.dossier["base"][branch] = {"family": family, "stems": {slot: row}}
            self.declare(sid, model, scope)
        self.add_auxiliary("SDV", "instrumental", "INSTRUMENTAL_ESTIMATE")
        self.add_auxiliary("SDI", "vocals", "FULL_VOCAL_ESTIMATE")

    def declare(self, sid, model, scope):
        self.declarations["artifacts"][sid] = {
            "sha256": sha(sid), "model_id": model, "mix_sha256": self.mix,
            "semantic_scope": scope, "semantics_ref": f"fixture:{sid}",
        }

    def add_auxiliary(self, branch, role, scope):
        group = "bs-roformer-124"
        sid = f"{group}:{role}"
        identity = {"source": sid, "sha256": sha(sid)}
        row = {
            "source_id": sid, "group": "SUPPORT", "family": "BS-Roformer", "catalog_model_id": "mt_171",
            "destination": branch, "role": role, "mix_ref": "mix",
            "historical_status": "MISSING_PROVENANCE",
            "provenance": {"status": "PARTIAL", "model_id": "mt_171", "slot": role, "pass_id": None},
            "evidence": {"path": f"/absent/{sid}.wav", "status": "OK", "m1": {"sha256": sha(sid)}},
            "levels": identity, "comparison": {"status": "INSUFFICIENT_EVIDENCE"},
        }
        self.dossier["support"].setdefault(group, {})[role] = row
        self.review["branches"][branch] = {
            "decision": "ABSTAIN", "candidates": {group: {
                "source": sid, "evidence": deepcopy(identity), "eligibility": "ELIGIBLE_FOR_REVIEW",
                "candidate_status": "MISSING_PROVENANCE", "provenance": deepcopy(row["provenance"]),
            }},
        }
        self.declare(sid, "mt_171", scope)

    def write(self, name, data):
        output = self.root / f"{name}.json"
        output.write_text(json.dumps(data), encoding="utf-8")
        return output

    def run_plan(self, *, declarations=True):
        paths = {"dossier_path": self.write("dossier", self.dossier),
                 "review_path": self.write("review", self.review)}
        if declarations:
            paths["declarations_path"] = self.write("declarations", self.declarations)
        read_bytes = Path.read_bytes

        def only_reports(path):
            self.assertIn(path, paths.values())
            return read_bytes(path)

        with patch.object(Path, "read_bytes", only_reports):
            return plan(**paths)

    def test_legacy_import_without_audio_preserves_real_fields(self):
        data = self.run_plan(declarations=False)
        sdv = data["branches"]["SDV"]
        self.assertEqual(sdv["state"], "BLOCKED")
        self.assertEqual(sdv["saved_decision"], "ABSTAIN")
        candidate, = sdv["auxiliaries"]
        self.assertEqual(candidate["provenance"], self.dossier["support"]["bs-roformer-124"]["instrumental"]["provenance"])
        self.assertEqual(candidate["saved_eligibility"], "ELIGIBLE_FOR_REVIEW")
        self.assertEqual(candidate["saved_comparison_state"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(candidate["references"][0]["pointer"], "/support/bs-roformer-124/instrumental")
        self.assertEqual(candidate["references"][1]["sha256"], sha(json.dumps(self.review)))

    def test_foreign_review_mix_hash_is_rejected(self):
        self.review["mix"]["sha256"] = sha("another mix")
        with self.assertRaisesRegex(ValueError, "different song or Mix hash"):
            self.run_plan()

    def test_foreign_artifact_hash_is_excluded_locally(self):
        self.review["branches"]["SDI"]["candidates"]["bs-roformer-124"]["evidence"]["sha256"] = sha("unrelated stem")
        data = self.run_plan()["branches"]
        self.assertIn("ARTIFACT_HASH_CONFLICT", data["SDI"]["auxiliaries"][0]["issues"])
        self.assertEqual(data["SDI"]["auxiliaries"][0]["state"], "EXCLUDED")
        self.assertEqual(data["SDV"]["auxiliaries"][0]["state"], "DOCUMENTED")

    def test_missing_or_invalid_primary_hash_leaves_base_and_auxiliary_unknown(self):
        base = self.dossier["base"]["SDV"]["stems"]["B"]
        base["saved_mata"] = {"read": {"sha256": base["input"]["sha256"]}}
        auxiliary = self.dossier["support"]["bs-roformer-124"]["vocals"]
        for primary in (None, "invalid"):
            with self.subTest(primary=primary):
                base["input"]["sha256"] = primary
                auxiliary["evidence"]["m1"]["sha256"] = primary
                branches = self.run_plan()["branches"]
                for record in (branches["SDV"]["base"]["artifacts"]["B"],
                               branches["SDI"]["auxiliaries"][0]):
                    self.assertEqual(record["state"], "UNKNOWN")
                    self.assertEqual(record["sha256"], primary)
                    self.assertEqual(record["issues"], ["ARTIFACT_IDENTITY_MISSING"])
                self.assertEqual(branches["SDV"]["state"], "BLOCKED")
                self.assertEqual(branches["SDI"]["state"], "INVENTORIED")

    def test_base_conflict_requires_two_valid_different_hashes(self):
        base = self.dossier["base"]["SDV"]["stems"]["B"]
        read = base.setdefault("saved_mata", {}).setdefault("read", {})
        for related in (None, "invalid", base["input"]["sha256"]):
            with self.subTest(related=related):
                read["sha256"] = related
                record = self.run_plan()["branches"]["SDV"]["base"]["artifacts"]["B"]
                self.assertNotIn("ARTIFACT_HASH_CONFLICT", record["issues"])
        read["sha256"] = sha("different base")
        record = self.run_plan()["branches"]["SDV"]["base"]["artifacts"]["B"]
        self.assertEqual(record["state"], "EXCLUDED")
        self.assertIn("ARTIFACT_HASH_CONFLICT", record["issues"])

    def test_declaration_still_requires_valid_artifact_hash(self):
        declaration = self.declarations["artifacts"]["base-SDV"]
        declaration["sha256"] = "invalid"
        record = self.run_plan()["branches"]["SDV"]["base"]["artifacts"]["B"]
        self.assertEqual(record["state"], "UNKNOWN")
        self.assertEqual(record["issues"], ["DECLARATION_ARTIFACT_IDENTITY_MISSING"])
        declaration["sha256"] = sha("different declared base")
        record = self.run_plan()["branches"]["SDV"]["base"]["artifacts"]["B"]
        self.assertEqual(record["state"], "EXCLUDED")
        self.assertEqual(record["issues"], ["DECLARATION_HASH_CONFLICT"])

    def test_duplicate_identity_is_excluded_in_both_buckets(self):
        left = self.dossier["support"]["bs-roformer-124"]["instrumental"]
        right = self.dossier["support"]["bs-roformer-124"]["vocals"]
        del self.declarations["artifacts"][right["source_id"]]
        right["source_id"] = left["source_id"]
        data = self.run_plan()["branches"]
        for branch in ("SDV", "SDI"):
            self.assertIn("DUPLICATE_ARTIFACT_IDENTITY", data[branch]["auxiliaries"][0]["issues"])

    def test_wrong_role_and_partial_vocal_scope_are_excluded(self):
        self.dossier["support"]["bs-roformer-124"]["instrumental"]["role"] = "vocals"
        self.declarations["artifacts"]["bs-roformer-124:vocals"]["semantic_scope"] = "LEAD_ONLY"
        result = self.run_plan()["branches"]
        self.assertIn("ROLE_MISMATCH", result["SDV"]["auxiliaries"][0]["issues"])
        self.assertIn("SEMANTIC_SCOPE_MISMATCH", result["SDI"]["auxiliaries"][0]["issues"])

    def test_crossed_base_family_is_excluded(self):
        self.dossier["base"]["SDV"]["family"] = "MVSEP Karaoke"
        record = self.run_plan()["branches"]["SDV"]["base"]["artifacts"]["B"]
        self.assertEqual(record["state"], "EXCLUDED")
        self.assertIn("BASE_FAMILY_MISMATCH", record["issues"])

    def test_absent_mt81_does_not_invalidate_other_auxiliary(self):
        for branch in self.run_plan()["branches"].values():
            self.assertEqual(branch["catalog_availability"]["mt_81"], "UNKNOWN")
            self.assertEqual(branch["catalog_availability"]["mt_171"], "RECORDED")
            self.assertEqual(branch["auxiliaries"][0]["state"], "DOCUMENTED")

    def test_unknown_base_blocks_only_own_branch(self):
        del self.declarations["artifacts"]["base-SDV"]
        data = self.run_plan()["branches"]
        self.assertEqual(data["SDV"]["base"]["state"], "UNKNOWN")
        self.assertEqual(data["SDV"]["state"], "BLOCKED")
        self.assertEqual(data["SDI"]["state"], "INVENTORIED")

    def test_missing_role_is_unknown_not_a_contradiction(self):
        del self.dossier["support"]["bs-roformer-124"]["vocals"]["role"]
        candidate = self.run_plan()["branches"]["SDI"]["auxiliaries"][0]
        self.assertEqual(candidate["state"], "UNKNOWN")
        self.assertIn("ROLE_MISSING", candidate["issues"])

    def test_both_inventories_do_not_select_or_authorize(self):
        result = self.run_plan()
        self.assertFalse(result["generation_authorized"])
        self.assertFalse(result["audio_written"])
        for branch, route, role in (("SDV", "rr-b", "instrumental"), ("SDI", "k-e", "vocals")):
            record = result["branches"][branch]
            self.assertEqual(record["state"], "INVENTORIED")
            self.assertEqual(record["base"]["individual_route"], route)
            self.assertEqual([item["role"] for item in record["auxiliaries"]], [role])
            self.assertFalse(record["generation_authorized"])
            self.assertNotIn("selected", record)

    def test_duplicate_json_key_rejected_before_planning(self):
        source = self.root / "duplicate.json"
        source.write_text('{"schema":"alice-prueba-b-dossier-v1","mix":{},"mix":{}}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            plan(source)


if __name__ == "__main__":
    unittest.main()
