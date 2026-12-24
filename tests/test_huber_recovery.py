"""Exercise the production recovery through the local block estimator."""
import unittest
from unittest.mock import patch

import numpy as np

from alice_sdv_sdi import _huber_recovery as recovery
from alice_sdv_sdi.local_consensus import block_estimator

FRAME = np.array([(0.5, 2.375), (0.25, -2.875), (-0.25, 2.5),
                  (0.25, -2.875), (-128, -0.3125)])[:, None, :] / 128
TAU = 64 * np.finfo(np.float64).eps


class HuberRecoveryTests(unittest.TestCase):
    def test_published_frame_and_neighbors_certify_via_newton(self):
        frames = [FRAME]
        for i, j in np.ndindex(5, 2):
            for direction in (-np.inf, np.inf):
                neighbor = FRAME.copy()
                neighbor[i, 0, j] = np.nextafter(neighbor[i, 0, j], direction)
                frames.append(neighbor)
        with patch.object(recovery, "_attempt", wraps=recovery._attempt) as solve:
            result = block_estimator("huber")(np.concatenate(frames, axis=1))
        self.assertEqual(len(solve.call_args_list), 21)
        self.assertTrue(all(call.kwargs["newton"] for call in solve.call_args_list))
        self.assertTrue(np.isfinite(result).all())
        np.testing.assert_allclose(result[0], [-.00394247, -.00146227], atol=5e-9, rtol=0)

    def test_continue_recovers_when_newton_cannot_certify(self):
        attempt = recovery._attempt

        def no_newton(*args, **kwargs):
            if kwargs["newton"]:
                raise ArithmeticError("no verifiable descent")
            return attempt(*args, **kwargs)

        expected = block_estimator("huber")(FRAME)
        with patch.object(recovery, "_attempt", side_effect=no_newton) as solve:
            actual = block_estimator("huber")(FRAME)
        self.assertEqual([call.kwargs["newton"] for call in solve.call_args_list], [True, False])
        np.testing.assert_allclose(actual, expected, atol=2e-14, rtol=0)

    def test_budget_or_missing_certificate_refuses_the_block(self):
        data = np.concatenate((np.zeros_like(FRAME), FRAME), axis=1)
        for limit in ("_MAX_STEPS", "_MAX_EVALUATIONS"):
            with self.subTest(limit=limit), patch.object(recovery, limit, 0):
                with self.assertRaisesRegex(ValueError, r"frame 1.*Newton: .*budget; Continue: .*budget"):
                    block_estimator("huber")(data)
        with patch.object(recovery, "certify", return_value=None):
            with self.assertRaisesRegex(ValueError, "Newton: .*; Continue:"):
                block_estimator("huber")(data)

    def test_nonstationary_candidate_with_unchanged_objective_is_rejected(self):
        points = np.array([[0., 0.]] * 4 + [[1., 0.]])
        center = np.zeros(2)
        self.assertIsNone(recovery.certify(points, 0.5, center, center, TAU))

    def test_invalid_inputs_never_enter_recovery(self):
        with patch.object(recovery, "recover") as attempt:
            for value in (np.nan, np.inf, -np.inf):
                data = FRAME.copy()
                data[0, 0, 0] = value
                with self.assertRaisesRegex(ValueError, "non-finite consensus input"):
                    block_estimator("huber")(data)
            attempt.assert_not_called()

    def test_rescued_frames_preserve_partitions_and_stereo(self):
        estimate = block_estimator("huber")
        data = np.concatenate((FRAME, np.zeros_like(FRAME), FRAME[:, :, ::-1]), axis=1)
        result = estimate(data)
        self.assertEqual(result.tobytes(),
                         np.concatenate([estimate(part) for part in np.split(data, 3, axis=1)]).tobytes())
        np.testing.assert_array_equal(result[0, ::-1], result[-1])
