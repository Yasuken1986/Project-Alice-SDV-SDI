import json
from pathlib import Path
import unittest

from alice_sdv_sdi import compatibility_gate as gate, s02
from test_mata_pipeline import fixture


def profile(rule="R1", fact="high_vocal_reverb", priority="original_reverb",
            first="a", second="b", both=False):
    return {"profile": {"state": "IN_SCOPE", "refs": ["fixture profile"]},
            "facts": {fact: {"state": "PRESENT", "refs": ["fixture finding"]}},
            "contrasts": {rule: {
                first: {"state": "PREFERRED", "refs": ["fixture listening"], "priority": priority},
                second: {"state": "PREFERRED" if both else "REJECTED",
                         "refs": ["fixture listening"], "priority": priority}}}}


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.rows = {key: {"reviewable": True} for key in ("a", "b")}

    def test_independent_branch_profiles_and_priorities(self):
        vocal = s02.select_sdv(self.rows, profile())
        instrumental = s02.select_sdi(self.rows, profile("R5", "base_transient_degradation",
                                                         "attacks", "b", "a"))
        self.assertEqual((vocal["selected"], instrumental["selected"]), ("a", "b"))
        self.assertEqual(vocal["rules"]["R5"]["status"], "NOT_APPLICABLE")
        with self.assertRaises(ValueError):
            s02.select_sdi(self.rows, profile())

    def test_missing_negative_and_ambiguous_remain_distinct(self):
        item = profile()
        item["facts"].update(residual_backing_vocals={"state": "ABSENT", "refs": ["negative"]},
                             extensive_disagreement={"state": "AMBIGUOUS", "refs": ["ambiguous"]})
        decision = s02.select_sdv(self.rows, item)
        self.assertEqual(decision["decision"], "ABSTAIN")
        self.assertEqual([decision["rules"][rid]["status"] for rid in ("R2", "R3", "R6")],
                         ["ABSENT", "AMBIGUOUS", "MISSING"])
        item["profile"]["state"] = "OUT_OF_SCOPE"
        self.assertIn("reviewed profile is ambiguous or out of scope",
                      s02.select_sdv(self.rows, item)["reasons"])

    def test_conflicting_rule_results_do_not_average(self):
        item = profile()
        other = profile("R2", "residual_backing_vocals", "tails", "b", "a")
        item["facts"].update(other["facts"])
        item["contrasts"].update(other["contrasts"])
        self.assertEqual(s02.select_sdv(self.rows, item)["decision"], "ABSTAIN")

    def test_dcs_tie_and_des_deterministic_subset(self):
        item = profile(both=True)
        self.assertEqual(s02.select_sdv(self.rows, item)["decision"], "ABSTAIN")
        expected = s02.select_sdv(self.rows, item, mode="DES")
        self.assertEqual(expected["subset"], ["a", "b"])
        self.assertEqual(expected, s02.select_sdv(dict(reversed(list(self.rows.items()))),
                                                 item, mode="DES"))

    def test_s06_b_requires_new_check_and_c_allows_individual_review(self):
        self.assertEqual(s02._gate_view(gate.Status.REVIEW_REQUIRED,
                                       transformation_required=True), "B")
        self.assertEqual(s02._gate_view(gate.Status.ADMISSIBLE), "A")
        self.rows["a"]["s06"] = {"state": "B"}
        self.rows["b"]["s06"] = {"state": "C"}
        self.assertEqual(s02.select_sdv(self.rows, profile())["decision"], "ABSTAIN")

    def test_live_mata_s06_and_s01_without_audio_writes(self):
        trials = [fixture(name="a"), fixture(name="b"), fixture("SDI", "c"), fixture("SDI", "d")]
        profiles = {"SDV": profile(), "SDI": profile("R5", "base_transient_degradation",
                                                     "attacks", "d", "c")}
        result = s02.select_synthetic(trials, profiles)
        branches = result["branches"]
        self.assertEqual((branches["SDV"]["selected"], branches["SDI"]["selected"]), ("a", "d"))
        self.assertEqual(branches["SDV"]["fallback"]["routes"], ("rr-b", "rr-a-minus-d"))
        self.assertEqual(branches["SDI"]["fallback"]["routes"], ("k-e", "k-c-plus-d"))
        self.assertEqual(branches["SDV"]["candidates"]["a"]["s06_summary"]["state"], "C")
        self.assertFalse(result["generation_authorized"])
        self.assertFalse(result["audio_written"])
        json.dumps(result, allow_nan=False)
        trials[0] = fixture(name="a", transform=lambda x: -x)
        rejected = s02.select_synthetic(trials, profiles)["branches"]
        self.assertEqual(rejected["SDV"]["decision"], "ABSTAIN")
        self.assertFalse(rejected["SDV"]["candidates"]["a"]["reviewable"])
        self.assertEqual(rejected["SDI"]["selected"], "d")

    def test_saved_ellis_json_only(self):
        root = Path(__file__).resolve().parents[1]
        dossier = root / "docs/validacion/elis-prueba-b/dossier-integrado.json"
        review = root / "evidencia/elis/elis-prueba-b-revision-tecnica.json"
        report = s02.select_saved(dossier, review)
        self.assertEqual(report["indicators"]["spectral_distribution"]["state"], "DESCRIPTIVE")
        self.assertEqual(report["indicators"]["reverb_and_tails"]["state"], "MISSING")
        for branch in report["branches"].values():
            self.assertEqual(branch["decision"], "ABSTAIN")
            self.assertEqual(len(branch["candidates"]), 4)
            self.assertTrue(all(c["reason"] == "missing compatibility diagnostic"
                                for c in branch["candidates"].values()))

    def test_saved_review_is_bound_and_candidate_coverage_preserved(self):
        from hashlib import sha256
        from test_prueba_b_adjudication import AdjudicationTests

        fixture = AdjudicationTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        first = "bs-roformer-124:instrumental"
        second = "mel-band-roformer:instrumental"
        reviewed = profile(first=first, second=second)
        outcomes = reviewed["contrasts"]["R1"]
        outcomes[second]["state"] = "OUT_OF_SCOPE"
        for sid in ("bs-polarformer:instrumental", "subroformer:instrumental"):
            outcomes[sid] = {"state": "REJECTED", "priority": "tails", "refs": ["fixture"]}
        inputs = {name: sha256(getattr(fixture, name).read_bytes()).hexdigest()
                  for name in ("dossier", "review", "compatibility")}
        document = {"schema": s02.REVISION, "song_id": fixture.policy_data["song_id"],
                    "inputs": inputs, "review_ref": "synthetic review", "branches": {"SDV": reviewed}}
        fixture.policy.write_text(json.dumps(document))
        opts = {"profile_path": fixture.policy, "compatibility_path": fixture.compatibility}
        report = s02.select_saved(fixture.dossier, fixture.review, **opts)
        sdv = report["branches"]["SDV"]
        self.assertEqual(sdv["selected"], first)
        self.assertEqual(sdv["rules"]["R1"]["contrasts"][second]["state"], "OUT_OF_SCOPE")
        self.assertEqual(report["branches"]["SDI"]["decision"], "ABSTAIN")
        self.assertFalse(report["generation_authorized"])
        inputs["dossier"] = "wrong"
        fixture.policy.write_text(json.dumps(document))
        with self.assertRaisesRegex(ValueError, "exact inputs"):
            s02.select_saved(fixture.dossier, fixture.review, **opts)
