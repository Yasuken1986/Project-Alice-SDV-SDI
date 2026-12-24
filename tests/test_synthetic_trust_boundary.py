"""Test without H6 on this branch; also runnable from the original H6 checkout."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from alice_sdv_sdi.synthetic_trust_boundary import SyntheticTrustBoundary
from test_synthetic_contract_adapter import fixture, seal

try:
    from alice_sdv_sdi import consensus_graph as h3, operational_provisioning as h6
except ImportError:
    h6 = None


class MissingOriginalTest(unittest.TestCase):
    def test_fails_closed_when_contract_is_missing(self):
        with patch.dict("sys.modules", {"alice_sdv_sdi.operational_provisioning": None}):
            boundary = SyntheticTrustBoundary(snapshot=None, pinned_sha256=None, secret_dir=None)
        result = boundary.check(None, branch="SDV", plan_sha256=None, graph=None,
                                mix=None, stems=None, fixture_evidence=None)
        self.assertEqual((result.status, result.reason), ("BLOCKED", "ORIGINAL_CONTRACTS_UNAVAILABLE"))
        self.assertFalse(result.execution_authorized or result.generation_authorized)


@unittest.skipIf(h6 is None, "original H5/H6 checkout not loaded")
class OriginalTrustTest(unittest.TestCase):
    def setUp(self):
        from test_operational_provisioning import ProvisionTest, digest

        self.digest = digest
        self.host_fixture = ProvisionTest()
        self.addCleanup(self.host_fixture.doCleanups)
        self.host_fixture.setUp()
        no_files = patch.object(h6.h5, "_files", side_effect=AssertionError("inventory lookup is forbidden"))
        no_files.start()
        self.addCleanup(no_files.stop)

    def operation(self, branch):
        from alice_sdv_sdi.compatibility_gate import Artifact, Configuration
        from alice_sdv_sdi.engines import Role

        case = fixture(branch)
        raw = case[2]
        def source(row):
            return h3.Source(
                Artifact(**row["artifact"]), row["model_id"], Role(row["role"]), row["slot"],
                Configuration(**row["configuration"]), Artifact(**row["provider_input"]),
                row["pass_id"], row["provenance_ref"], tuple(row["interval"]), tuple(row["channels"]))

        w = raw["weights"]
        graph = h3.build(
            **{k: raw[k] for k in ("song_id", "run_id", "attempt_id", "engine", "frame_count", "base_recipe")},
            mix=Artifact(**raw["mix"]), base=tuple(map(source, raw["base"])),
            weights=h3.Weights(w["base_numerator"], w["denominator"],
                               (h3.WeightedSource(source(w["auxiliaries"][0]["source"]),
                                                  w["auxiliaries"][0]["numerator"]),)))
        return graph, case

    def check(self, graph, case, **receipts):
        if receipts.get("evidence") is not None and not isinstance(receipts["evidence"], dict):
            self.host_fixture.enroll(receipts)
        raw = json.dumps(self.host_fixture.doc).encode()
        boundary = SyntheticTrustBoundary(snapshot=raw, pinned_sha256=self.digest(raw),
                                          secret_dir=self.host_fixture.root)
        report, plan, _, mix, stems, evidence = case
        result = boundary.check(report, branch=graph.engine, plan_sha256=plan["sha256"], graph=graph,
                                mix=mix, stems=stems, fixture_evidence=evidence, **receipts)
        self.assertEqual(result.status, "BLOCKED")
        self.assertFalse(result.execution_authorized or result.generation_authorized)
        return result

    def test_fixture_receipts_are_separate_and_cannot_be_relabelled(self):
        graph, case = self.operation("SDV")
        result = self.check(graph, case, evidence=case[-1])
        self.assertEqual(result.reason, "ORIGINAL_RECEIPTS_REQUIRED")
        receipts = self.host_fixture.complete_receipts(graph, case[1], domain="synthetic")
        result = self.check(graph, case, **receipts)
        self.assertEqual(result.preflight.evidence_status, "INVALID")
        self.assertIn("evidence is not operational", " ".join(result.preflight.reasons))
        original = receipts["evidence"]
        receipts["evidence"] = replace(original, body=original.body.replace(b'"synthetic"', b'"operational"'))
        result = self.check(graph, case, **receipts)
        self.assertEqual(result.preflight.evidence_status, "INVALID")
        self.assertIn("authentication failed", " ".join(result.preflight.reasons))

    def test_unverifiable_provenance_or_identity_blocks_before_preflight(self):
        graph, case = self.operation("SDV")
        case[1]["base"]["provenance"]["status"] = "UNKNOWN"
        seal(case[1])
        result = self.check(graph, case)
        self.assertEqual(result.trial.status, "ABSTAIN")
        graph, case = self.operation("SDV")
        result = self.check(replace(graph, base=(replace(graph.base[0], model_id="mt_8"),)), case)
        self.assertEqual(result.trial.status, "BLOCKED")
        self.assertIsNone(result.preflight)

    def test_explicit_approval_checked_even_when_execution_is_disabled(self):
        graph, case = self.operation("SDV")
        receipts = self.host_fixture.complete_receipts(graph, case[1])
        result = self.check(graph, case, **receipts)
        self.assertEqual(result.trial.status, "CALCULABLE")
        self.assertEqual(result.preflight.approval_status, "APPROVED_FOR_EXACT_SCOPE")
        self.assertEqual(result.preflight.file_status, "UNKNOWN")
        evidence = receipts["evidence"]
        for approval, expected in ((None, "MISSING"),
                                   (replace(receipts["approval"], mac=bytes(32)), "REJECTED"),
                                   (self.host_fixture.ctl.approval(evidence, graph_sha256="0" * 64), "REJECTED")):
            with self.subTest(expected=expected):
                self.assertEqual(self.check(graph, case, evidence=evidence, approval=approval)
                                 .preflight.approval_status, expected)

    def test_sdv_profile_cannot_approve_sdi(self):
        sdv, case = self.operation("SDV")
        receipts = self.host_fixture.complete_receipts(sdv, case[1])
        sdi, case = self.operation("SDI")
        result = self.check(sdi, case, **receipts)
        self.assertEqual(result.trial.status, "CALCULABLE")
        self.assertEqual(result.preflight.branch, "SDI")
        self.assertIn("no explicit trust profile", " ".join(result.preflight.reasons))
