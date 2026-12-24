"""Arithmetic with invented stereo arrays only."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from alice_sdv_sdi.synthetic_consensus_dsp import SyntheticStem, Weights, evaluate_synthetic


def samples(a, b, c, d):
    return np.array([[a, b], [c, d]], dtype=np.float64)


def stem(sid, branch, model, role, data):
    return SyntheticStem(sid, "synthetic-mix", branch, model, role, data)


class SyntheticConsensusTest(TestCase):
    def setUp(self):
        self.mix = samples(12.0, -20.0, 4.0, 8.0)
        self.rr = stem("rr_b", "SDV", "mt_9", "instrumental", samples(2, 4, 1, 3))
        self.k = stem("k_e", "SDI", "mt_8", "vocals-full", samples(3, -2, 2, -5))
        self.i = stem("i-171", "SDV", "mt_171", "instrumental-full", samples(6, 0, 5, -1))
        self.v = stem("v-171", "SDI", "mt_171", "vocals-full", samples(7, 2, -2, -1))
        self.weights = Weights(3, 4, (("mt_171", 1),))

    def run_trial(self, base, config=None, aux=()):
        return evaluate_synthetic(self.mix, mix_fixture_id="synthetic-mix", branch=base.branch,
                                  base=base, auxiliaries=aux, configuration=config)

    def test_base_subtracts_exactly_without_postprocessing_or_downmix(self):
        with patch("builtins.open", side_effect=AssertionError("unexpected I/O")):
            vocal = self.run_trial(self.rr, "BASE_ONLY")
            instr = self.run_trial(self.k, "BASE_ONLY")
        np.testing.assert_array_equal(vocal.output, samples(10, -24, 3, 5))
        np.testing.assert_array_equal(instr.output, samples(9, -18, 2, 13))
        self.assertFalse(np.array_equal(vocal.output + instr.output, self.mix))
        np.testing.assert_array_equal(self.mix, samples(12, -20, 4, 8))
        np.testing.assert_array_equal(self.rr.samples, samples(2, 4, 1, 3))

    def test_auxiliary_is_paired_with_own_base_and_branch_is_independent(self):
        vocal = self.run_trial(self.rr, self.weights, (self.i,))
        instr = self.run_trial(self.k, self.weights, (self.v,))
        np.testing.assert_array_equal(vocal.estimate, samples(3, 3, 2, 2))
        np.testing.assert_array_equal(vocal.output, samples(9, -23, 2, 6))
        np.testing.assert_array_equal(instr.estimate, samples(4, -1, 1, -4))
        np.testing.assert_array_equal(instr.output, samples(8, -19, 3, 12))
        np.testing.assert_array_equal(vocal.base_only_output, samples(10, -24, 3, 5))
        np.testing.assert_array_equal(instr.base_only_output, samples(9, -18, 2, 13))
        changed = replace(self.i, samples=self.i.samples + np.array([4, 0]))
        altered = self.run_trial(self.rr, self.weights, (changed,))
        np.testing.assert_array_equal(altered.output[:, 1], vocal.output[:, 1])
        self.assertFalse(np.array_equal(altered.output[:, 0], vocal.output[:, 0]))
        np.testing.assert_array_equal(self.run_trial(self.k, self.weights, (self.v,)).output, instr.output)

    def test_crossed_roles_branches_or_mix_are_rejected(self):
        for invalid in (self.v, replace(self.i, role="vocals"), replace(self.i, mix_fixture_id="other"),
                        replace(self.i, model_id="mt_81")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.run_trial(self.rr, self.weights, (invalid,))
        with self.assertRaisesRegex(ValueError, "wrong reference"):
            self.run_trial(replace(self.k, branch="SDV"), "BASE_ONLY")

    def test_missing_auxiliary_or_configuration_does_not_choose(self):
        for result in (self.run_trial(self.rr, self.weights), self.run_trial(self.rr, aux=(self.i,)),
                       self.run_trial(self.rr, Weights(3, 4, (("mt_81", 1),)), (self.i,))):
            self.assertEqual(result.status, "ABSTAIN")
            self.assertIsNone(result.output)
            alternatives = dict(result.alternatives)
            self.assertEqual(alternatives["BASE_ONLY"], "AVAILABLE")
            self.assertEqual(alternatives["mt_81"], "NOT_AVAILABLE")
        base = self.run_trial(self.rr, "BASE_ONLY")
        self.assertEqual(base.status, "SYNTHETIC_CALCULATED")
        for result in (base, self.run_trial(self.rr, self.weights, (self.i,)), self.run_trial(self.rr)):
            self.assertEqual(result.domain, "SYNTHETIC")
            self.assertFalse(result.execution_authorized or result.generation_authorized)

    def test_sdi_rejects_partial_or_undeclared_vocal_scope(self):
        for role in ("vocals-lead", "vocals-back", "vocals-dry", "vocals", "", None):
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, "declare role vocals-full"):
                self.run_trial(self.k, self.weights, (replace(self.v, role=role),))

    def test_sdv_rejects_partial_or_undeclared_instrumental_scope(self):
        for role in ("instrumental-partial", "drums", "instrumental", "vocals-full", "", None):
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, "declare role instrumental-full"):
                self.run_trial(self.rr, self.weights, (replace(self.i, role=role),))

    def test_exact_weights_canonical_order_and_zero_terms(self):
        second = stem("a-163", "SDV", "mt_163", "instrumental-full", samples(4, 2, 1, 7))
        a = self.run_trial(self.rr, Weights(2, 4, (("mt_171", 1), ("mt_163", 1), ("mt_81", 0))),
                           (self.i, second))
        b = self.run_trial(self.rr, Weights(2, 4, (("mt_163", 1), ("mt_171", 1))), (second, self.i))
        self.assertEqual(a.operand_ids, ("rr_b", "a-163", "i-171"))
        np.testing.assert_array_equal(a.estimate, samples(3.5, 2.5, 2, 3))
        np.testing.assert_array_equal(a.output, b.output)
        for weights in (Weights(0, 4, (("mt_171", 4),)), Weights(1, 4, (("mt_171", 1),)),
                        Weights(2, 1, (("mt_171", -1),)), Weights(1, True, ()),
                        Weights(10**400 - 1, 10**400, (("mt_171", 1),))):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                self.run_trial(self.rr, weights, (self.i,))

    def test_float64_precision_and_nonfinite_rejection(self):
        self.mix = samples(1 + 2**-40, 1, 1, 1)
        base = replace(self.rr, samples=np.ones((2, 2), dtype=np.float32))
        out = self.run_trial(base, "BASE_ONLY").output
        self.assertEqual(out.dtype, np.float64)
        self.assertEqual(out[0, 0], 2**-40)
        for invalid in (np.zeros((2, 1)), np.zeros((3, 2)), np.full((2, 2), np.nan),
                        np.zeros((2, 2), dtype=np.int32)):
            with self.subTest(shape=invalid.shape), self.assertRaises(ValueError):
                self.run_trial(replace(base, samples=invalid), "BASE_ONLY")
        self.mix = np.full((2, 2), np.finfo(np.float64).max)
        with self.assertRaises(FloatingPointError):
            self.run_trial(replace(base, samples=-self.mix), "BASE_ONLY")
