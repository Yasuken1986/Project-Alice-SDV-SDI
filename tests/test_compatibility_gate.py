"""Isolated synthetic state simulations; this suite issues no operational permits."""

from dataclasses import fields, replace
import unittest

from alice_sdv_sdi.compatibility_gate import (
    Artifact, Configuration, EvidenceDomain, Finding, Operand, Operation, Property, ReviewAction,
    Status, Step, VerifiedEvidence, _classify, _criteria, evaluate,
)


class SyntheticRecord(VerifiedEvidence):
    """Test-only record type. The operational boundary rejects it."""


class CompatibilityGateTest(unittest.TestCase):
    def setUp(self):
        mix = Artifact("mix", "a" * 64, "fixture:mix")
        self.estimate = Artifact("instrument", "b" * 64, "fixture:instrument")
        config = Configuration("fixture", "test-family", "test-model", "checkpoint", "1",
                               "c" * 64, "pipeline-1", "instrument")
        self.operation = Operation(
            "song", "run", "attempt", "candidate", "SDV", "instrumental", "recipe-v1",
            "pass", config, mix, mix, (Step("final", (Operand(mix, 1), Operand(self.estimate, -1))),),
            12, 44100,
        )

    def fixtures(self, op=None):
        op = self.operation if op is None else op
        return tuple(SyntheticRecord(
            f"{step.id}:{prop.value}", op, step.id, prop, Finding.ACCREDITED,
            "fixture authority", "test-method", "fixture:record", "synthetic observation",
            (0, op.frame_count), op.channels, EvidenceDomain.SYNTHETIC, ("fixture only",),
            path_evidence_id=f"{step.id}:{Property.PATH.value}" if prop is Property.PASSAGE else None,
        ) for step in op.steps for prop in Property)

    def test_fully_accredited_simulation_and_operational_isolation(self):
        records = self.fixtures()
        self.assertEqual(_classify(_criteria(self.operation, records)), Status.ADMISSIBLE)
        decision = evaluate(self.operation, verifier=lambda _: records)
        self.assertEqual(decision.status, Status.ABSTENTION)
        self.assertFalse(decision.evidence)
        self.assertEqual(len(decision.ignored_evidence), len(records))
        copied = tuple(VerifiedEvidence(**{field.name: getattr(item, field.name)
                                           for field in fields(VerifiedEvidence)}) for item in records)
        decision = evaluate(self.operation, verifier=lambda _: copied)
        self.assertEqual(decision.status, Status.ABSTENTION)
        self.assertFalse(decision.evidence)

    def test_time_evidence_does_not_accredit_component_phase(self):
        records = tuple(item for item in self.fixtures() if item.property is not Property.PHASE)
        criteria = {item.property: item for item in _criteria(self.operation, records)}
        self.assertEqual(criteria[Property.TIME].finding, Finding.ACCREDITED)
        self.assertEqual(criteria[Property.PHASE].finding, Finding.UNRESOLVED)
        self.assertEqual(_classify(tuple(criteria.values())), Status.ABSTENTION)

    def test_review_action_and_transition_to_accreditation_in_simulation(self):
        records = self.fixtures()
        action = ReviewAction("retrieve phase characterization", "fixture calibration archive")
        unresolved = tuple(replace(item, finding=Finding.UNRESOLVED, review=action)
                           if item.property is Property.PHASE else item for item in records)
        criteria = _criteria(self.operation, unresolved)
        self.assertEqual(_classify(criteria), Status.REVIEW_REQUIRED)
        phase = next(item for item in criteria if item.property is Property.PHASE)
        self.assertEqual(phase.review_actions, (action,))
        self.assertEqual(phase.evidence_ids, ("final:component_phase_fidelity",))
        self.assertEqual(_classify(_criteria(self.operation, records)), Status.ADMISSIBLE)

    def test_polarity_or_scale_violation_overrides_missing_evidence(self):
        for prop in (Property.POLARITY, Property.SCALE):
            with self.subTest(prop=prop):
                records = tuple(replace(item, finding=Finding.VIOLATION)
                                if item.property is prop else item for item in self.fixtures()
                                if item.property is not Property.PHASE)
                criteria = _criteria(self.operation, records)
                self.assertEqual(_classify(criteria), Status.INCOMPATIBLE)
                self.assertEqual(next(item for item in criteria if item.property is prop).evidence_ids,
                                 (f"final:{prop.value}",))
        self.assertEqual(_classify(_criteria(self.operation, tuple(
            item for item in self.fixtures() if item.property is not Property.SCALE))), Status.ABSTENTION)

    def test_path_and_passage_are_independent_and_must_link(self):
        for prop in (Property.PATH, Property.PASSAGE):
            with self.subTest(prop=prop):
                records = tuple(item for item in self.fixtures() if item.property is not prop)
                self.assertEqual(_classify(_criteria(self.operation, records)), Status.ABSTENTION)
        unrelated = tuple(replace(item, path_evidence_id="another-path")
                          if item.property is Property.PASSAGE else item for item in self.fixtures())
        self.assertEqual(_classify(_criteria(self.operation, unrelated)), Status.ABSTENTION)

    def test_derived_step_requires_its_own_evidence(self):
        derived = Step("internal", (Operand(self.operation.mix, 1), Operand(self.estimate, -1)))
        final = Step("final", (Operand(self.operation.mix, 1), Operand("internal", -1)))
        op = replace(self.operation, steps=(derived, final))
        records = tuple(item for item in self.fixtures(op) if item.step_id == "final")
        self.assertEqual(_classify(_criteria(op, records)), Status.ABSTENTION)

    def test_stale_artifact_configuration_or_passage_cannot_be_reused(self):
        op = self.operation
        record = VerifiedEvidence("bound", op, "final", Property.PATH, Finding.ACCREDITED,
                                  "mock", "mock-v1", "fixture:record", "scope check", (0, 12), ("L", "R"),
                                  EvidenceDomain.OPERATIONAL)
        changed_estimate = replace(self.estimate, sha256="d" * 64)
        final = Step("final", (Operand(op.mix, 1), Operand(changed_estimate, -1)))
        for changed in (replace(op, steps=(final,)),
                        replace(op, configuration=replace(op.configuration, effective_config_sha256="e" * 64)),
                        replace(op, provider_pass_id="another-pass")):
            with self.subTest(changed=changed):
                decision = evaluate(changed, verifier=lambda _: (record,))
                self.assertEqual(decision.status, Status.ABSTENTION)
                self.assertEqual(decision.ignored_evidence, ("bound: evidence scope does not match the operation",))
                self.assertFalse(decision.evidence)

    def test_partial_positive_and_conflicting_duplicate_records_fail_closed(self):
        op = self.operation
        record = VerifiedEvidence("bound", op, "final", Property.TIME, Finding.ACCREDITED,
                                  "mock", "mock-v1", "fixture:record", "scope check", (0, 12), ("L", "R"),
                                  EvidenceDomain.OPERATIONAL)
        partial = evaluate(op, verifier=lambda _: (replace(record, channels=("L",)),))
        duplicate = evaluate(op, verifier=lambda _: (record, replace(record, finding=Finding.VIOLATION)))
        self.assertEqual(partial.status, Status.ABSTENTION)
        self.assertIn("both channels", partial.ignored_evidence[0])
        self.assertEqual(duplicate.status, Status.ABSTENTION)
        self.assertEqual(duplicate.ignored_evidence, ("bound: duplicate verifier record ID",))

    def test_no_verifier_and_verifier_failure_abstain(self):
        def broken(_):
            raise RuntimeError("backend unavailable")

        self.assertEqual(evaluate(self.operation).status, Status.ABSTENTION)
        decision = evaluate(self.operation, verifier=broken)
        self.assertEqual(decision.status, Status.ABSTENTION)
        self.assertEqual(decision.ignored_evidence, ("operational verifier failed (RuntimeError)",))

    def test_operational_negative_and_review_keep_verified_record_details(self):
        op = self.operation
        record = VerifiedEvidence("finding", op, "final", Property.PHASE, Finding.UNRESOLVED,
                                  "mock", "mock-v1", "fixture:record", "component phase unresolved",
                                  (0, 12), ("L", "R"), EvidenceDomain.OPERATIONAL, ("calibration unavailable",),
                                  ReviewAction("retrieve report", "archive"))
        decision = evaluate(op, verifier=lambda _: (record,))
        self.assertEqual(decision.status, Status.REVIEW_REQUIRED)
        self.assertEqual(decision.evidence, (record,))
        negative = replace(record, finding=Finding.VIOLATION, interval=(3, 4), channels=("R",))
        self.assertEqual(evaluate(op, verifier=lambda _: (negative,)).status, Status.INCOMPATIBLE)
