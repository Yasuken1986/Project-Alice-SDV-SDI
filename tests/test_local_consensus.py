"""In-memory checks for the two local nonlinear estimators."""

import unittest

import numpy as np

from alice_sdv_sdi.local_consensus import block_estimator
from alice_sdv_sdi.numeric_executor import _calculate_blocks


class LocalConsensusTests(unittest.TestCase):
    def test_median_is_third_signed_sample_per_channel(self):
        samples = np.array([
            [(10, -9), (2, -2)], [(5, 0), (3, -3)], [(1, 30), (4, -4)],
            [(3, -4), (1, -1)], [(8, 7), (100, -100)],
        ], dtype=np.float64)
        self.assertEqual(block_estimator("median")(samples).tolist(), [[5, 0], [3, -3]])

    def test_huber_satisfies_stereo_objective_and_is_independent_of_partitions(self):
        rng = np.random.default_rng(31)
        x = rng.standard_t(2, size=(5, 4099, 2))
        x[:, 0] = 0
        x[:, 1] = [(2, -3)] * 3 + [(10, 12), (-7, 0)]
        estimate = block_estimator("huber")
        result = estimate(x)
        self.assertEqual((result.dtype, result.shape), (np.float64, (4099, 2)))
        self.assertTrue(np.isfinite(result).all())
        np.testing.assert_array_equal(result, np.concatenate(
            (estimate(x[:, :13]), estimate(x[:, 13:4096]), estimate(x[:, 4096:]))))
        np.testing.assert_allclose(result[:2], [[0, 0], [2, -3]], rtol=0, atol=1e-12)
        # The independent first-order condition sums clipped vector residuals.
        observations = x[:, 2:]
        initial = np.median(observations, axis=0)
        delta = np.median(np.linalg.norm(observations - initial, axis=2), axis=0)
        residuals = (result[None, 2:] - observations) / delta[None, :, None]
        gradient = np.sum(residuals / np.maximum(1, np.linalg.norm(residuals, axis=2))[..., None], axis=0)
        self.assertLess(np.max(np.abs(gradient)), 1e-10)

    def test_both_estimators_reject_bad_geometry_or_nonfinite_samples(self):
        data = np.zeros((5, 2, 2))
        for method in ("median", "huber"):
            estimate = block_estimator(method)
            for bad in (data[:4], data[:, :, :1], data[:, :0]):
                with self.subTest(method=method, shape=bad.shape), self.assertRaisesRegex(ValueError, "stereo"):
                    estimate(bad)
            for invalid in (np.nan, np.inf, -np.inf):
                bad = data.copy()
                bad[4, 1, 0] = invalid
                with self.subTest(method=method, invalid=invalid), self.assertRaisesRegex(ValueError, "non-finite"):
                    estimate(bad)

    def test_estimator_is_not_available_to_the_accredited_executor(self):
        for domain in ("OPERATIONAL", "SYNTHETIC"):
            result = _calculate_blocks(None, None, None, None, domain=domain,
                                       local_estimator=("median", block_estimator("median")))
            self.assertEqual(result.status, "ABSTENTION")
            self.assertIn("exclusive to unweighted local steps", result.reason)
