import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from alice_sdv_sdi import prueba_b as b
from alice_sdv_sdi.prueba_b_adjudication import adjudicate
from alice_sdv_sdi.prueba_b_dossier import dossier
import test_prueba_b_dossier as fixtures


class AdjudicationTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.DossierTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        f = fixture.fixture
        self.root = f.root
        self.dossier, self.review, self.compatibility, self.policy, self.output = (
            self.root / f"{name}.json" for name in ("dossier", "review", "compatibility", "policy", "output"))
        base = json.loads(fixture.mata.read_text())
        src = f.source("k_e", "POST_BASE", 16)
        base["k_e"] = {"source": src["path"], "state": "OK", "read": src["m1"],
                       "observations": src["observations"]}
        fixture.mata.write_text(json.dumps(base))
        dossier(f.report_path, self.dossier, base_check=fixture.check, base_mata=fixture.mata)
        b.evaluate(f.report_path, self.review)
        report = json.loads(self.review.read_text())
        flags = dict.fromkeys(("samplewise_compatibility", "acoustic_alignment",
                               "phase_fidelity", "polarity", "scale"), "NOT_VERIFIED")
        self.diagnostic = {
            **report, **flags, "schema": "alice-prueba-b-compatibility-v1",
            "mix_format": f.report["sources"]["mix"]["m1"]["info"],
            "input_review": str(self.review.resolve()), "branches": {},
        }
        for engine, (slot, _) in b._ROLES.items():
            self.diagnostic["branches"][engine.value] = {"decision": "ABSTAIN", "candidates": {}}
            for slug, family in b._FAMILIES.items():
                row = report["branches"][engine.value]["candidates"][slug]
                source = f.report["sources"][row["source"]]
                self.diagnostic["branches"][engine.value]["candidates"][slug] = {
                    **row, **flags, "role": slot, "family": family.value,
                    "format": source["m1"]["info"], "status": "COMPATIBILITY_PARTIAL",
                    "channels": {ch: {"status": "COMPATIBILITY_PARTIAL", "frames": 16,
                                      "peak_lag_frames": 0, "peak_correlation": 0.5,
                                      "zero_lag_correlation": 0.5, "peak_at_limit": False,
                                      "stem_to_mix_rms": 0.5, **flags} for ch in ("L", "R")},
                }
        self.compatibility.write_text(json.dumps(self.diagnostic))
        self.policy_data = {
            "schema": "alice-prueba-b-review-policy-v1", "song_id": f.report["song_id"],
            "inputs": {},
            "branches": {"SDV": {"revision": "fixture-v1", "review_ref": "fixture-listening",
                                 "reason": "reviewed selection for the instrumental scope",
                                 "scope": "instrumental_estimate", "tiers": [["bs-roformer-124:instrumental"]]}},
        }

    def _save_policy(self):
        self.policy_data["inputs"] = {
            key: hashlib.sha256(getattr(self, key).read_bytes()).hexdigest()
            for key in ("dossier", "review", "compatibility")
        }
        self.policy.write_text(json.dumps(self.policy_data))

    def _run(self, policy=True):
        if policy:
            self._save_policy()
        adjudicate(self.dossier, self.review, self.output, compatibility_path=self.compatibility,
                   policy_path=self.policy if policy else None)
        return json.loads(self.output.read_text())

    def test_cli_review_selection_is_independent_reproducible_and_json_only(self):
        self._save_policy()
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        original = Path.open
        permitted = {self.dossier, self.review, self.compatibility, self.policy, self.output}

        def json_only(path, *args, **kwargs):
            self.assertIn(path, permitted)
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", json_only):
            self.assertEqual(b.main(["adjudicate", "--dossier", str(self.dossier), "--review", str(self.review),
                                     "--compatibility", str(self.compatibility), "--policy", str(self.policy),
                                     "--output", str(self.output)]), 0)
        result = json.loads(self.output.read_bytes())
        sdv, sdi = [result["branches"][key] for key in ("SDV", "SDI")]
        self.assertEqual((sdv["decision"], sdv["selected"]), ("SELECTED_FOR_REVIEW", "bs-roformer-124:instrumental"))
        selected = sdv["candidates"][sdv["selected"]]
        self.assertEqual(selected["comparison"]["base"], "rr_b")
        self.assertEqual(sdi["candidates"]["bs-roformer-124:vocals"]["comparison"]["base"], "k_e")
        self.assertEqual(sdi["decision"], "ABSTAIN")
        self.assertEqual(sdv["operational_status"], "ABSTENTION")
        self.assertFalse(result["generation_authorized"])
        self.assertFalse(result["audio_written"])
        self.assertEqual(result["inputs"]["review"]["sha256"], self.policy_data["inputs"]["review"])
        self.assertIsNone(selected["provenance"]["pass_id"])
        self.assertEqual(set(self.root.iterdir()), set(before) | {self.output})
        self.assertTrue(all(p.read_bytes() == contents for p, contents in before.items()))
        other = self.root / "repeat.json"
        adjudicate(self.dossier, self.review, other, compatibility_path=self.compatibility, policy_path=self.policy)
        self.assertEqual(self.output.read_bytes(), other.read_bytes())

    def test_tied_top_tier_abstains_without_using_lower_tier(self):
        self.policy_data["branches"]["SDV"]["tiers"] = [
            ["subroformer:instrumental", "bs-roformer-124:instrumental"], ["mel-band-roformer:instrumental"]
        ]
        branch = self._run()["branches"]["SDV"]
        self.assertEqual(branch["decision"], "ABSTAIN")
        self.assertEqual(branch["tied"], ["bs-roformer-124:instrumental", "subroformer:instrumental"])
        self.assertIsNone(branch["selected"])

    def test_missing_channel_blocks_preferred_route_but_reviewed_fallback_can_advance(self):
        candidate = self.diagnostic["branches"]["SDV"]["candidates"]["bs-roformer-124"]
        del candidate["channels"]["R"]
        self.compatibility.write_text(json.dumps(self.diagnostic))
        self.policy_data["branches"]["SDV"]["tiers"].append(["subroformer:instrumental"])
        branch = self._run()["branches"]["SDV"]
        self.assertEqual(branch["selected"], "subroformer:instrumental")
        self.assertIn("L/R", branch["candidates"]["bs-roformer-124:instrumental"]["reason"])

    def test_wrong_diagnostic_reference_and_changed_policy_input_reject_before_output(self):
        self.diagnostic["input_review"] = "/different/review.json"
        self.compatibility.write_text(json.dumps(self.diagnostic))
        with self.assertRaisesRegex(ValueError, "does not refer"):
            self._run()
        self.assertFalse(self.output.exists())
        self.diagnostic["input_review"] = str(self.review.resolve())
        self.compatibility.write_text(json.dumps(self.diagnostic))
        self._save_policy()
        self.review.write_text(self.review.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "exact evidence"):
            adjudicate(self.dossier, self.review, self.output, compatibility_path=self.compatibility,
                       policy_path=self.policy)
        self.assertFalse(self.output.exists())

    def test_no_policy_or_no_diagnostic_does_not_select(self):
        branches = self._run(policy=False)["branches"]
        self.assertEqual({row["decision"] for row in branches.values()}, {"ABSTAIN"})
        result = self.root / "no-compatibility.json"
        adjudicate(self.dossier, self.review, result)
        branch = json.loads(result.read_text())["branches"]["SDV"]
        self.assertEqual(branch["decision"], "ABSTAIN")
        self.assertIn("missing compatibility diagnostic",
                      branch["candidates"]["bs-roformer-124:instrumental"]["reason"])

    def test_cross_branch_policy_reference_does_not_block_other_branch(self):
        policy = self.policy_data["branches"]
        policy["SDI"] = {**policy["SDV"], "scope": "full_vocal_estimate",
                         "tiers": [["bs-roformer-124:vocals"]]}
        policy["SDV"]["tiers"] = [["bs-roformer-124:vocals"]]
        branches = self._run()["branches"]
        self.assertIn("outside the branch", branches["SDV"]["reason"])
        self.assertEqual(branches["SDV"]["decision"], "ABSTAIN")
        self.assertEqual(branches["SDI"]["selected"], "bs-roformer-124:vocals")
