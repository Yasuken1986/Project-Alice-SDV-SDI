"""Only ephemeral test keys, test-only attestations and non-audio byte fixtures."""
from contextlib import ExitStack
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import secrets
import unittest
from unittest.mock import patch

import test_operational_preflight as fixtures
from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi import operational_provisioning as h6


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class ProvisionTest(unittest.TestCase):
    def setUp(self):
        host = fixtures.PreflightTest()
        host.setUp()
        self.addCleanup(host.doCleanups)
        self.host = host
        self.ctl = host.fixture
        self.root = host.root / "private"
        self.root.mkdir(mode=0o700)
        self.ctl.trust = replace(self.ctl.trust, evidence_key=secrets.token_bytes(32),
                                 approval_key=secrets.token_bytes(32))
        self.keys = [self.ctl.trust.evidence_key, self.ctl.trust.approval_key]
        rows = []
        for issuer, key in zip(host.registry.keys, self.keys, strict=True):
            path = self.root / (digest(key) + ".key")
            path.write_bytes(key)
            path.chmod(0o600)
            rows.append(issuer.audit() | {"key_sha256": digest(key), "branches": ["SDV"]})
        self.receipts = host.receipts()
        self.doc = dict(schema="alice-operational-trust-v1", snapshot_id="test", valid_until=125,
                        keys=rows, branches=[dict(branch="SDV", evidence_key_id="ev-1",
                                                  approval_key_id="ap-1", users=["owner"])],
                        revoked_receipts=[], operational_evidence_sha256=[])
        self.enroll(self.receipts)

    def enroll(self, receipts):
        self.doc["operational_evidence_sha256"] = [digest(receipts["evidence"].body)]

    def provision(self, pin=None, *, manifests=None):
        raw = json.dumps(self.doc).encode()
        return h6.provision(raw, pinned_sha256=pin or digest(raw), secret_dir=self.root,
                            manifests=(self.host.manifest,) if manifests is None else manifests)

    def check(self, receipts):
        return self.provision().check(self.host.plan, self.host.graph, **receipts)

    def complete_receipts(self, graph, plan, *, domain="operational"):
        # Wire-format conformance fixtures in an isolated test trust store.
        # These are assertions for the reducer, not observations from real files.
        binding = self.ctl.controller.check(plan, graph).binding
        records = [
            dict(id=f"{step.id}:{prop.value}", step_id=step.id, property=prop.value,
                 finding="accredited", method_revision="test-only-v1",
                 record_ref=f"fixture:{step.id}:{prop.value}", reason="test-only assertion",
                 interval=[0, graph.frame_count], channels=list(graph.channels),
                 limitations=[], review=None,
                 path_evidence_id=(f"{step.id}:{gate.Property.PATH.value}"
                                   if prop is gate.Property.PASSAGE else None))
            for step in graph.steps for prop in gate.Property
        ]
        scope = dict(plan_sha256=binding.plan_sha256, graph_sha256=binding.graph_sha256)
        body = self.ctl.evidence_body(binding, records=records, domain=domain)
        evidence = self.ctl.sign(body, self.keys[0])
        return dict(evidence=evidence, approval=self.ctl.approval(evidence, **scope))

    def test_full_handoff_uses_real_s06_and_separate_content_check(self):
        graph, plan = self.host.graph, self.host.plan
        for item in self.host.manifest.files:
            Path(item.path).write_bytes(item.artifact.id.encode())
        manifest = self.host.manifest_for(graph)
        receipts = self.complete_receipts(graph, plan)
        self.enroll(receipts)
        installed = json.dumps(self.doc).encode()
        pin = digest(installed)
        # The pin is fixed by the test host before receipt of the snapshot bytes.
        with self.assertRaisesRegex(ValueError, "untrusted snapshot"):
            h6.provision(installed + b" ", pinned_sha256=pin, secret_dir=self.root)
        host = h6.provision(installed, pinned_sha256=pin, secret_dir=self.root, manifests=(manifest,))
        with patch("os.pread", side_effect=AssertionError("preflight must not read contents")):
            report = host.check(plan, graph, **receipts)
        self.assertEqual(report.status, "READY_FOR_HANDOFF", report.reasons)
        self.assertEqual(report.s06_status, "ADMISSIBLE")
        self.assertEqual(report.evidence_status, "VALID")
        self.assertEqual(report.approval_status, "APPROVED_FOR_EXACT_SCOPE")
        self.assertEqual(report.file_status, "METADATA_MATCH")
        self.assertFalse(report.content_verified_now or report.execution_authorized
                         or report.generation_authorized)
        with ExitStack() as stack:
            fds = {item.artifact.id: stack.enter_context(open(item.path, "rb")).fileno()
                   for item in manifest.files}
            self.assertEqual(h6.verify_content(plan, graph, manifest, fds), report.binding)
        self.assertFalse(report.execution_authorized or report.generation_authorized)

    def test_request_cannot_supply_or_replace_inventory(self):
        plan, graph = self.host.plan, self.host.graph
        missing = self.provision(manifests=())
        report = missing.check(plan, graph, **self.receipts)
        self.assertEqual((report.status, report.file_status), ("BLOCKED", "UNKNOWN"))
        registered = self.provision()
        substitute = replace(self.host.manifest, id="request-supplied")
        for host in (missing, registered):
            with self.assertRaises(TypeError):
                host.check(plan, graph, manifest=substitute, **self.receipts)
        self.assertEqual(registered.check(plan, graph, **self.receipts).file_manifest_id,
                         self.host.manifest.id)

    def test_separation_and_empty_authenticated_bundle_cannot_approve(self):
        provisioned = self.provision()
        report = self.check(self.receipts)
        self.assertEqual(report.evidence_status, "INCOMPLETE")
        self.assertEqual(report.approval_status, "BLOCKED_BY_S06")
        self.assertFalse(report.execution_authorized or report.generation_authorized)
        public = json.dumps(self.doc) + repr(provisioned) + repr(report)
        for key in self.keys:
            self.assertNotIn(key.hex(), public)
            self.assertNotIn(repr(key), public)
        self.doc["keys"][0]["key"] = "forbidden-inline-field"
        with self.assertRaisesRegex(ValueError, "invalid fields"):
            self.provision()

    def test_unpinned_snapshot_unknown_issuer_and_key_lifecycle(self):
        with self.assertRaisesRegex(ValueError, "untrusted"):
            self.provision("0" * 64)
        receipts = self.host.receipts(issuer="unknown")
        self.enroll(receipts)
        self.assertEqual(self.check(receipts).evidence_status, "INVALID")
        row = self.doc["keys"][0]
        for change in (dict(state="REVOKED"), dict(valid_until=100), dict(valid_from=101),
                       dict(branches=["SDI"]), dict(purpose="APPROVAL")):
            self.doc["keys"][0] = row | change
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.provision()

    def test_absent_invalid_exposed_or_linked_keys(self):
        path = self.root / (digest(self.keys[0]) + ".key")
        path.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.provision()
        path.chmod(0o600)
        path.write_bytes(self.keys[1])
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            self.provision()
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            self.provision()
        path.symlink_to(self.root / (digest(self.keys[1]) + ".key"))
        with self.assertRaises(OSError):
            self.provision()

    def test_bad_signature_altered_body_synthetic_and_foreign_scope(self):
        ev = self.receipts["evidence"]
        for bad in (replace(ev, mac=bytes(32)), replace(ev, body=ev.body + b" ")):
            receipts = self.receipts | {"evidence": bad}
            self.enroll(receipts)
            self.assertEqual(self.check(receipts).evidence_status, "INVALID")
        for change in (dict(domain="synthetic"), dict(domain="historical"),
                       dict(graph_sha256="0" * 64), dict(plan_sha256="1" * 64)):
            receipts = self.host.receipts(**change)
            self.enroll(receipts)
            self.assertEqual(self.check(receipts).evidence_status, "INVALID")
        with self.assertRaises(PermissionError):
            self.check(self.host.receipts(id="not-enrolled"))
        self.doc["revoked_receipts"] = ["fixture-envelope"]
        self.enroll(self.receipts)
        self.assertEqual(self.check(self.receipts).evidence_status, "INVALID")

    def test_test_or_historical_domain_cannot_be_elevated_by_enrollment_or_relabeling(self):
        for domain in ("synthetic", "historical"):
            with self.subTest(domain=domain):
                receipts = self.complete_receipts(self.host.graph, self.host.plan, domain=domain)
                self.enroll(receipts)
                report = self.check(receipts)
                self.assertEqual(report.evidence_status, "INVALID")
                self.assertIn("evidence is not operational", " ".join(report.reasons))
                original = receipts["evidence"]
                altered = replace(original, body=original.body.replace(
                    json.dumps(domain).encode(), b'"operational"', 1))
                receipts = dict(evidence=altered, approval=self.ctl.approval(altered))
                self.enroll(receipts)
                report = self.check(receipts)
                self.assertEqual(report.evidence_status, "INVALID")
                self.assertIn("authentication failed", " ".join(report.reasons))

    def test_approval_expiry_revocation_and_reuse(self):
        ev = self.receipts["evidence"]
        for change in (dict(expires_at=100), dict(actor="other"), dict(graph_sha256="1" * 64),
                       dict(evidence_sha256="0" * 64), dict(plan_sha256="2" * 64)):
            approval = self.ctl.approval(ev, **change)
            self.assertEqual(self.check(dict(evidence=ev, approval=approval)).approval_status, "REJECTED")
        self.doc["revoked_receipts"] = ["fixture-approval"]
        self.assertEqual(self.check(self.receipts).approval_status, "REJECTED")

    def test_same_branch_new_operation_rejects_first_approval(self):
        graph, plan = self.ctl.operation("SDV", base_numerator=2)
        old_approval = self.complete_receipts(self.host.graph, self.host.plan)["approval"]
        receipts = self.complete_receipts(graph, plan)
        self.enroll(receipts)
        report = self.provision(manifests=(self.host.manifest_for(graph),)).check(plan, graph,
                                        evidence=receipts["evidence"], approval=old_approval)
        self.assertEqual(report.evidence_status, "VALID")
        self.assertEqual(report.approval_status, "REJECTED")
        self.assertIn("different plan or graph", " ".join(report.reasons))

    def test_sdv_profile_does_not_grant_sdi(self):
        graph, plan = self.ctl.operation("SDI")
        report = self.provision(manifests=(self.host.manifest_for(graph),)).check(plan, graph, **self.receipts)
        self.assertEqual(report.status, "BLOCKED")
        self.assertIn("no explicit trust profile", " ".join(report.reasons))

    def test_content_matches_exact_graph_without_changing_offsets(self):
        for item in self.host.manifest.files:
            Path(item.path).write_bytes(item.artifact.id.encode())
        manifest = self.host.manifest_for(self.host.graph)
        with ExitStack() as stack:
            fds = {item.artifact.id: stack.enter_context(open(item.path, "rb")).fileno()
                   for item in manifest.files}
            os.lseek(fds["mix"], 1, os.SEEK_SET)
            args = self.host.plan, self.host.graph, manifest
            self.assertEqual(h6.verify_content(*args, fds), self.ctl.binding)
            self.assertEqual(os.lseek(fds["mix"], 0, os.SEEK_CUR), 1)
            with self.assertRaisesRegex(ValueError, "descriptor"):
                h6.verify_content(*args, fds | {"mix": fds["base-SDV"]})
            with self.assertRaisesRegex(ValueError, "cover"):
                h6.verify_content(*args, {})

    def test_wrong_bytes_even_when_all_metadata_matches(self):
        # Model a substitution invisible to H5: even the inventory's ctime matches.
        for item in self.host.manifest.files:
            Path(item.path).write_bytes(item.artifact.id.encode())
        path = Path(self.host.manifest.files[0].path)
        original = path.stat()
        path.write_bytes(b"MIX")
        os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
        manifest = self.host.manifest_for(self.host.graph)
        report = self.provision(manifests=(manifest,)).check(self.host.plan, self.host.graph, **self.receipts)
        self.assertEqual(report.file_status, "METADATA_MATCH")
        with ExitStack() as stack:
            fds = {item.artifact.id: stack.enter_context(open(item.path, "rb")).fileno()
                   for item in manifest.files}
            with self.assertRaisesRegex(ValueError, "content digest mismatch"):
                h6.verify_content(self.host.plan, self.host.graph, manifest, fds)
