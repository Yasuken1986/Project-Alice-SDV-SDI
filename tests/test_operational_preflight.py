"""Metadata-only fixtures; no audio and no real operational accreditation."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import test_controlled_execution as fixtures

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi import consensus_graph as h3
from alice_sdv_sdi import operational_preflight as h5


class PreflightTest(unittest.TestCase):
    def setUp(self):
        ctl = fixtures.ControlTest()
        ctl.setUp()
        self.addCleanup(ctl.doCleanups)
        self.fixture = ctl
        self.graph, self.plan = ctl.graph, ctl.plan
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        evidence = h5.IssuerKey("ev-1", ctl.trust.evidence_issuer, "EVIDENCE", frozenset({"SDV", "SDI"}),
                                ctl.trust.evidence_key, 60, 150, "ACTIVE")
        approval = h5.IssuerKey("ap-1", ctl.trust.approval_issuer, "APPROVAL", frozenset({"SDV", "SDI"}),
                                ctl.trust.approval_key, 60, 150, "ACTIVE")
        self.registry = h5.TrustRegistry(
            "snapshot", (evidence, approval),
            tuple(h5.BranchTrust(branch, "ev-1", "ap-1", frozenset({"owner"})) for branch in ("SDV", "SDI")),
            frozenset(), 121,
        )
        self.manifest = self.manifest_for(self.graph)

    def manifest_for(self, graph):
        declarations = []
        artifacts = (graph.mix, graph.base[0].artifact, graph.weights.auxiliaries[0].source.artifact)
        for art in artifacts:
            path = self.root / (art.id + ".fixture")
            if not path.exists():
                path.write_bytes(b"These are metadata test fixtures, not audio.")
            declarations.append(h5.DeclaredFile(art, str(path), h5.FileIdentity.from_stat(path.stat())))
        return h5.FileManifest("inventory", graph.sha256, str(self.root), tuple(declarations), 120)

    def receipts(self, **changes):
        evidence = self.fixture.sign(self.fixture.evidence_body(**changes), self.fixture.trust.evidence_key)
        return {"evidence": evidence, "approval": self.fixture.approval(evidence)}

    def check(self, *, registry=None, manifest=None, **receipts):
        preflight = h5.Preflight(registry or self.registry, (manifest or self.manifest,))
        with (patch("builtins.open", side_effect=AssertionError("no content opens")),
              patch("io.open", side_effect=AssertionError("no Path.open")),
              patch("os.open", side_effect=AssertionError("no descriptor opens"))):
            return preflight.check(self.plan, self.graph, **receipts)

    def test_metadata_matches_but_empty_evidence_is_incomplete(self):
        result = self.check(**self.receipts())
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.file_status, "METADATA_MATCH")
        self.assertFalse(result.content_verified_now)
        self.assertEqual(result.evidence_status, "INCOMPLETE")
        self.assertEqual(result.approval_status, "BLOCKED_BY_S06")
        self.assertEqual(result.s06_status, "ABSTENTION")
        self.assertFalse(result.execution_authorized)
        self.assertEqual([key["id"] for key in result.issuer_keys], ["ev-1", "ap-1"])
        self.assertNotIn("key", result.issuer_keys[0])

    def test_absent_registry_and_manifest_unknown_without_implicit_trust(self):
        result = h5.Preflight().check(self.plan, self.graph, **self.receipts())
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.evidence_status, "UNKNOWN")
        self.assertEqual(result.file_status, "UNKNOWN")
        self.assertEqual(result.issuer_keys, ())

    def test_key_status_expiry_scope_and_registered_identity(self):
        ev, ap = self.registry.keys
        for updates, message in (
            ({"keys": (replace(ev, state="REVOKED"), ap)}, "inactive"),
            ({"keys": (replace(ev, branches=frozenset({"SDI"})), ap)}, "branch scope"),
            ({"keys": (replace(ev, valid_until=100), ap)}, "validity"),
            ({"keys": (ap,)}, "not registered"),
            ({"valid_until": 100}, "snapshot expired"),
        ):
            with self.subTest(update=message):
                result = self.check(registry=replace(self.registry, **updates), **self.receipts())
                self.assertEqual(result.status, "BLOCKED")
                self.assertTrue(any(message in reason for reason in result.reasons))
        revoked = self.check(registry=replace(self.registry, keys=(replace(ev, state="REVOKED"), ap)))
        self.assertEqual(revoked.issuer_keys[0]["state"], "REVOKED")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            replace(self.registry, keys=(ev, replace(ap, key=ev.key)))

    def test_signed_synthetic_historical_wrong_issuer_and_outside_key_lifetime(self):
        for changes in ({"domain": "synthetic"}, {"domain": "historical"},
                        {"issuer": "stranger"}, {"issued_at": 50}, {"expires_at": 160}):
            with self.subTest(changes=changes):
                result = self.check(**self.receipts(**changes))
                self.assertEqual(result.status, "BLOCKED")
                self.assertEqual(result.evidence_status, "INVALID")
                self.assertIsNone(result.evidence_sha256)

    def test_stale_files_symlinks_and_wrong_graph_declared_identity(self):
        record, *remaining = self.manifest.files
        bad = replace(record, artifact=replace(record.artifact, sha256="f" * 64))
        stale = self.check(manifest=replace(self.manifest, files=(bad, *remaining)), **self.receipts())
        self.assertEqual(stale.file_status, "REJECTED")
        self.assertTrue(any("identity does not match" in msg for msg in stale.reasons))
        path = Path(record.path)
        path.unlink()
        path.symlink_to(remaining[0].path)
        self.assertEqual(self.check(**self.receipts()).file_status, "REJECTED")
        path.unlink()
        path.write_bytes(b"replacement metadata fixture with a different size")
        changed = self.check(**self.receipts())
        self.assertEqual(changed.file_status, "REJECTED")
        self.assertTrue(any("metadata changed" in msg for msg in changed.reasons))

    def test_revoked_approval_and_cross_branch_receipts_are_rejected(self):
        revoked = self.check(registry=replace(self.registry, revoked_receipts=frozenset({"fixture-approval"})),
                             **self.receipts())
        self.assertEqual(revoked.approval_status, "REJECTED")
        self.assertTrue(any("revoked" in msg for msg in revoked.reasons))
        graph, plan = self.fixture.operation("SDI")
        result = h5.Preflight(self.registry, (self.manifest_for(graph),)).check(plan, graph, **self.receipts())
        self.assertEqual(result.branch, "SDI")
        self.assertEqual(result.file_status, "METADATA_MATCH")
        self.assertEqual(result.evidence_status, "INVALID")
        self.assertEqual(result.approval_status, "REJECTED")
        self.assertTrue(any("different plan or graph" in msg for msg in result.reasons))

    def test_status_only_gate_simulation_keeps_handoff_incapable_of_execution(self):
        # Test only the coordinator's output: no synthetic finding goes through the live gate.
        stub = h3.GraphDecision(self.graph.sha256,
                               gate.Decision(gate.Status.ADMISSIBLE, self.graph, (), (), (), "state simulation"))
        with patch.object(h3, "_evaluate_with_verifier", return_value=stub):
            result = self.check(**self.receipts())
        self.assertEqual(result.status, "READY_FOR_HANDOFF")
        self.assertFalse(result.execution_authorized)
        self.assertFalse(result.generation_authorized)
        self.assertFalse(result.content_verified_now)

    def test_contradictory_s06_state_remains_blocked(self):
        stub = h3.GraphDecision(self.graph.sha256,
                               gate.Decision(gate.Status.INCOMPATIBLE, self.graph, (), (), (), "state simulation"))
        with patch.object(h3, "_evaluate_with_verifier", return_value=stub):
            result = self.check(**self.receipts())
        self.assertEqual(result.evidence_status, "CONTRADICTORY")
        self.assertEqual(result.status, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
