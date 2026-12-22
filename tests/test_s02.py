from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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
        self.assertEqual({vocal["decision"], instrumental["decision"]}, {"SELECT_FOR_REVIEW"})
        self.assertEqual((vocal["selected"], instrumental["selected"]), ("a", "b"))
        self.assertEqual(vocal["basis"], "REVIEWED_CONTRASTS")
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
        tied = s02.select_sdv(self.rows, item)
        self.assertEqual(tied["decision"], "PRESENT_ALTERNATIVES")
        self.assertIsNone(tied["selected"])
        self.assertEqual(tied["alternatives"], ["a", "b"])
        expected = s02.select_sdv(self.rows, item, mode="DES")
        self.assertEqual(expected["subset"], ["a", "b"])
        self.assertEqual(expected, s02.select_sdv(dict(reversed(list(self.rows.items()))),
                                                 item, mode="DES"))
        singleton = s02.select_sdv(self.rows, profile(), mode="DES")
        self.assertEqual(singleton["decision"], "PRESENT_ALTERNATIVES")
        self.assertEqual(singleton["subset"], ["a"])
        self.assertIsNone(singleton["selected"])

    def test_descriptive_measurements_only_present_unranked_alternatives(self):
        self.rows["a"]["mix_comparison"] = {"candidate_minus_mix": {"L": {"rms": 0.4}}}
        self.rows["b"]["mix_comparison"] = {"candidate_minus_mix": {"L": {"rms": 0.01}}}
        decision = s02.select_sdv(self.rows)
        self.assertEqual(decision["decision"], "PRESENT_ALTERNATIVES")
        self.assertEqual(decision["basis"], "TECHNICAL_COMPARISON")
        self.assertEqual(decision["alternatives"], ["a", "b"])
        self.assertIsNone(decision["selected"])
        self.assertTrue(decision["critical_listening_required"])

    def test_active_rule_without_complete_positive_support_blocks_other_rule(self):
        for state in ("REJECTED", "UNCERTAIN", None):
            with self.subTest(state=state):
                item = profile()
                second = profile("R2", "residual_backing_vocals", "tails")
                item["facts"].update(second["facts"])
                item["contrasts"].update(second["contrasts"])
                if state is None:
                    del item["contrasts"]["R2"]["a"]
                else:
                    item["contrasts"]["R2"]["a"]["state"] = state
                self.assertEqual(s02.select_sdv(self.rows, item)["decision"], "ABSTAIN")

    def test_s06_b_requires_new_check_and_c_allows_individual_review(self):
        self.assertEqual(s02._gate_view(gate.Status.REVIEW_REQUIRED,
                                       transformation_required=True), "B")
        self.assertEqual(s02._gate_view(gate.Status.ADMISSIBLE), "A")
        self.rows["a"]["s06"] = {"state": "B"}
        self.rows["b"]["s06"] = {"state": "C"}
        self.rows["c"] = {"reviewable": True, "s06": {"state": "C", "status": gate.Status.INCOMPATIBLE}}
        decision = s02.select_sdv(self.rows)
        self.assertEqual(decision["decision"], "ABSTAIN")
        self.assertEqual(set(decision["excluded_candidates"]), {"a", "c"})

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
        self.assertEqual(report["schema"], s02.REPORT_SCHEMA)
        self.assertEqual(report["mix"]["sha256"], json.loads(review.read_bytes())["mix"]["sha256"])
        self.assertEqual(report["mix"]["channels"], ["L", "R"])
        self.assertEqual(report["indicators"]["spectral_distribution"]["state"], "DESCRIPTIVE")
        self.assertEqual(report["indicators"]["reverb_and_tails"]["state"], "MISSING")
        for branch in report["branches"].values():
            self.assertEqual(branch["decision"], "ABSTAIN")
            self.assertEqual(len(branch["candidates"]), 4)
            self.assertTrue(all(c["reason"] == "missing compatibility diagnostic"
                                for c in branch["candidates"].values()))

    def test_saved_review_is_bound_and_candidate_coverage_preserved(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        paths = {name: Path(temp.name) / f"{name}.json"
                 for name in ("dossier", "review", "compatibility", "profile")}
        documents = _saved_fixture(paths["review"])
        for name, document in documents.items():
            paths[name].write_text(json.dumps(document))
        first = "bs-roformer-124:instrumental"
        second = "mel-band-roformer:instrumental"
        reviewed = profile(first=first, second=second)
        outcomes = reviewed["contrasts"]["R1"]
        outcomes[second]["state"] = "OUT_OF_SCOPE"
        for sid in ("bs-polarformer:instrumental", "subroformer:instrumental"):
            outcomes[sid] = {"state": "REJECTED", "priority": "tails", "refs": ["fixture"]}
        inputs = {name: sha256(paths[name].read_bytes()).hexdigest() for name in documents}
        document = {"schema": s02.REVISION, "song_id": documents["dossier"]["song_id"],
                    "inputs": inputs, "review_ref": "synthetic review", "branches": {"SDV": reviewed}}
        paths["profile"].write_text(json.dumps(document))
        opts = {"profile_path": paths["profile"], "compatibility_path": paths["compatibility"]}
        open_path = Path.open

        def only_json(path, *args, **kwargs):
            self.assertIn(path, paths.values())
            return open_path(path, *args, **kwargs)

        with patch.object(Path, "open", only_json):
            report = s02.select_saved(paths["dossier"], paths["review"], **opts)
        sdv = report["branches"]["SDV"]
        self.assertEqual(sdv["selected"], first)
        self.assertEqual(sdv["rules"]["R1"]["contrasts"][second]["state"], "OUT_OF_SCOPE")
        candidate = sdv["candidates"][first]
        self.assertIsNone(candidate["comparison"])
        self.assertEqual(candidate["mix_comparison"]["reference"], "mix")
        self.assertEqual(candidate["mix_comparison"]["candidate_minus_mix"]["L"]["rms"], 0.125)
        self.assertEqual(candidate["s06"]["state"], "C")
        self.assertEqual(report["branches"]["SDI"]["decision"], "PRESENT_ALTERNATIVES")
        self.assertEqual(report["branches"]["SDI"]["basis"], "TECHNICAL_COMPARISON")
        self.assertFalse(report["generation_authorized"])
        self.assertFalse(report["audio_written"])
        json.dumps(report, allow_nan=False)
        inputs["dossier"] = "wrong"
        paths["profile"].write_text(json.dumps(document))
        with self.assertRaisesRegex(ValueError, "exact inputs"):
            s02.select_saved(paths["dossier"], paths["review"], **opts)


def _saved_fixture(review_path):
    """Construct saved evidence in memory, without running any Prueba B stage."""
    from test_prueba_b_evaluate import TechnicalReviewTests

    cases = TechnicalReviewTests()
    cases.root = review_path.parent
    b, saved = s02.b, s02.saved
    envelope = {"song_id": "S02 synthetic JSON", "generation_authorized": False, "audio_written": False}
    mix = cases.source("mix", "PRE", 16)
    identity = b._level_evidence({"mix": mix}, "mix", "PRE")
    dossier = dict(envelope, schema="alice-prueba-b-dossier-v1", mix=mix, base={}, support={},
                   decisions=dict.fromkeys(saved._BRANCHES, "ABSTAIN"))
    review = dict(envelope, schema="alice-prueba-b-technical-review-v1", mix=identity, branches={})
    diagnostic = dict(envelope, **saved._FLAGS, schema="alice-prueba-b-compatibility-v1",
                      mix=identity, branches={}, mix_format=mix["m1"]["info"], input_review=str(review_path))
    for engine, (slot, _) in b._ROLES.items():
        name = engine.value
        family, stems, _ = saved.BASE[name]
        letter = "B" if name == "SDV" else "E"
        sid, base_slot, role = stems[letter]
        dossier["base"][name] = {"stems": {letter: dict(source_id=sid, family=family,
                                 slot=base_slot, role=role, destination=name, group="BASE")}}
        reviewed = review["branches"][name] = {"decision": "ABSTAIN", "candidates": {}}
        checks = diagnostic["branches"][name] = {"decision": "ABSTAIN", "candidates": {}}
        for slug, family_slug in b._FAMILIES.items():
            sid = f"{slug}:{slot}"
            source = cases.source(sid, "POST_COMPLEMENT", 16)
            source["observations"][0]["value"] = 0.375
            levels = b._level_evidence({sid: source}, sid, "POST_COMPLEMENT")
            provenance = {"status": "PARTIAL", "provider": "MVSEP", "model": slug,
                          "model_id": "mt_171", "slot": slot}
            row = dossier["support"].setdefault(slug, {})
            row[slot] = dict(source_id=sid, family=family_slug.value, role=slot, group="SUPPORT",
                             destination=name, mix_ref="mix", evidence=source, provenance=provenance,
                             levels=levels, historical_status="MISSING_PROVENANCE")
            record = reviewed["candidates"][slug] = dict(
                source=sid, provenance=provenance, eligibility="ELIGIBLE_FOR_REVIEW",
                candidate_status="MISSING_PROVENANCE", evidence=levels)
            channel = dict(saved._FLAGS, status="COMPATIBILITY_PARTIAL", frames=16, peak_lag_frames=0,
                           peak_at_limit=False, zero_lag_correlation=0.5, peak_correlation=0.5,
                           stem_to_mix_rms=0.5)
            checks["candidates"][slug] = dict(record, **saved._FLAGS, role=slot, family=family_slug.value,
                                              status="COMPATIBILITY_PARTIAL", format=source["m1"]["info"],
                                              channels={"L": channel, "R": channel})
    return {"dossier": dossier, "review": review, "compatibility": diagnostic}
