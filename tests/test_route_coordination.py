"""Coordinate real preflight results with synthetic declarations and no host service."""

from dataclasses import replace
import unittest

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.branch_coordinator import BranchPolicy
from alice_sdv_sdi.engines import Finding, SyntheticEvidence
from alice_sdv_sdi.route_adapter import PreparationDiagnostic
from alice_sdv_sdi.route_coordination import coordinate_route
from alice_sdv_sdi.route_preflight import StructuralRoute, prepare_route
import test_route_adapter as translation


class RouteCoordinationTest(unittest.TestCase):
    def setUp(self):
        self.fixture = translation.RouteAdapterTest()
        self.fixture.setUp()

    def fixture_route(self, name, *, allow_alternative=False, binding=None):
        plan, host = self.fixture.fixture(name, binding)
        # Produce the reviewed policy from a separately prepared route.
        reviewed = self.fixture.invoke(plan, host, binding=binding)
        policy = BranchPolicy(plan.recipe.engine, reviewed, "review-1", "explicit choice",
                              allow_alternative)
        preflight = prepare_route(binding or self.fixture.binding, plan.recipe.engine, plan.candidate,
                                  "attempt-1", {host.candidate_id: host})
        self.assertIsInstance(preflight, StructuralRoute)
        return preflight, policy

    def denied(self, preflight, policy):
        result = coordinate_route(preflight, policy)
        self.assertIs(result.status, gate.Status.ABSTENTION)
        self.assertIsNone(result.authorization)
        return result

    def test_all_four_routes_preserve_native_decision(self):
        for name in ("rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d"):
            with self.subTest(recipe=name):
                preflight, policy = self.fixture_route(name, allow_alternative=True)
                outcome = self.denied(preflight, policy)
                self.assertEqual(outcome.decision, preflight.decision)
                self.assertIs(outcome.decision.operation, preflight.operation)
                self.assertIn("no operational verifier", outcome.reason)
                self.assertEqual(outcome.decision.evidence, ())

    def test_crossed_or_missing_policies_do_not_affect_other_branch(self):
        sdv, vocals = self.fixture_route("rr-b")
        sdi, instruments = self.fixture_route("k-e")
        for route, own, other in ((sdv, vocals, instruments), (sdi, instruments, vocals)):
            self.assertIsNone(self.denied(route, other).decision)
            self.assertIsNone(self.denied(route, None).decision)
            self.assertEqual(self.denied(route, own).decision, route.decision)

    def test_alternatives_require_explicit_policy(self):
        for name in ("rr-a-minus-d", "k-c-plus-d"):
            with self.subTest(recipe=name):
                route, policy = self.fixture_route(name)
                outcome = self.denied(route, policy)
                self.assertIsNone(outcome.decision)
                self.assertIn("alternative route requires explicit", outcome.reason)
                self.assertEqual(self.denied(route, replace(policy, allow_alternative=True)).decision,
                                 route.decision)

    def test_exact_policy_rejects_altered_operation_scope(self):
        route, policy = self.fixture_route("rr-b")
        op = policy.route.operation
        for changed in (
            replace(op, candidate_id="other"),
            replace(op, attempt_id="other"),
            replace(op, configuration=replace(op.configuration, path_revision="other")),
            replace(op, steps=()),
        ):
            with self.subTest(operation=changed):
                altered = replace(policy, route=replace(policy.route, operation=changed))
                self.assertIsNone(self.denied(route, altered).decision)
                self.assertEqual(coordinate_route(replace(route, operation=changed), policy).code,
                                 "unbound_preflight")

    def test_preparation_diagnostics_and_unlinked_preflight(self):
        route, policy = self.fixture_route("rr-b")
        diagnostic = PreparationDiagnostic("incomplete_source", "mix", "missing M1")
        self.assertIs(coordinate_route(diagnostic, policy), diagnostic)
        naked = StructuralRoute(route.operation, route.decision)
        self.assertEqual(coordinate_route(naked, policy).code, "unbound_preflight")

    def test_synthetic_findings_cannot_accredit(self):
        plan, _ = self.fixture.fixture("k-e")
        findings = tuple(SyntheticEvidence(op, "fixture", *(Finding.SUPPORTED,) * 4)
                         for op in plan.operations)
        binding = self.fixture.binding
        assessed = replace(plan, findings=findings, state="SYNTHETIC_ADMISSIBLE")
        catalog = replace(binding.catalog, sdi=tuple(assessed if p is plan else p
                                                    for p in binding.catalog.sdi))
        binding = replace(binding, ingestion=replace(binding.ingestion, catalog=catalog))
        route, policy = self.fixture_route("k-e", binding=binding)
        outcome = self.denied(route, policy)
        self.assertEqual(outcome.decision.evidence, ())
        self.assertTrue(all(c.finding is gate.Finding.UNRESOLVED for c in outcome.decision.criteria))
