from dataclasses import replace
import unittest
from unittest.mock import patch

from alice_sdv_sdi.synthetic_dual_host import TrustedBranchInput, start_dual_synthetic_host
import test_synthetic_host as startup


def operation(original, branch):
    graph, (report, plan, _, mix, stems, fixture_evidence) = original.operation(branch)
    return TrustedBranchInput(report, plan["sha256"], graph, mix, stems, fixture_evidence)


class MissingContractsTest(unittest.TestCase):
    def test_selected_trial_blocks_when_h6_is_unavailable(self):
        with startup.TemporaryDirectory() as temp:
            root = startup.Path(temp)
            snapshot = root / "snapshot.json"
            snapshot.write_bytes(b"{}")
            with patch.dict("sys.modules", {"alice_sdv_sdi.operational_provisioning": None}):
                handle = start_dual_synthetic_host(startup.HostSettings(snapshot, "0" * 64, root))
            result = handle(sdi=TrustedBranchInput({}, "selected"))
        self.assertIsNone(result.sdv)
        self.assertEqual(result.sdi.reason, "ORIGINAL_CONTRACTS_UNAVAILABLE")
        self.assertEqual(result.sdi.status, "BLOCKED")
        self.assertFalse(result.execution_authorized or result.generation_authorized)


@unittest.skipIf(startup.original.h6 is None, "original H5/H6 checkout not loaded")
class DualHostTest(unittest.TestCase):
    def setUp(self):
        # Use the existing fixture and its guards against S06 and inventory access.
        host = startup.HostStartupTest()
        self.addCleanup(host.doCleanups)
        host.setUp()
        self.original = host.fixture
        self.settings = host.settings
        self.sdv = operation(self.original, "SDV")
        self.sdi = operation(self.original, "SDI")
        self.handle = start_dual_synthetic_host(host.settings)

    def check_disabled(self, result):
        for item in (result, result.sdv, result.sdi):
            if item is not None:
                self.assertIs(item.execution_authorized, False)
                self.assertIs(item.generation_authorized, False)
                if item is not result:
                    self.assertEqual(item.status, "BLOCKED")

    def test_dual_and_each_single_branch(self):
        # SDV early denial and SDI native H6/H5 profile denial both avoid S06.
        sdv = replace(self.sdv, evidence=self.original.host_fixture.host.receipts(id="foreign")["evidence"])
        for left, right in ((sdv, self.sdi), (sdv, None), (None, self.sdi)):
            with self.subTest(sdv=left is not None, sdi=right is not None):
                result = self.handle(sdv=left, sdi=right)
                self.check_disabled(result)
                if left is None:
                    self.assertIsNone(result.sdv)
                else:
                    self.assertEqual(result.sdv.reason, "HOST_REJECTED_RECEIPTS")
                    self.assertEqual(result.sdv.trial.branch, "SDV")
                if right is None:
                    self.assertIsNone(result.sdi)
                else:
                    self.assertEqual(result.sdi.trial.branch, "SDI")
                    self.assertEqual(result.sdi.preflight.file_status, "UNKNOWN")
                    self.assertIsNone(result.sdi.preflight.file_manifest_id)
                    self.assertIn("no explicit trust profile", " ".join(result.sdi.preflight.reasons))

    def test_crossed_plans_and_graphs_rejected_independently(self):
        for bad in ("plan_sha256", "graph"):
            for slot, own, foreign in (("sdv", self.sdv, self.sdi), ("sdi", self.sdi, self.sdv)):
                with self.subTest(field=bad, slot=slot):
                    other = "sdi" if slot == "sdv" else "sdv"
                    result = self.handle(**{
                        slot: replace(own, **{bad: getattr(foreign, bad)}),
                        other: replace(foreign, plan_sha256=None),
                    })
                    self.check_disabled(result)
                    rejected = getattr(result, slot)
                    self.assertEqual(rejected.trial.status, "BLOCKED")
                    self.assertIsNone(rejected.preflight)
                    self.assertEqual(getattr(result, other).trial.status, "PRESENT_ALTERNATIVES")

    def test_foreign_receipts_and_fixture_masquerading_as_receipt(self):
        fixture = self.original.host_fixture
        scope = dict(plan_sha256=self.sdv.plan_sha256, graph_sha256=self.sdv.graph.sha256)
        receipt = fixture.ctl.sign(fixture.ctl.evidence_body(**scope), fixture.keys[0])
        foreign = dict(evidence=receipt, approval=fixture.ctl.approval(receipt, **scope))
        result = self.handle(sdv=replace(self.sdv, evidence=self.sdv.fixture_evidence),
                             sdi=replace(self.sdi, **foreign))
        self.check_disabled(result)
        self.assertEqual(result.sdv.reason, "ORIGINAL_RECEIPTS_REQUIRED")
        self.assertEqual(result.sdi.reason, "HOST_REJECTED_RECEIPTS")
        self.assertIsNone(result.sdv.preflight)
        self.assertIsNone(result.sdi.preflight)

    def test_request_cannot_override_trust_or_inventory(self):
        for key in ("settings", "snapshot", "pinned_sha256", "secret_dir", "manifests"):
            with self.subTest(key=key), self.assertRaises(TypeError):
                self.handle(sdv=self.sdv, **{key: self.settings})
