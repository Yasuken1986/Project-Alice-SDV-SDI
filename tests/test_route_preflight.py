"""Structural preflight over synthetic metadata only."""

from dataclasses import replace
import unittest

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.engines import Engine, Finding, SyntheticEvidence
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.route_adapter import PreparationDiagnostic
from alice_sdv_sdi.route_preflight import StructuralRoute, prepare_route

import test_route_adapter as translation


class RoutePreflightTest(unittest.TestCase):
    def setUp(self):
        self.fixture = translation.RouteAdapterTest()
        self.fixture.setUp()

    def check(self, plan, host, *, binding=None, branch=None):
        return prepare_route(binding or self.fixture.binding, branch or plan.recipe.engine,
                             plan.candidate, "fixture-attempt", {host.candidate_id: host})

    def test_four_translations_abstain_with_unresolved_criteria(self):
        for recipe in ("rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d"):
            with self.subTest(recipe=recipe):
                plan, host = self.fixture.fixture(recipe)
                expected = self.fixture.invoke(plan, host)
                checked = self.check(plan, host)
                self.assertIsInstance(checked, StructuralRoute)
                self.assertEqual(checked.operation, replace(expected.operation, attempt_id="fixture-attempt"))
                self.assertIs(checked.decision.operation, checked.operation)
                self.assertIs(checked.decision.status, gate.Status.ABSTENTION)
                self.assertEqual(checked.decision.evidence, ())
                self.assertEqual({c.step_id for c in checked.decision.criteria},
                                 {step.id for step in checked.operation.steps})
                self.assertFalse(checked.execution_authorized or checked.generation_authorized
                                 or checked.publication_authorized)

    def test_branch_and_host_conflicts_return_preparation_diagnostics(self):
        plan, host = self.fixture.fixture("rr-b")
        self.assertEqual(self.check(plan, host, branch=Engine.SDI).code, "wrong_branch")
        for changed, expected in (
            (replace(host, sources=()), "source_reference_count"),
            (replace(host, provider_input=replace(host.provider_input, sha256="0" * 64)),
             "provider_input_mismatch"),
            (replace(host, configuration=replace(host.configuration, path_revision="")),
             "invalid_configuration"),
            (replace(host, configuration=replace(host.configuration, native_stem="E")),
             "provenance_mismatch"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(self.check(plan, changed).code, expected)
        other, other_host = self.fixture.fixture("k-e")
        self.assertIsInstance(self.check(other, other_host), StructuralRoute)

    def test_geometry_outside_gate_scope_is_rejected(self):
        manifest = self.fixture.manifest
        results = self.fixture.results
        for artifact in (manifest["mix"], *(s["artifact"] for s in manifest["stems"])):
            artifact["m1"]["sample_rate"] = artifact["m1"]["info"]["sample_rate"] = 48000
            name = artifact["source_id"]
            original = results[name]
            results[name] = replace(original, sample_rate=48000,
                                    info=replace(original.info, sample_rate=48000))
        binding = bind_m1_results(manifest, results)
        plan, host = self.fixture.fixture("rr-b", binding)
        self.assertEqual(self.check(plan, host, binding=binding).code, "unsupported_geometry")

    def test_synthetic_findings_stay_outside_gate(self):
        plan, host = self.fixture.fixture("rr-b")
        findings = tuple(SyntheticEvidence(op, "fixture", *(Finding.SUPPORTED,) * 4)
                         for op in plan.operations)
        assessed = replace(plan, findings=findings, state="SYNTHETIC_ADMISSIBLE")
        binding = self.fixture.binding
        catalog = replace(binding.catalog, sdv=tuple(assessed if x is plan else x
                                                    for x in binding.catalog.sdv))
        binding = replace(binding, ingestion=replace(binding.ingestion, catalog=catalog))
        checked = self.check(plan, host, binding=binding)
        self.assertEqual(checked.decision.evidence, ())
        self.assertIs(checked.decision.status, gate.Status.ABSTENTION)
        self.assertFalse(checked.execution_authorized)

    def test_structural_rejection_is_separate_from_evidence_abstention(self):
        # Exercise the real public gate with a broken translation at its boundary.
        from unittest.mock import patch
        plan, host = self.fixture.fixture("rr-b")
        prepared = self.fixture.invoke(plan, host)
        malformed = replace(prepared, operation=replace(prepared.operation, steps=()))
        with patch("alice_sdv_sdi.route_preflight.prepare", return_value=malformed):
            result = self.check(plan, host)
        self.assertEqual(result, PreparationDiagnostic("invalid_gate_structure", "operation",
                                                       "missing final step or final step already materialized"))
