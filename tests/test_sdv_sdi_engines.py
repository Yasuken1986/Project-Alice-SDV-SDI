"""Synthetic in-memory fixtures; no audio files, MATA runs or model calls."""
from dataclasses import replace
from hashlib import sha256
from itertools import permutations
import struct
import unittest

from alice_sdv_sdi.engines import (
    Artifact, Candidate, Engine, Family, Finding, MATAReference, ModelRun,
    Policy, Role, Run, Stem, SyntheticEvidence, decide_sdi, decide_sdv,
    operations_for, render_synthetic,
)
from mata.streaming import AudioInfo, Result, Status


class EnginesTest(unittest.TestCase):
    def setUp(self):
        self.fixtures = {}
        self.run = Run("decision-1", "synthetic-1", self.artifact("mix", (2, -2), (4, 6)))

    def artifact(self, name, *frames):
        data = b"".join(struct.pack("<dd", *pair) for pair in frames)
        self.fixtures[name] = data
        meta = AudioInfo("SYNTHETIC", "FLOAT64", 64, 44100, 2, len(frames), len(data), 64)
        return Artifact(name, Result(Status.COMPLETE, len(frames), len(frames), 1,
                                     sample_rate=44100, sha256=sha256(data).hexdigest(), info=meta))

    def candidate(self, family, recipe, *specs, name=None):
        name = name or recipe
        origin = ModelRun(name + "-pass", self.run, family, "fixture-source", "fixture-model",
                          "checkpoint-1", "v1", "0" * 64, 0 if family is Family.KARAOKE else None)
        stems = tuple(Stem(slot, role, self.artifact(name + "/" + slot, *data),
                           origin, "fixture semantic: " + role.value)
                      for slot, role, data in specs)
        return Candidate(name, recipe, origin, stems, "fixture estimate semantics")

    def evidence(self, engine, candidate):
        plan = operations_for(engine, self.run, candidate)
        self.assertTrue(plan.operations, plan.reason)
        return tuple(SyntheticEvidence(op, "synthetic fixture", *(Finding.SUPPORTED,) * 4)
                     for op in plan.operations)

    def decide(self, engine, candidates, **kwargs):
        return (decide_sdv if engine is Engine.SDV else decide_sdi)(self.run, candidates, **kwargs)

    def test_all_requested_base_family_formulas_and_signs(self):
        rr, k = Family.REVERB_REMOVAL, Family.KARAOKE
        sdv, sdi = Engine.SDV, Engine.SDI
        a, b, c, d, e = ((1.5, -1), (3, 5)), ((1, -0.5), (2, 4)), ((0.25, -0.25), (0, 1)), (
            (0.5, -0.5), (1, 1)), ((0.75, -0.75), (1, 2))
        cases = (
            (sdv, rr, "rr-b", (("B", Role.INSTRUMENTAL, b),), ((1, -1.5), (2, 2))),
            (sdv, rr, "rr-a-minus-d", (("A", Role.RR_RESTORED, a), ("D", Role.RR_DRY, d)),
             ((1, -1.5), (2, 2))),
            (sdv, rr, "rr-m-minus-e", (("E", Role.VOCAL, e),), e),
            (sdi, rr, "rr-e", (("E", Role.VOCAL, e),), ((1.25, -1.25), (3, 4))),
            (sdi, rr, "rr-d-plus-c", (("C", Role.RR_REVERB, c), ("D", Role.RR_DRY, d)),
             ((1.25, -1.25), (3, 4))),
            (sdi, k, "k-e", (("E", Role.VOCAL, e),), ((1.25, -1.25), (3, 4))),
            (sdi, k, "k-c-plus-d", (("D", Role.K_LEAD, d), ("C", Role.K_BACK, c)),
             ((1.25, -1.25), (3, 4))),
            (sdv, k, "k-b", (("B", Role.INSTRUMENTAL, b),), ((1, -1.5), (2, 2))),
            (sdv, k, "k-a-minus-c", (("A", Role.K_BACK_INSTRUM, a), ("C", Role.K_BACK, c)),
             ((0.75, -1.25), (1, 2))),
        )
        for engine, family, recipe, specs, expected in cases:
            with self.subTest(recipe=recipe):
                candidate = self.candidate(family, recipe, *specs)
                evidence = self.evidence(engine, candidate)
                policy = Policy(engine, self.run, (candidate,), "fixture review")
                decision = self.decide(engine, [candidate], synthetic_evidence=evidence, policy=policy)
                self.assertEqual(render_synthetic(decision, self.fixtures), expected)
                self.assertTrue(all((item.operation.start, item.operation.end) == (0, 2)
                                    for item in evidence))
                if recipe == "rr-m-minus-e":
                    self.assertEqual(evidence[-1].operation.terms[1].operand, evidence[0].operation)

    def test_all_complements_can_supply_each_role_independently(self):
        for family in (Family.BS_ROFORMER, Family.MEL_BAND, Family.BS_POLARFORMER, Family.SUBROFORMER):
            for engine, role, other in ((Engine.SDV, Role.INSTRUMENTAL, Engine.SDI),
                                        (Engine.SDI, Role.VOCAL, Engine.SDV)):
                with self.subTest(family=family, engine=engine):
                    candidate = self.candidate(family, "direct", ("native-output", role, ((1, 0), (0, 1))))
                    evidence = self.evidence(engine, candidate)
                    self.assertEqual(self.decide(engine, [candidate], synthetic_evidence=evidence).state,
                                     "REVIEW_REQUIRED")
                    policy = Policy(engine, self.run, (candidate,), "fixture review")
                    result = self.decide(engine, [candidate], synthetic_evidence=evidence, policy=policy)
                    self.assertEqual(render_synthetic(result, self.fixtures), ((1, -2), (4, 5)))
                    self.assertEqual(operations_for(other, self.run, candidate).state, "INCOMPATIBLE")

    def test_mata_records_never_accredit_subtraction(self):
        candidate = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                                   ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        ref = MATAReference("diagnostic-1", "M5", "complete")
        lag = MATAReference("correspondence-1", "M2", "INSUFFICIENT")
        decision = decide_sdv(self.run, [candidate], mata=[ref, lag], synthetic_evidence=[lag])
        self.assertEqual(decision.mata, (ref, lag))
        self.assertEqual(decision.state, "ABSTENTION")
        self.assertEqual(decision.assessments[0].state, "UNACCREDITED")
        with self.assertRaisesRegex(ValueError, "no selected"):
            render_synthetic(decision, self.fixtures)

    def test_derived_route_needs_both_scoped_checks(self):
        candidate = self.candidate(Family.KARAOKE, "k-c-plus-d",
                                   ("C", Role.K_BACK, ((0, 1), (0, 1))),
                                   ("D", Role.K_LEAD, ((1, 0), (1, 0))))
        inner, final = self.evidence(Engine.SDI, candidate)
        for evidence in [(inner,), (final,), (inner, replace(final, operation=replace(final.operation, end=1))),
                         (inner, replace(final, scale=Finding.UNACCREDITED)), (inner, final, final)]:
            with self.subTest(evidence=evidence):
                result = decide_sdi(self.run, [candidate], synthetic_evidence=evidence)
                self.assertEqual(result.state, "ABSTENTION")
                self.assertEqual(result.assessments[0].state, "UNACCREDITED")
        result = decide_sdi(self.run, [candidate], synthetic_evidence=[
            inner, replace(final, polarity_and_phase=Finding.INCOMPATIBLE)])
        self.assertEqual(result.assessments[0].state, "INCOMPATIBLE")

    def test_cross_pass_configuration_mode_and_semantics_are_blocked(self):
        candidate = self.candidate(Family.KARAOKE, "k-a-minus-c",
                                   ("A", Role.K_BACK_INSTRUM, ((0, 1), (0, 1))),
                                   ("C", Role.K_BACK, ((1, 0), (1, 0))))
        a, c = candidate.stems
        for change in [replace(c, origin=replace(c.origin, add_opt2=1)),
                       replace(c, origin=replace(c.origin, pass_id="another-pass")),
                       replace(c, origin=replace(c.origin, config_sha256="1" * 64)),
                       replace(c, role=Role.RR_REVERB)]:
            with self.subTest(change=change):
                wrong = replace(candidate, stems=(a, change))
                self.assertEqual(operations_for(Engine.SDV, self.run, wrong).state, "INCOMPATIBLE")
        self.assertEqual(operations_for(Engine.SDV, self.run,
                                        replace(candidate, estimate_semantics_ref=None)).state, "UNACCREDITED")

    def test_fallback_requires_scoped_policy_and_preserves_assessments(self):
        base = self.candidate(Family.REVERB_REMOVAL, "rr-b", ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        alternative = self.candidate(Family.KARAOKE, "k-b", ("B", Role.INSTRUMENTAL, ((1, 0), (1, 0))))
        evidence = self.evidence(Engine.SDV, alternative)
        policy = Policy(Engine.SDV, self.run, (base, alternative), "fallback fixture")
        blocked = decide_sdv(self.run, [base, alternative], synthetic_evidence=evidence,
                             policy=replace(policy, engine=Engine.SDI))
        self.assertEqual(blocked.state, "REVIEW_REQUIRED")
        chosen = decide_sdv(self.run, [base, alternative], synthetic_evidence=evidence, policy=policy)
        self.assertEqual(chosen.selected.candidate, alternative)
        self.assertEqual(chosen.assessments[0].state, "UNACCREDITED")
        accepted = decide_sdv(self.run, [alternative, base],
                              synthetic_evidence=self.evidence(Engine.SDV, base))
        self.assertEqual(accepted.state, "SYNTHETIC_BASE")
        self.assertEqual(accepted.selected.candidate, base)

    def test_no_policy_requires_a_sole_admissible_base(self):
        signal = ((1, 0), (1, 0))
        base = self.candidate(Family.REVERB_REMOVAL, "rr-b", ("B", Role.INSTRUMENTAL, signal))
        alternative = self.candidate(Family.KARAOKE, "k-b", ("B", Role.INSTRUMENTAL, signal))
        complement = self.candidate(Family.BS_ROFORMER, "direct", ("instrumental", Role.INSTRUMENTAL, signal))
        for eligible, expected, selected in (
            ((), "ABSTENTION", None),
            ((base,), "SYNTHETIC_BASE", base),
            ((alternative,), "REVIEW_REQUIRED", None),
            ((base, alternative), "REVIEW_REQUIRED", None),
            ((alternative, complement), "REVIEW_REQUIRED", None),
            ((base, alternative, complement), "REVIEW_REQUIRED", None),
        ):
            evidence = tuple(item for candidate in eligible for item in self.evidence(Engine.SDV, candidate))
            for candidates in permutations((base, alternative, complement)):
                with self.subTest(eligible=[c.id for c in eligible], order=[c.id for c in candidates]):
                    decision = decide_sdv(self.run, candidates, synthetic_evidence=evidence)
                    self.assertEqual(decision.state, expected)
                    self.assertEqual(decision.selected.candidate if decision.selected else None, selected)

    def test_explicit_policy_order_wins_with_multiple_admissible_routes(self):
        signal = ((1, 0), (1, 0))
        base = self.candidate(Family.REVERB_REMOVAL, "rr-b", ("B", Role.INSTRUMENTAL, signal))
        alternative = self.candidate(Family.KARAOKE, "k-b", ("B", Role.INSTRUMENTAL, signal))
        evidence = self.evidence(Engine.SDV, base) + self.evidence(Engine.SDV, alternative)
        for preferred in permutations((base, alternative)):
            policy = Policy(Engine.SDV, self.run, preferred, "ordered fixture")
            for candidates in permutations((base, alternative)):
                with self.subTest(preferred=[c.id for c in preferred], order=[c.id for c in candidates]):
                    decision = decide_sdv(self.run, candidates, synthetic_evidence=evidence, policy=policy)
                    self.assertEqual(decision.state, "SYNTHETIC_ROUTE")
                    self.assertEqual(decision.selected.candidate, preferred[0])

    def test_policy_exhaustion_never_selects_base_outside_policy(self):
        base = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                              ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        preferred = self.candidate(Family.KARAOKE, "k-b",
                                   ("B", Role.INSTRUMENTAL, ((1, 0), (1, 0))))
        policy = Policy(Engine.SDV, self.run, (preferred,), "alternative only")
        decision = decide_sdv(self.run, [base, preferred],
                              synthetic_evidence=self.evidence(Engine.SDV, base), policy=policy)
        self.assertEqual(decision.state, "REVIEW_REQUIRED")
        self.assertIsNone(decision.selected)
        self.assertEqual(decision.policy_ref, policy.reference)
        self.assertIn("policy", decision.reason)

        abstention = decide_sdv(self.run, [base, preferred], policy=policy)
        self.assertEqual(abstention.state, "ABSTENTION")
        self.assertIsNone(abstention.selected)
        self.assertIn("policy", abstention.reason)

    def test_invalid_policy_cannot_select_an_admissible_base(self):
        base = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                              ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        evidence = self.evidence(Engine.SDV, base)
        policy = Policy(Engine.SDV, self.run, (base,), "fixture review")
        external = replace(base, id="external")
        changed = replace(base, origin=replace(base.origin, pass_id="different-pass"))
        for bad_policy, reason in (
            (replace(policy, preferred=(base, external)), "outside"),
            (replace(policy, preferred=(changed,)), "outside"),
            (replace(policy, preferred=(base, base)), "duplicate"),
            (replace(policy, engine=Engine.SDI), "scope"),
            (replace(policy, run=replace(self.run, run_id="different-run")), "scope"),
            (replace(policy, reference=" "), "reference"),
        ):
            with self.subTest(reason=reason):
                decision = decide_sdv(self.run, [base], synthetic_evidence=evidence, policy=bad_policy)
                self.assertEqual(decision.state, "REVIEW_REQUIRED")
                self.assertIsNone(decision.selected)
                self.assertIsNone(decision.policy_ref)
                self.assertIn(reason, decision.reason)

    def test_integrity_is_distinct_from_compatible_geometry(self):
        for frames, state in [(((0, 0),), "INCOMPATIBLE"), (((0, 0), (0, 0)), "UNACCREDITED")]:
            candidate = self.candidate(Family.KARAOKE, "k-e", ("E", Role.VOCAL, frames))
            if state == "UNACCREDITED":
                stem, = candidate.stems
                partial = replace(stem.artifact.read, status=Status.INCOMPLETE, completed_frames=1)
                candidate = replace(candidate, stems=(replace(stem, artifact=replace(stem.artifact, read=partial)),))
            self.assertEqual(operations_for(Engine.SDI, self.run, candidate).state, state)

    def test_synthetic_attestations_never_enable_file_artifacts(self):
        candidate = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                                   ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        stem, = candidate.stems
        read = stem.artifact.read
        file_read = replace(read, info=replace(read.info, container="WAV", subtype="DOUBLE"))
        candidate = replace(candidate, stems=(replace(stem, artifact=replace(stem.artifact, read=file_read)),))
        result = decide_sdv(self.run, [candidate], synthetic_evidence=self.evidence(Engine.SDV, candidate))
        self.assertEqual(result.state, "ABSTENTION")
        self.assertIn("operational", result.assessments[0].reason)

    def test_digest_mismatch_and_non_finite_arithmetic_do_not_return_output(self):
        candidate = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                                   ("B", Role.INSTRUMENTAL, ((0, 0), (0, 0))))
        decision = decide_sdv(self.run, [candidate], synthetic_evidence=self.evidence(Engine.SDV, candidate))
        altered = dict(self.fixtures, mix=struct.pack("<dddd", 10, 0, 0, 0))
        with self.assertRaisesRegex(ValueError, "fixture bytes"):
            render_synthetic(decision, altered)
        bad = self.candidate(Family.REVERB_REMOVAL, "rr-b",
                             ("B", Role.INSTRUMENTAL, ((0, 0), (float("inf"), 0))), name="bad")
        decision = decide_sdv(self.run, [bad], synthetic_evidence=self.evidence(Engine.SDV, bad))
        with self.assertRaisesRegex(ValueError, "non-finite"):
            render_synthetic(decision, self.fixtures)
