"""Test-only host simulation with in-memory records; no operational authority."""

from dataclasses import replace
import unittest

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.branch_coordinator import BranchCoordinator, BranchPolicy
from alice_sdv_sdi.engines import Engine
from alice_sdv_sdi.route_adapter import PreparedRoute, prepare
import test_route_adapter as adapter_fixtures


def evidence(op, domain=gate.EvidenceDomain.OPERATIONAL):
    # OPERATIONAL-shaped fixtures exercise the trusted port in isolation.
    return tuple(
        gate.VerifiedEvidence(
            id=f"{step.id}:{prop.value}", operation=op, step_id=step.id, property=prop,
            finding=gate.Finding.ACCREDITED, authority="test host", method_revision="test-only",
            record_ref=f"fixture:{step.id}:{prop.value}", reason="test observation",
            interval=(0, op.frame_count), channels=op.channels, domain=domain,
            path_evidence_id=f"{step.id}:{gate.Property.PATH.value}" if prop is gate.Property.PASSAGE else None,
        )
        for step in op.steps for prop in gate.Property
    )


class TestHost:
    def __init__(self):
        self.records = {}
        self.revoked = set()
        self.calls = []
        self.unavailable = False

    def current_evidence(self, operation):
        self.calls.append(operation)
        if self.unavailable:
            raise RuntimeError("test service unavailable")
        return tuple(r for r in self.records.get(operation, ()) if r.id not in self.revoked)


class BranchCoordinatorTest(unittest.TestCase):
    def setUp(self):
        fixtures = adapter_fixtures.RouteAdapterTest()
        fixtures.setUp()
        self.routes = {}
        for name in ("rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d"):
            plan, host = fixtures.fixture(name)
            route = prepare(fixtures.binding, plan.recipe.engine, plan.candidate,
                            f"attempt:{name}", {host.candidate_id: host})
            self.assertIsInstance(route, PreparedRoute)
            self.routes[name] = route
        self.host = TestHost()
        self.coordinator = BranchCoordinator(service=self.host)

    def policy(self, name, *, alternate=False):
        route = self.routes[name]
        return BranchPolicy(route.plan.recipe.engine, route, "revision-1", "test selection", alternate)

    def admit(self, name):
        op = self.routes[name].operation
        self.host.records[op] = evidence(op)

    def outcome(self, name, *, alternate=False):
        return self.coordinator.authorize(self.routes[name], self.policy(name, alternate=alternate))

    def test_branch_independence_for_admissible_abstention_and_incompatible(self):
        for good, other in (("rr-b", "k-e"), ("k-e", "rr-b")):
            with self.subTest(admitted=good):
                self.host.records.clear()
                self.admit(good)
                allowed = self.outcome(good)
                self.assertIs(allowed.status, gate.Status.ADMISSIBLE)
                self.assertIsNotNone(allowed.authorization)
                self.assertIs(self.outcome(other).status, gate.Status.ABSTENTION)
                op = self.routes[other].operation
                self.host.records[op] = (replace(evidence(op)[0], finding=gate.Finding.VIOLATION),)
                denied = self.outcome(other)
                self.assertIs(denied.status, gate.Status.INCOMPATIBLE)
                self.assertIsNone(denied.authorization)
                self.assertEqual(self.outcome(good), allowed)

    def test_review_conflict_and_deterministic_diagnostics(self):
        op = self.routes["rr-b"].operation
        records = evidence(op)
        action = gate.ReviewAction("reconcile evidence", "fixture:authority")
        conflicting = replace(records[0], finding=gate.Finding.VIOLATION, review=action)
        self.host.records[op] = (*records, conflicting)
        first = self.outcome("rr-b")
        self.host.records[op] = tuple(reversed((*records, conflicting)))
        self.assertEqual(self.outcome("rr-b"), first)
        self.assertIs(first.status, gate.Status.REVIEW_REQUIRED)
        self.assertIsNone(first.authorization)
        self.assertTrue(first.decision.conflicts)
        self.assertTrue(any(action in c.review_actions for c in first.decision.criteria))

    def test_alternative_requires_explicit_policy_and_its_own_complete_graph_evidence(self):
        for name in ("rr-a-minus-d", "k-c-plus-d"):
            with self.subTest(recipe=name):
                op = self.routes[name].operation
                self.host.calls.clear()
                self.admit(name)
                refused = self.outcome(name)
                self.assertIn("explicit", refused.reason)
                self.assertIsNone(refused.authorization)
                self.assertFalse(self.host.calls)
                self.host.records[op] = tuple(r for r in evidence(op) if r.step_id == op.steps[0].id)
                partial = self.outcome(name, alternate=True)
                self.assertIs(partial.status, gate.Status.ABSTENTION)
                self.assertIsNone(partial.authorization)
                self.assertTrue(any(c.step_id == op.steps[-1].id and c.finding is gate.Finding.UNRESOLVED
                                    for c in partial.decision.criteria))
                self.admit(name)
                self.assertIsNotNone(self.outcome(name, alternate=True).authorization)

    def test_policy_scope_and_altered_operations_rejected_before_service(self):
        policy = self.policy("rr-b")
        route = policy.route
        for change in (
            replace(route.operation, frame_count=True),
            replace(route.operation, provider_pass_id="other"),
            replace(route.operation, candidate_id="other"),
            replace(route.operation, recipe_revision="other"),
            replace(route.operation, attempt_id="other"),
            replace(route.operation, configuration=replace(route.operation.configuration, mode="1")),
            replace(route.operation, mix=replace(route.operation.mix, sha256="0" * 64)),
        ):
            with self.subTest(operation=change):
                self.assertIsNone(self.coordinator.authorize(replace(route, operation=change), policy).decision)
        for invalid in (replace(policy, branch=Engine.SDI), replace(policy, revision=""), replace(policy, reason="")):
            self.assertIsNone(self.coordinator.authorize(route, invalid).decision)
        self.assertFalse(self.host.calls)

    def test_revalidation_rejects_reuse_and_observes_revocation(self):
        name = "rr-b"
        policy = self.policy(name)
        route = policy.route
        self.admit(name)
        receipt = self.outcome(name).authorization
        self.assertIsNotNone(receipt)
        for other, other_policy in (
            (replace(route, operation=replace(route.operation, attempt_id="other")), policy),
            (route, replace(policy, revision="revision-2")),
            (self.routes["k-e"], self.policy("k-e")),
            (self.routes["rr-a-minus-d"], self.policy("rr-a-minus-d", alternate=True)),
        ):
            with self.subTest(attempt=other.operation.attempt_id, revision=other_policy.revision):
                result = self.coordinator.revalidate(receipt, other, other_policy)
                self.assertIsNone(result.authorization)
                self.assertIsNone(result.decision)
        self.assertIsNone(BranchCoordinator(service=self.host).revalidate(receipt, route, policy).authorization)
        self.assertIsNotNone(self.coordinator.revalidate(receipt, route, policy).authorization)
        self.host.revoked.add(evidence(route.operation)[0].id)
        result = self.coordinator.revalidate(receipt, route, policy)
        self.assertIs(result.status, gate.Status.ABSTENTION)
        self.assertIsNone(result.authorization)

    def test_absent_failed_and_synthetic_evidence_cannot_authorize(self):
        policy = self.policy("k-e")
        op = policy.route.operation
        outcome = BranchCoordinator().authorize(policy.route, policy)
        self.assertIs(outcome.status, gate.Status.ABSTENTION)
        self.assertIsNone(outcome.authorization)
        with self.assertRaises(TypeError):
            self.coordinator.authorize(policy.route, policy, service=self.host)
        self.host.unavailable = True
        outcome = self.outcome("k-e")
        self.assertIs(outcome.status, gate.Status.ABSTENTION)
        self.assertIn("verifier failed", outcome.decision.ignored_evidence[0])
        self.host.unavailable = False
        self.host.records[op] = evidence(op, gate.EvidenceDomain.SYNTHETIC)
        outcome = self.outcome("k-e")
        self.assertIs(outcome.status, gate.Status.ABSTENTION)
        self.assertIsNone(outcome.authorization)
        self.assertFalse(outcome.decision.evidence)

    def test_host_evidence_bound_to_another_attempt_cannot_authorize(self):
        policy = self.policy("rr-b")
        op = policy.route.operation
        other = replace(op, attempt_id="stale-attempt")
        self.host.records[op] = evidence(other)
        result = self.outcome("rr-b")
        self.assertIs(result.status, gate.Status.ABSTENTION)
        self.assertIsNone(result.authorization)
        self.assertFalse(result.decision.evidence)
        self.assertTrue(all("scope does not match" in msg for msg in result.decision.ignored_evidence))

    def test_one_channel_accreditation_does_not_cover_both(self):
        op = self.routes["k-e"].operation
        records = evidence(op)
        self.host.records[op] = (replace(records[0], channels=("L",)), *records[1:])
        result = self.outcome("k-e")
        self.assertIs(result.status, gate.Status.ABSTENTION)
        self.assertIsNone(result.authorization)
