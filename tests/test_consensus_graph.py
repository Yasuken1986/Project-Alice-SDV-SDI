"""Synthetic scalar pairs and evidence fixtures; no readers or renderers."""
from dataclasses import replace
import hashlib
import math
import sys
import unittest

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi import consensus_graph as consensus
from alice_sdv_sdi.engines import Family, Role


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def artifact(sid):
    return gate.Artifact(sid, digest(sid), f"fixture:{sid}")


class SyntheticRecord(gate.VerifiedEvidence):
    """Even a changed domain label cannot pass the exact operational type check."""


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.mix = artifact("mix")
        self.base = self.source("rr", "mt_9", Family.REVERB_REMOVAL, Role.INSTRUMENTAL, "B")
        self.a = self.source("a", "mt_171", Family.BS_ROFORMER, Role.INSTRUMENTAL)
        self.z = self.source("z", "mt_189", Family.SUBROFORMER, Role.INSTRUMENTAL)
        self.params = dict(song_id="fixture", run_id="run", attempt_id="try", engine="SDV",
                           mix=self.mix, frame_count=3, base_recipe="rr-b", base=(self.base,))

    def source(self, sid, model, family, role, slot="instrumental"):
        config = gate.Configuration("fixture", family.value, model, "checkpoint",
                                    "version", digest(model), "recipe", slot)
        return consensus.Source(artifact(sid), model, role, slot, config, self.mix,
                                f"pass:{model}", f"fixture:{model}", (0, 3))

    def graph(self, weights=None, **kwargs):
        return consensus.build(**(self.params | kwargs), weights=weights)

    def weights(self, a=1, z=1, base=2, denominator=4):
        return consensus.Weights(base, denominator, (consensus.WeightedSource(self.z, z),
                                                      consensus.WeightedSource(self.a, a)))

    def evidence(self, graph, step, prop, **kwargs):
        options = dict(finding=gate.Finding.ACCREDITED, authority="fixture", method_revision="test",
                       record_ref="fixture:test", reason="synthetic", interval=(0, graph.frame_count),
                       channels=graph.channels, domain=gate.EvidenceDomain.SYNTHETIC,
                       path_evidence_id=f"{step}:{gate.Property.PATH.value}" if prop is gate.Property.PASSAGE else None)
        return SyntheticRecord(f"{step}:{prop.value}", graph, step, prop, **(options | kwargs))

    def test_existing_v1_path_unchanged(self):
        step = gate.Step("final", (gate.Operand(self.mix, 1), gate.Operand(self.base.artifact, -1)))
        operation = gate.Operation("song", "run", "try", "base", "SDV", "instrumental", "rr-b",
                                   "pass", self.base.configuration, self.mix, self.mix, (step,), 3, 44100)
        decision = gate.evaluate(operation)
        self.assertEqual(decision.status, gate.Status.ABSTENTION)
        self.assertEqual(len(decision.criteria), len(gate.Property))
        self.assertEqual(operation.contract_version, 1)

    def test_base_only_matches_direct_and_derived_recipes(self):
        direct = self.graph()
        self.assertEqual(consensus.base_alternative(self.graph(self.weights())), direct)
        self.assertEqual(consensus._reference_frame(direct, {"mix": (20.0, -5.0), "rr": (4.0, 7.0)}),
                         (16.0, -12.0))
        a = self.source("restored", "mt_9", Family.REVERB_REMOVAL, Role.RR_RESTORED, "A")
        d = self.source("dry", "mt_9", Family.REVERB_REMOVAL, Role.RR_DRY, "D")
        derived = self.graph(base_recipe="rr-a-minus-d", base=(a, d))
        self.assertEqual(consensus._reference_frame(derived, {"mix": (9.0, 8.0), "restored": (4.0, 5.0),
                                                             "dry": (1.0, 2.0)}), (6.0, 5.0))
        self.assertEqual(derived.steps[-2].numerators, (1, -1))
        k = self.source("karaoke", "mt_8", Family.KARAOKE, Role.VOCAL, "E")
        vocal = self.source("vocal", "mt_171", Family.BS_ROFORMER, Role.VOCAL, "vocals")
        sdi = self.graph(consensus.Weights(3, 4, (consensus.WeightedSource(vocal, 1),)),
                         engine="SDI", base_recipe="k-e", base=(k,))
        self.assertEqual(consensus._reference_frame(sdi, {"mix": (20.0, -5.0), "karaoke": (4.0, 8.0),
                                                         "vocal": (0.0, -4.0)}), (17.0, -10.0))

    def test_weighted_stereo_reference_order_and_block_partition(self):
        weights = self.weights()
        graph = self.graph(weights)
        reordered = self.graph(replace(weights, auxiliaries=weights.auxiliaries[::-1]))
        self.assertEqual(graph.sha256, reordered.sha256)
        self.assertEqual(graph.steps[-2].inputs, ("base", "source:a", "source:z"))
        self.assertEqual(graph.steps[-1].inputs, ("mix", "estimate"))
        self.assertIn("base", {step.id for step in graph.steps})
        rows = [
            {"mix": (10.0, -8.0), "rr": (2.0, 0.0), "a": (4.0, -8.0), "z": (8.0, 4.0)},
            {"mix": (9.0, 2.0), "rr": (4.0, 4.0), "a": (0.0, 0.0), "z": (-4.0, -8.0)},
            {"mix": (1.0, 0.0), "rr": (0.0, 8.0), "a": (0.0, 0.0), "z": (0.0, 0.0)},
        ]
        expected = [(6.0, -7.0), (8.0, 2.0), (1.0, -4.0)]
        for size in (1, 2, 3, 7):
            output = [consensus._reference_frame(graph, row)
                      for start in range(0, len(rows), size) for row in rows[start:start + size]]
            self.assertEqual(output, expected)

    def test_zero_terms_removed_before_graph_identity_and_duplicates_rejected(self):
        graph = self.graph(self.weights(a=0, z=1, base=3))
        reduced = self.graph(consensus.Weights(3, 4, (consensus.WeightedSource(self.z, 1),)))
        self.assertEqual(graph, reduced)
        self.assertEqual(graph.sha256, reduced.sha256)
        self.assertEqual(self.graph(self.weights(a=0, z=0, base=4)), self.graph())
        duplicate = consensus.WeightedSource(self.a, 1)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.graph(consensus.Weights(2, 4, (duplicate, duplicate)))

    def test_bad_weights_and_unrepresentable_float_rejected(self):
        for weights in (self.weights(a=-1, base=4), self.weights(base=3),
                        self.weights(denominator=0), self.weights(denominator=True),
                        self.weights(denominator=-4), self.weights(base=0, a=3),
                        self.weights(a=1.0)):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                self.graph(weights)
        huge = 10**400
        with self.assertRaisesRegex(ValueError, "FLOAT64"):
            self.graph(consensus.Weights(huge - 1, huge, (consensus.WeightedSource(self.a, 1),)))

    def test_numeric_reference_rejects_nan_infinity_and_overflow(self):
        graph = self.graph()
        for invalid in (math.nan, math.inf, -math.inf):
            with self.assertRaisesRegex(ValueError, "finite"):
                consensus._reference_frame(graph, {"rr": (1.0, invalid), "mix": (0.0, 1.0)})
        maximum = sys.float_info.max
        with self.assertRaisesRegex(OverflowError, "subtract"):
            consensus._reference_frame(graph, {"rr": (-maximum, 0.0), "mix": (maximum, 1.0)})
        # At a non-dyadic weight the reference rounds; it doesn't claim exact real arithmetic.
        fractional = self.graph(consensus.Weights(1, 3, (consensus.WeightedSource(self.a, 2),)))
        actual = consensus._reference_frame(fractional, {"mix": (1.0, 0.0), "rr": (2.0, 0.0),
                                                         "a": (0.0, 0.0)})
        self.assertLessEqual(abs(actual[0] - 1 / 3), math.ulp(1 / 3))

    def test_cross_branch_base_and_partial_or_crossed_auxiliary_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "base recipe"):
            self.graph(engine="SDI")
        for role in (Role.VOCAL, Role.K_LEAD):
            crossed = replace(self.a, role=role)
            with self.assertRaisesRegex(ValueError, "incompatible role"):
                self.graph(consensus.Weights(1, 2, (consensus.WeightedSource(crossed, 1),)))
        with self.assertRaisesRegex(ValueError, "base operand"):
            self.graph(base=(replace(self.base, configuration=replace(self.base.configuration,
                                                                      family=Family.KARAOKE.value)),))

    def test_base_configuration_model_must_match_source_model(self):
        mismatched = replace(self.base, configuration=replace(self.base.configuration, model="mt_8"))
        with self.assertRaisesRegex(ValueError, "configuration model must match"):
            self.graph(base=(mismatched,))
        result = consensus.evaluate(replace(self.graph(), base=(mismatched,)))
        self.assertEqual(result.status, gate.Status.ABSTENTION)
        self.assertFalse(result.generation_authorized)
        self.assertFalse(result.execution_authorized)

    def test_active_auxiliary_configuration_model_must_match_source_model(self):
        # Change only the model; the catalog family remains BS-Roformer.
        mismatched = replace(self.a, configuration=replace(self.a.configuration, model="mt_81"))
        weights = consensus.Weights(1, 2, (consensus.WeightedSource(mismatched, 1),))
        with self.assertRaisesRegex(ValueError, "configuration model must match"):
            self.graph(weights)
        valid = self.graph(consensus.Weights(1, 2, (consensus.WeightedSource(self.a, 1),)))
        result = consensus.evaluate(replace(valid, weights=weights))
        self.assertEqual(result.status, gate.Status.ABSTENTION)
        zero = consensus.Weights(2, 2, (consensus.WeightedSource(mismatched, 0),))
        self.assertEqual(self.graph(zero), self.graph())

    def test_incomplete_provenance_or_tampered_graph_abstains(self):
        graph = self.graph(base=(replace(self.base, pass_id=None),))
        result = consensus.evaluate(graph)
        self.assertIn("incomplete", result.evidence_decision.reason)
        self.assertEqual(result.subtraction_status, gate.Status.ABSTENTION)
        altered = replace(self.graph(), contract_version=2.0)
        self.assertIsNone(consensus.evaluate(altered).graph_sha256)
        graph = self.graph()
        for updated in (replace(graph, steps=graph.steps[:-1]), replace(graph, sample_rate=48000)):
            self.assertEqual(consensus.evaluate(updated).status, gate.Status.ABSTENTION)

    def test_derived_base_requires_one_pass_and_exact_mix(self):
        a = self.source("restored", "mt_9", Family.REVERB_REMOVAL, Role.RR_RESTORED, "A")
        d = replace(self.source("dry", "mt_9", Family.REVERB_REMOVAL, Role.RR_DRY, "D"),
                    pass_id="other-pass")
        graph = self.graph(base_recipe="rr-a-minus-d", base=(a, d))
        self.assertIn("single pass", consensus.evaluate(graph).evidence_decision.reason)
        other_mix = self.graph(base=(replace(self.base, provider_input=artifact("not-mix")),))
        self.assertIn("original Mix", consensus.evaluate(other_mix).evidence_decision.reason)

    def test_exact_scope_includes_weights_order_pass_and_full_graph(self):
        graph = self.graph(self.weights())
        record = self.evidence(graph, "estimate", gate.Property.PHASE)
        self.assertTrue(gate._matches_scope(graph, record))
        changed = replace(self.a, pass_id="other-pass")
        other_pass = self.graph(consensus.Weights(2, 4, (consensus.WeightedSource(changed, 1),
                                                        consensus.WeightedSource(self.z, 1))))
        for other in (self.graph(self.weights(base=1, a=2)), other_pass, consensus.base_alternative(graph)):
            self.assertNotEqual(graph.sha256, other.sha256)
            self.assertFalse(gate._matches_scope(other, record))

    def test_operational_boundary_rejects_synthetic_including_relabeling(self):
        graph = self.graph(self.weights())
        record = self.evidence(graph, "estimate", gate.Property.PHASE)
        copied = gate.VerifiedEvidence(**vars(record))
        relabeled = replace(record, domain=gate.EvidenceDomain.OPERATIONAL)
        result = consensus._evaluate_with_verifier(graph, verifier=lambda _: (record, copied, relabeled))
        self.assertEqual(result.subtraction_status, gate.Status.ABSTENTION)
        self.assertEqual(len(result.evidence_decision.ignored_evidence), 3)
        self.assertFalse(result.evidence_decision.evidence)
        self.assertFalse(result.generation_authorized)
        self.assertFalse(result.execution_authorized)

    def test_synthetic_reducer_final_needs_all_predecessors(self):
        graph = self.graph(self.weights())
        records = [self.evidence(graph, step.id, prop) for step in graph.steps for prop in gate.Property]
        # Exercise the shared state rules without sending synthetic records through an operational gate.
        self.assertEqual(gate._classify(gate._criteria(graph, tuple(records))), gate.Status.ADMISSIBLE)
        for step in ("source:a", "base", "estimate"):
            incomplete = tuple(item for item in records if item.step_id != step)
            criteria = gate._criteria(graph, incomplete)
            self.assertTrue(all(item.finding is gate.Finding.ACCREDITED for item in criteria
                                if item.step_id == "subtract"))
            self.assertEqual(gate._classify(criteria), gate.Status.ABSTENTION)
        for finding, expected in ((gate.Finding.VIOLATION, gate.Status.INCOMPATIBLE),
                                  (gate.Finding.UNRESOLVED, gate.Status.REVIEW_REQUIRED)):
            changed = tuple(replace(item, finding=finding,
                                    review=gate.ReviewAction("investigate mixture phase", "fixture:review"))
                            if item.step_id == "estimate" and item.property is gate.Property.PHASE else item
                            for item in records)
            self.assertEqual(gate._classify(gate._criteria(graph, changed)), expected)


if __name__ == "__main__":
    unittest.main()
