"""Hito 8.4: original H6 provisioning, without calling S06 or opening audio."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi.synthetic_host import HostSettings, start_synthetic_host
import test_synthetic_trust_boundary as original


def request():
    return dict(report=None, branch="SDV", plan_sha256=None, graph=None, mix=None,
                stems=None, fixture_evidence=None)


class OperationBoundaryTest(unittest.TestCase):
    def test_request_cannot_override_startup(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, "snapshot.json")
            path.write_bytes(b"{}")
            handle = start_synthetic_host(HostSettings(path, "0" * 64, path.parent))
            for field in ("settings", "snapshot", "snapshot_path", "pinned_sha256", "secret_dir", "manifests"):
                with self.subTest(field=field), self.assertRaises(TypeError):
                    handle(**request(), **{field: "request-provided"})
            result = handle(**request())
            self.assertEqual(result.status, "BLOCKED")
            self.assertFalse(result.execution_authorized or result.generation_authorized)


@unittest.skipIf(original.h6 is None, "original H5/H6 checkout not loaded")
class HostStartupTest(unittest.TestCase):
    def setUp(self):
        self.fixture = original.OriginalTrustTest()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        for name in ("evaluate", "_evaluate_with_verifier"):
            guard = patch.object(original.h3, name, side_effect=AssertionError("S06 must not run"))
            guard.start()
            self.addCleanup(guard.stop)
        provision = self.fixture.host_fixture
        snapshot = json.dumps(provision.doc).encode()
        path = provision.root.parent / "snapshot.json"
        path.write_bytes(snapshot)
        self.settings = HostSettings(path, self.fixture.digest(snapshot), provision.root)

    def assert_blocked(self, result, reason):
        self.assertEqual((result.status, result.reason), ("BLOCKED", reason))
        self.assertFalse(result.execution_authorized or result.generation_authorized)

    def test_valid_settings_load_once_per_host(self):
        handle = start_synthetic_host(self.settings)
        self.assert_blocked(handle(**request()), "ORIGINAL_GRAPH_REQUIRED")
        self.settings.snapshot_path.write_bytes(b"{}")
        self.assert_blocked(handle(**request()), "ORIGINAL_GRAPH_REQUIRED")
        self.assert_blocked(start_synthetic_host(self.settings)(**request()), "TRUST_PROVISIONING_REJECTED")

    def test_invalid_snapshot_or_pin(self):
        handle = start_synthetic_host(replace(self.settings, pinned_sha256="0" * 64))
        self.assert_blocked(handle(**request()), "TRUST_PROVISIONING_REJECTED")
        raw = b"not-json"
        self.settings.snapshot_path.write_bytes(raw)
        handle = start_synthetic_host(replace(self.settings, pinned_sha256=self.fixture.digest(raw)))
        self.assert_blocked(handle(**request()), "TRUST_PROVISIONING_REJECTED")

    def test_missing_and_invalid_secret(self):
        key = next(self.settings.secret_dir.glob("*.key"))
        key.unlink()
        self.assert_blocked(start_synthetic_host(self.settings)(**request()), "TRUST_PROVISIONING_REJECTED")
        key.write_bytes(b"!" * 32)
        key.chmod(0o600)
        self.assert_blocked(start_synthetic_host(self.settings)(**request()), "TRUST_PROVISIONING_REJECTED")

    def test_native_profiles_stay_separate_and_no_inventory_is_installed(self):
        handle = start_synthetic_host(self.settings)
        graph, (report, plan, _, mix, stems, evidence) = self.fixture.operation("SDI")
        result = handle(report, branch="SDI", plan_sha256=plan["sha256"], graph=graph,
                        mix=mix, stems=stems, fixture_evidence=evidence)
        self.assert_blocked(result, "SYNTHETIC_ONLY_NO_FILE_INVENTORY")
        self.assertEqual(result.preflight.branch, "SDI")
        self.assertEqual(result.preflight.file_status, "UNKNOWN")
        self.assertIsNone(result.preflight.file_manifest_id)
        reasons = " ".join(result.preflight.reasons)
        self.assertIn("no explicit trust profile", reasons)
        self.assertIn("no trusted file inventory", reasons)

        graph, (report, plan, _, mix, stems, evidence) = self.fixture.operation("SDV")
        # SDV still checks receipt admission with the original H6 host. The
        # non-admitted receipt stops before S06, which this milestone must not run.
        receipt = self.fixture.host_fixture.host.receipts(id="not-admitted")["evidence"]
        result = handle(report, branch="SDV", plan_sha256=plan["sha256"], graph=graph,
                        mix=mix, stems=stems, fixture_evidence=evidence, evidence=receipt)
        self.assert_blocked(result, "HOST_REJECTED_RECEIPTS")
        self.assertEqual(result.trial.branch, "SDV")
