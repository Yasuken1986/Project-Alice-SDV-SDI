"""Hito 4 integration with metadata only; no fixture accredits a real operation."""
from dataclasses import replace
from copy import deepcopy
import hashlib
import hmac
import json
import unittest
from unittest.mock import patch

from alice_sdv_sdi import assisted_evaluation as h2
from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi import consensus_graph as h3
from alice_sdv_sdi import controlled_execution as h4
from alice_sdv_sdi.engines import Family, Role


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class ControlTest(unittest.TestCase):
    def setUp(self):
        self.mix = gate.Artifact("mix", sha("mix"), "fixture:mix")
        self.trust = h4.HostTrust("evidence-service", "approval-service", b"e" * 32, b"a" * 32,
                                  frozenset({"owner"}), frozenset(), 200)
        self.controller = h4.Controller(self.trust)
        self.graph, self.plan = self.operation("SDV")
        self.binding = h4.bind(self.plan, self.graph)
        clock = patch.object(h4.time, "time", return_value=100)
        clock.start()
        self.addCleanup(clock.stop)

    def source(self, sid, model, family, role, slot, native):
        cfg = gate.Configuration("MVSEP", family.value, model, "checkpoint", "version", sha(model),
                                 "path", native)
        return h3.Source(gate.Artifact(sid, sha(sid), f"fixture:{sid}"), model, role, slot, cfg,
                         self.mix, f"pass:{sid}", f"fixture:provenance:{sid}", (0, 10))

    def record(self, source, *, base):
        vocal = source.role is Role.VOCAL
        cfg = source.configuration
        return {
            "source_id": source.artifact.id, "sha256": source.artifact.sha256,
            "family": "Reverb Removal" if cfg.family == Family.REVERB_REMOVAL.value else cfg.family,
            "role": ("vocal" if base else "vocals") if vocal else "instrumental",
            "slot": cfg.native_stem if base else None,
            "provenance": {"status": "DECLARED", "provider": cfg.provider, "pass_id": source.pass_id,
                           "checkpoint": cfg.checkpoint, "version": cfg.version,
                           "config_sha256": cfg.effective_config_sha256, "model_id": source.model_id,
                           "slot": cfg.native_stem, "provenance_ref": source.provenance_ref},
            "declaration": {"model_id": source.model_id, "sha256": source.artifact.sha256,
                            "mix_sha256": self.mix.sha256, "semantics_ref": "fixture:semantics",
                            "semantic_scope": "FULL_VOCAL_ESTIMATE" if vocal else "INSTRUMENTAL_ESTIMATE"},
        }

    def operation(self, branch, *, auxiliary=True, base_numerator=3):
        vocal = branch == "SDI"
        route, role, native = ("k-e", Role.VOCAL, "vocals-full") if vocal else ("rr-b", Role.INSTRUMENTAL, "instrum")
        base = self.source(f"base-{branch}", "mt_8" if vocal else "mt_9",
                           Family.KARAOKE if vocal else Family.REVERB_REMOVAL, role, "E" if vocal else "B", native)
        slot = "vocals" if vocal else "instrumental"
        aux = self.source(f"aux-{branch}", "mt_171", Family.BS_ROFORMER, role, slot, slot)
        weights = (h3.Weights(base_numerator, 4, (h3.WeightedSource(aux, 4 - base_numerator),))
                   if auxiliary else None)
        graph = h3.build(song_id="fixture", run_id="run", attempt_id="attempt", engine=branch, mix=self.mix,
                         frame_count=10, base_recipe=route, base=(base,), weights=weights)
        config = {"method": "BASE_ONLY", "parameters": {}}
        if auxiliary:
            config = {"method": "ANCHORED_LINEAR_EXPERIMENT_V1",
                      "parameters": {"base_numerator": base_numerator, "auxiliary_numerator": 4 - base_numerator,
                                     "denominator": 4}, "fixed_conditions": {"protocol": "fixture"}}
        plan = h2._plan("fixture", branch, self.mix.sha256, route, self.record(base, base=True),
                        self.record(aux, base=False) if auxiliary else None, config,
                        {"start_frame": 0, "end_frame": 10, "channels": ["L", "R"]},
                        {"review_ref": "fixture:review"} if auxiliary else None)
        return graph, plan

    def resign_plan(self, plan):
        plan["sha256"] = h2._sha({k: v for k, v in plan.items()
                                if k not in ("sha256", "s06", "execution_authorized", "generation_authorized")})

    def sign(self, body, key):
        raw = json.dumps(body, sort_keys=True).encode()
        return h4.SignedReceipt(raw, hmac.digest(key, raw, "sha256"))

    def evidence_body(self, binding=None, **changes):
        binding = binding or self.binding
        # Empty envelope can exercise authentication without making any fixture an operational finding.
        return {"id": "fixture-envelope", "schema": h4.EVIDENCE_SCHEMA, "issuer": self.trust.evidence_issuer,
                "issued_at": 80, "expires_at": 120, "domain": "operational", "records": [],
                "plan_sha256": binding.plan_sha256, "graph_sha256": binding.graph_sha256} | changes

    def approval(self, evidence, **changes):
        body = {"id": "fixture-approval", "schema": h4.APPROVAL_SCHEMA, "issuer": self.trust.approval_issuer,
                "issued_at": 80, "expires_at": 120, "actor": "owner", "action": "AUTHORIZE_EXACT_OPERATION",
                "plan_sha256": self.binding.plan_sha256, "graph_sha256": self.binding.graph_sha256,
                "evidence_sha256": hashlib.sha256(evidence.body).hexdigest()} | changes
        return self.sign(body, self.trust.approval_key)

    def test_exact_binding_and_separate_base_operation(self):
        self.assertEqual(self.binding.graph_sha256, self.graph.sha256)
        base_graph, base_plan = self.operation("SDV", auxiliary=False)
        self.assertEqual(base_graph, h3.base_alternative(self.graph))
        self.assertNotEqual(self.binding, h4.bind(base_plan, base_graph))
        with self.assertRaises(ValueError):
            h4.bind(base_plan, self.graph)

    def test_altered_plan_or_other_graph_rejected(self):
        changed = deepcopy(self.plan)
        changed["configuration"]["fixed_conditions"]["protocol"] = "different"
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            h4.bind(changed, self.graph)
        other, _ = self.operation("SDV", base_numerator=2)
        with self.assertRaisesRegex(ValueError, "coefficients"):
            h4.bind(self.plan, other)

    def test_rehashed_contradictions_are_rejected(self):
        for key, value in (("role", "vocals"), ("source_id", "foreign"), ("sha256", sha("foreign"))):
            with self.subTest(key=key):
                changed = deepcopy(self.plan)
                changed["auxiliaries"][0][key] = value
                self.resign_plan(changed)
                with self.assertRaisesRegex(ValueError, "operand"):
                    h4.bind(changed, self.graph)
        changed = deepcopy(self.plan)
        changed["auxiliaries"][0]["declaration"]["model_id"] = "mt_81"
        self.resign_plan(changed)
        with self.assertRaisesRegex(ValueError, "operand"):
            h4.bind(changed, self.graph)
        changed = deepcopy(self.plan)
        changed["steps"][0]["operands"].reverse()
        self.resign_plan(changed)
        with self.assertRaisesRegex(ValueError, "order"):
            h4.bind(changed, self.graph)

    def test_rehashed_plan_without_base_provenance_ref_is_rejected(self):
        changed = deepcopy(self.plan)
        del changed["base"]["provenance"]["provenance_ref"]
        self.resign_plan(changed)
        with self.assertRaisesRegex(ValueError, "plan operand does not match"):
            h4.bind(changed, self.graph)

    def test_rehashed_plan_with_different_auxiliary_provenance_ref_is_rejected(self):
        changed = deepcopy(self.plan)
        changed["auxiliaries"][0]["provenance"]["provenance_ref"] = "fixture:other-provenance"
        self.resign_plan(changed)
        with self.assertRaisesRegex(ValueError, "plan operand does not match"):
            h4.bind(changed, self.graph)

    def test_default_denies_and_incomplete_evidence_blocks_signed_approval(self):
        default = h4.Controller().check(self.plan, self.graph)
        self.assertEqual(default.approval_status, "NO_TRUST_PROVISIONED")
        evidence = self.sign(self.evidence_body(), self.trust.evidence_key)
        result = self.controller.check(self.plan, self.graph, evidence=evidence, approval=self.approval(evidence))
        self.assertEqual(result.verification.status, gate.Status.ABSTENTION)
        self.assertEqual(result.approval_status, "BLOCKED_BY_S06")
        self.assertFalse(result.execution_authorized)
        self.assertFalse(result.generation_authorized)
        with self.assertRaises(PermissionError):
            self.controller.execute(self.plan, self.graph, evidence=evidence, approval=self.approval(evidence))

    def test_synthetic_relabeling_and_invalid_operational_record_are_rejected(self):
        body = self.evidence_body(domain="synthetic")
        fixture = self.sign(body, self.trust.evidence_key)
        result = self.controller.check(self.plan, self.graph, evidence=fixture)
        self.assertIn("evidence: evidence is not operational", result.reasons)
        relabeled = replace(fixture, body=json.dumps(body | {"domain": "operational"}).encode())
        wrong_issuer = self.sign(self.evidence_body(), self.trust.approval_key)
        malformed = self.sign(self.evidence_body(records=[{"type": "operational"}]), self.trust.evidence_key)
        for receipt in (relabeled, wrong_issuer, malformed, lambda _: []):
            result = self.controller.check(self.plan, self.graph, evidence=receipt)
            self.assertEqual(result.verification.status, gate.Status.ABSTENTION)
            self.assertIsNone(result.evidence_sha256)

    def test_missing_revoked_expired_foreign_or_unapproved_receipt(self):
        evidence = self.sign(self.evidence_body(), self.trust.evidence_key)
        self.assertEqual(self.controller.check(self.plan, self.graph, evidence=evidence).approval_status, "MISSING")
        revoked = h4.Controller(replace(self.trust, revoked_ids=frozenset({"fixture-approval"})))
        inputs = (
            (revoked, self.approval(evidence), "revoked"),
            (self.controller, self.approval(evidence, expires_at=100), "validity"),
            (self.controller, self.approval(evidence, graph_sha256=sha("foreign")), "different plan or graph"),
            (self.controller, self.approval(evidence, evidence_sha256=sha("foreign")), "evidence bundle"),
            (self.controller, self.approval(evidence, actor="reviewer"), "authorized user"),
            (h4.Controller(replace(self.trust, revocation_valid_until=100)), self.approval(evidence), "snapshot expired"),
        )
        for controller, grant, reason in inputs:
            with self.subTest(reason=reason):
                result = controller.check(self.plan, self.graph, evidence=evidence, approval=grant)
                self.assertEqual(result.approval_status, "REJECTED")
                self.assertTrue(any(reason in issue for issue in result.reasons))

    def test_sdv_evidence_and_grant_cannot_transfer_to_sdi(self):
        evidence = self.sign(self.evidence_body(), self.trust.evidence_key)
        sdi_graph, sdi_plan = self.operation("SDI")
        self.assertNotEqual(h4.bind(sdi_plan, sdi_graph), self.binding)
        result = self.controller.check(sdi_plan, sdi_graph, evidence=evidence, approval=self.approval(evidence))
        self.assertEqual(result.approval_status, "REJECTED")
        self.assertIsNone(result.evidence_sha256)
        self.assertTrue(all("different plan or graph" in issue for issue in result.reasons[:2]))

    def test_even_hypothetical_positive_gate_cannot_execute(self):
        evidence = self.sign(self.evidence_body(), self.trust.evidence_key)
        # Simulate a trusted gate result at the host boundary; no fixture evidence is accredited.
        status_only = h3.GraphDecision(self.graph.sha256,
                                       gate.Decision(gate.Status.ADMISSIBLE, self.graph, (), (), (), "test double"))
        with patch.object(h3, "_evaluate_with_verifier", return_value=status_only):
            result = self.controller.check(self.plan, self.graph, evidence=evidence, approval=self.approval(evidence))
            self.assertEqual(result.approval_status, "APPROVED_FOR_EXACT_SCOPE")
            self.assertFalse(result.execution_authorized)
            self.assertFalse(result.generation_authorized)
            with self.assertRaisesRegex(PermissionError, "no audio executor"):
                self.controller.execute(self.plan, self.graph, evidence=evidence, approval=self.approval(evidence))


if __name__ == "__main__":
    unittest.main()
