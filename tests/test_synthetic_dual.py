from dataclasses import replace
import unittest

import numpy as np

from alice_sdv_sdi.synthetic_dual import BranchInput, evaluate_dual
from test_synthetic_contract_adapter import fixture


def inputs(branch, *, weighted=True):
    report, plan, graph, mix, stems, evidence = fixture(branch, weighted=weighted)
    return BranchInput(report, plan["sha256"], graph, mix, stems, evidence)


class SyntheticDualTest(unittest.TestCase):
    def assert_disabled(self, evaluation):
        for item in (evaluation, evaluation.sdv, evaluation.sdi):
            if item is not None:
                self.assertIs(item.execution_authorized, False)
                self.assertIs(item.generation_authorized, False)

    def test_two_weighted_trials_with_independent_fixtures(self):
        sdv, sdi = inputs("SDV"), inputs("SDI")
        result = evaluate_dual(sdv=sdv, sdi=sdi)
        for branch, trial, own in (("SDV", result.sdv, sdv), ("SDI", result.sdi, sdi)):
            self.assertEqual((trial.branch, trial.status), (branch, "CALCULABLE"), trial.reason)
            self.assertEqual(trial.plan_sha256, own.plan_sha256)
            self.assertEqual(trial.graph_sha256, own.evidence["graph_sha256"])
            self.assertEqual([op["artifact"]["id"] for op in trial.operands],
                             [f"base-{branch}", f"aux-{branch}"])
            np.testing.assert_array_equal(trial.result.output, [[5., -3.], [13., 11.]])
        self.assertIsNot(result.sdv.result.output, result.sdi.result.output)
        self.assert_disabled(result)

    def test_each_branch_can_run_alone(self):
        for branch in ("SDV", "SDI"):
            with self.subTest(branch=branch):
                result = evaluate_dual(**{branch.lower(): inputs(branch)})
                self.assertEqual(getattr(result, branch.lower()).status, "CALCULABLE")
                self.assertIsNone(result.sdi if branch == "SDV" else result.sdv)
                self.assert_disabled(result)

    def test_explicit_selections_keep_different_coefficients_and_outputs(self):
        result = evaluate_dual(sdv=inputs("SDV"), sdi=inputs("SDI", weighted=False))
        self.assertEqual((result.sdv.status, result.sdi.status), ("CALCULABLE", "CALCULABLE"))
        self.assertNotEqual(result.sdv.plan_sha256, result.sdi.plan_sha256)
        self.assertEqual(result.sdv.result.numerators, (3, 1))
        self.assertEqual(result.sdi.result.numerators, (1,))
        np.testing.assert_array_equal(result.sdv.result.output, [[5., -3.], [13., 11.]])
        np.testing.assert_array_equal(result.sdi.result.output, [[6., -4.], [12., 12.]])
        self.assert_disabled(result)

    def test_crossed_plan_blocks_only_its_destination(self):
        sdv, sdi = inputs("SDV"), inputs("SDI")
        for left, right, expected in (
            (replace(sdv, plan_sha256=sdi.plan_sha256), sdi, ("BLOCKED", "CALCULABLE")),
            (sdv, replace(sdi, plan_sha256=sdv.plan_sha256), ("CALCULABLE", "BLOCKED")),
            (sdi, sdv, ("BLOCKED", "BLOCKED")),
        ):
            with self.subTest(expected=expected):
                result = evaluate_dual(sdv=left, sdi=right)
                self.assertEqual((result.sdv.status, result.sdi.status), expected)
                self.assert_disabled(result)

    def test_fixture_evidence_cannot_cross_branches(self):
        sdv, sdi = inputs("SDV"), inputs("SDI")
        result = evaluate_dual(sdv=sdv, sdi=replace(sdi, evidence=sdv.evidence))
        self.assertEqual((result.sdv.status, result.sdi.status), ("CALCULABLE", "ABSTAIN"))
        self.assertIsNone(result.sdi.result)
        self.assert_disabled(result)

    def test_review_suggestion_never_selects_a_plan(self):
        sdv, sdi = inputs("SDV"), inputs("SDI", weighted=False)
        result = evaluate_dual(sdv=BranchInput(sdv.report), sdi=BranchInput(sdi.report))
        self.assertEqual((result.sdv.status, result.sdi.status), ("PRESENT_ALTERNATIVES", "ABSTAIN"))
        self.assertEqual(result.sdv.alternatives, (sdv.plan_sha256,))
        for trial in (result.sdv, result.sdi):
            self.assertIsNone(trial.plan_sha256)
            self.assertIsNone(trial.result)
        self.assert_disabled(result)
