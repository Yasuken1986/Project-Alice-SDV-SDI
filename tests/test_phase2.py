"""Prepared synthetic cases for phase 2. Execution requires owner authorization."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from alice_sdv_sdi.adaptive import Action, DecisionContext, Need, PROTECTED_PRIORITIES, decide
from alice_sdv_sdi.audio import sha256, write_wav
from alice_sdv_sdi.coverage import (
    ListeningReview, Requirement, ReviewState, compare_coverage, observation_coverage,
)
from alice_sdv_sdi.observation import EvidenceStatus, Observation, Region, Source, StereoEnergyObserver, observe_wav
from alice_sdv_sdi.selection import (
    Branch, Candidate, Catalog, Model, SemanticStatus, base_catalog,
)


class AdaptiveCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.catalog = base_catalog()
        self.catalog.register(Model("additional", "Complement", Branch.SDV, "vocal",
                                    checkpoint="v1", configuration="cfg-v1"))
        self.base = self.make_candidate("base", "mvsep-reverb-removal")
        self.alt = self.make_candidate("alt", "additional")
        self.source_base = self.make_source(self.base, None, None)
        self.source_alt = self.make_source(self.alt, "v1", "cfg-v1")
        self.observer = StereoEnergyObserver("energy-v1")
        self.region = Region(0, 2)
        self.requirements = (Requirement(self.region, "L", "mean_square"),
                             Requirement(self.region, "R", "mean_square"))

    def make_candidate(self, ident, model_id):
        path = self.root / (ident + ".wav")
        write_wav(path, [(0.5, 0.25), (1.0, 0.0)])
        return Candidate(ident, model_id, Branch.SDV, "declared origin",
                         "wav-float32-44100-stereo", "vocal", True, True,
                         str(path), sha256(path), "voice", SemanticStatus.CONFIRMED,
                         "documented semantic review")

    def make_source(self, candidate, checkpoint, configuration):
        return Source("song", candidate.id + "-source", candidate.file_path,
                      candidate.file_sha256, "input inventory", "mix-timeline", 44100,
                      candidate.id, candidate.branch.value, candidate.semantics,
                      candidate.semantic_status.value, candidate.model_id, checkpoint,
                      candidate.component, configuration)

    def observations(self):
        return (observe_wav(self.source_base, self.observer, region=self.region),
                observe_wav(self.source_alt, self.observer, region=self.region))

    def test_stereo_energy_read_only_and_provenance(self):
        before = sha256(Path(self.base.file_path))
        observations = observe_wav(self.source_base, self.observer, region=self.region)
        left = next(o for o in observations if o.channel == "L" and o.feature == "mean_square")
        right = next(o for o in observations if o.channel == "R" and o.feature == "mean_square")
        self.assertEqual((left.value, right.value), (0.625, 0.03125))
        self.assertEqual(left.source.file_sha256, before)
        self.assertEqual(sha256(Path(self.base.file_path)), before)

    def test_missing_incomplete_and_unobserved_regions(self):
        observations = observe_wav(self.source_base, self.observer, region=Region(0, 3))
        self.assertTrue(all(o.status == EvidenceStatus.INCOMPLETE for o in observations))
        coverage = observation_coverage(self.source_base, self.requirements, observations)
        self.assertFalse(coverage.complete)
        self.assertEqual(len(coverage.unknown), 2)
        self.assertFalse(observation_coverage(self.source_base, self.requirements, ()).complete)

    def test_comparison_rejects_missing_checkpoint_even_with_matching_measurements(self):
        base_obs, alt_obs = self.observations()
        comparison = compare_coverage(self.requirements, ((self.source_base, base_obs),
                                                           (self.source_alt, alt_obs)))
        self.assertFalse(comparison.comparable)
        self.assertIn("candidate identity or confirmed comparable semantics missing", comparison.reasons)

    def test_comparable_coverage_and_different_configuration(self):
        # Synthetic catalog entries deliberately use explicit checkpoints for both candidates.
        source_base = replace(self.source_base, checkpoint="base-v1", configuration="base-cfg")
        base_obs = observe_wav(source_base, self.observer, region=self.region)
        alt_obs = observe_wav(self.source_alt, self.observer, region=self.region)
        comparison = compare_coverage(self.requirements, ((source_base, base_obs), (self.source_alt, alt_obs)))
        self.assertTrue(comparison.comparable)
        different = tuple(replace(o, configuration="different") for o in alt_obs)
        self.assertFalse(compare_coverage(self.requirements, ((source_base, base_obs),
                                                               (self.source_alt, different))).comparable)

    def test_observer_plugin_and_channel_mismatch(self):
        class FutureObserver:
            def observe(self, source, frames, *, region):
                return (Observation(source, region, "L", "future_feature", 1.0, "arbitrary-unit",
                                    "future-observer", "1", "fixed-config",
                                    EvidenceStatus.OBSERVED),)

        extra = observe_wav(self.source_alt, FutureObserver(), region=self.region)
        requirement = (Requirement(self.region, "L", "future_feature"),)
        self.assertTrue(observation_coverage(self.source_alt, requirement, extra).complete)
        self.assertFalse(observation_coverage(self.source_alt,
                          (Requirement(self.region, "R", "future_feature"),), extra).complete)

    def test_no_evidence_retains_base_and_missing_base_requests_review(self):
        keep = decide(DecisionContext("run", "song", Branch.SDV, self.base, self.alt), self.catalog)
        self.assertEqual(keep.action, Action.MAINTAIN_BASE)
        missing = decide(DecisionContext("run", "song", Branch.SDI, None, None), self.catalog)
        self.assertEqual(missing.action, Action.REQUEST_REVIEW)

    def test_propose_then_abstain_and_trace_uncertainty(self):
        need = Need("Possible lost tails", self.source_base.source_id, self.region,
                    "declared by reviewer", "hypothesis only")
        context = DecisionContext("run", "song", Branch.SDV, self.base, self.alt, need)
        self.assertEqual(decide(context, self.catalog).action, Action.PROPOSE_COMPARISON)
        base_obs, alt_obs = self.observations()
        comparison = compare_coverage(self.requirements, ((self.source_base, base_obs),
                                                           (self.source_alt, alt_obs)))
        result = decide(replace(context, comparison=comparison, requirements=self.requirements), self.catalog)
        self.assertEqual(result.action, Action.ABSTAIN)
        self.assertIn("Possible lost tails", result.to_json())
        self.assertEqual(result.base_candidate_id, "base")

    def test_specific_comparison_and_human_review_gate_alternative(self):
        catalog = Catalog()
        catalog.register(Model("mvsep-reverb-removal", "MVSEP Reverb Removal", Branch.SDV,
                               "vocal", checkpoint="base-v1", configuration="base-cfg",
                               is_base=True))
        catalog.register(self.catalog.get("additional"))
        base_source = replace(self.source_base, checkpoint="base-v1", configuration="base-cfg")
        base_obs = observe_wav(base_source, self.observer, region=self.region)
        alt_obs = observe_wav(self.source_alt, self.observer, region=self.region)
        comparison = compare_coverage(self.requirements, ((base_source, base_obs),
                                                           (self.source_alt, alt_obs)))
        need = Need("Possible lost tails", base_source.source_id, self.region,
                    "declared by reviewer", "not proof of a defect")
        context = DecisionContext("run", "song", Branch.SDV, self.base, self.alt, need,
                                  comparison, self.requirements)
        self.assertEqual(decide(context, catalog).action, Action.REQUEST_REVIEW)
        review = ListeningReview("listener", "song", "SDV", "mix-timeline",
                                 ((self.base.id, self.base.file_sha256),
                                  (self.alt.id, self.alt.file_sha256)), (self.region,),
                                 tuple(sorted(PROTECTED_PRIORITIES[Branch.SDV])),
                                 "prefer_complement", "better tails, protected attributes preserved",
                                 ReviewState.COMPLETE, protected_preserved=True)
        decision = decide(replace(context, review=review), catalog)
        self.assertEqual(decision.action, Action.CONSIDER_ALTERNATIVE)
        self.assertEqual(decision.base_candidate_id, "base")
        self.assertIn("mean_square", decision.to_json())
        partial = replace(review, passages=(Region(0, 1),))
        self.assertEqual(decide(replace(context, review=partial), catalog).action,
                         Action.REQUEST_REVIEW)
        bad_review = replace(review, protected_preserved=False)
        self.assertEqual(decide(replace(context, review=bad_review), catalog).action,
                         Action.REQUEST_REVIEW)
        wrong_hash = replace(review, candidates=((self.base.id, "wrong"), review.candidates[1]))
        self.assertEqual(decide(replace(context, review=wrong_hash), catalog).action,
                         Action.REQUEST_REVIEW)

    def test_sdv_and_sdi_are_independent_with_extensible_catalog(self):
        path = self.root / "instrumental.wav"
        write_wav(path, [(0.5, 0.5), (0.0, 0.0)])
        instrumental = Candidate("inst", "mvsep-karaoke", Branch.SDI, "origin",
                                  "wav-float32-44100-stereo", "instrumental", True, True,
                                  str(path), sha256(path))
        vocal_need = Need("tails", self.source_base.source_id, self.region,
                          "reviewer note", "unverified")
        vocal = decide(DecisionContext("run", "song", Branch.SDV, self.base, self.alt,
                                        vocal_need), self.catalog)
        music = decide(DecisionContext("run", "song", Branch.SDI, instrumental, None),
                       self.catalog)
        self.assertEqual(vocal.action, Action.PROPOSE_COMPARISON)
        self.assertEqual(music.action, Action.MAINTAIN_BASE)
        self.assertEqual(music.base_candidate_id, "inst")

    def test_human_review_is_a_record_not_an_automatic_listener(self):
        review = ListeningReview("listener", "song", "SDV", "mix-timeline",
                                 ((self.base.id, self.base.file_sha256),
                                  (self.alt.id, self.alt.file_sha256)),
                                 (self.region,), ("timbre", "tails"),
                                 "prefer_complement", "described listening", ReviewState.COMPLETE)
        self.assertIn("listener", review.to_json())
        self.assertEqual(review.state, ReviewState.COMPLETE)


if __name__ == "__main__":
    unittest.main()
