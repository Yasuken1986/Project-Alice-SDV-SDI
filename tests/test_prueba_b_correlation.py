"""Compare every lag with the original streaming accumulator, without audio files."""
import argparse
import resource
import time
import unittest
from unittest.mock import patch

import numpy as np

from alice_sdv_sdi import prueba_b_compatibility as compat


def accumulate(frames, candidates, lag, *, direct):
    rng = np.random.default_rng(821)
    results = []
    for _ in range(candidates):
        channels = [compat._Channel(lag), compat._Channel(lag)]
        for start in range(0, frames, compat.WINDOW):
            count = min(frames - start, compat.WINDOW)
            mix = rng.standard_normal((2, count))
            stem = mix * [[0.25], [-0.125]] + rng.standard_normal((2, count)) * 0.125
            for channel, x, y in zip(channels, mix, stem, strict=True):
                channel.add(x, y, direct=direct)
        results.extend(channels)
    return results


def compare(actual, reference):
    maximum = 0.0
    for a, b in zip(actual, reference, strict=True):
        norm = np.sqrt(b.energy).prod()
        np.testing.assert_array_equal(a.energy, b.energy)
        maximum = max(maximum, np.max(abs(a.products - b.products) / norm))
        np.testing.assert_allclose(a.products / norm, b.products / norm, rtol=0,
                                   atol=compat.CORRELATION_ATOL)
        x, y = a.result(1), b.result(1)
        for key in ("status", "peak_lag_frames", "peak_at_limit", "zero_lag_sign", "phase_bin"):
            if x[key] != y[key]:
                raise AssertionError(f"{key}: {x[key]} != {y[key]}")
    return maximum


class CorrelationTests(unittest.TestCase):
    def test_every_lag_with_asymmetric_channels_and_odd_tail(self):
        for lag in (1, 16, 17, 64, 128, 129, 512, 4096):
            with self.subTest(lag=lag):
                args = (2 * compat.WINDOW + 19, 1, lag)
                compare(accumulate(*args, direct=False), accumulate(*args, direct=True))

    def test_signed_impulses_cross_block_boundaries_and_tail(self):
        w = compat.WINDOW
        mix = np.zeros((2, 2 * w + 9))
        mix[0, [w - 1, 2 * w - 1]] = [0.5, 1]
        mix[1, [w + 1, 2 * w + 1]] = [0.25, 1]
        stem = np.zeros_like(mix)
        stem[0, 7:] = mix[0, :-7]
        stem[1, :-4] = -mix[1, 4:]
        actual, direct = [], []
        for i in range(2):
            actual.append(compat._Channel(128))
            direct.append(compat._Channel(128))
            for start in range(0, mix.shape[1], w):
                pair = mix[i, start:start+w], stem[i, start:start+w]
                actual[i].add(*pair)
                direct[i].add(*pair, direct=True)
        compare(actual, direct)
        self.assertEqual([c.result(mix.shape[1])["peak_lag_frames"] for c in actual], [7, -4])

    def test_ambiguous_peak_replays_legacy_with_no_status_change(self):
        w = compat.WINDOW
        mix, stem = np.zeros(w), np.zeros(w)
        mix[514], stem[500], stem[530] = 1, 1, 1
        actual, direct = compat._Channel(128), compat._Channel(128)
        actual.add(mix, stem)
        direct.add(mix, stem, direct=True)
        self.assertTrue(actual.needs_direct_peak())
        with (patch.object(compat.os.path, "samefile", return_value=False),
              patch.object(compat, "_measure_pair", side_effect=[{"L": actual, "R": actual},
                                                                 {"L": direct, "R": direct}]) as measure):
            result = compat._pair({"mix": {"path": "x"}, "stem": {"path": "y"}},
                                  {"frames": w}, {"frames": w, "source": "stem"}, 128)
        self.assertEqual([call.kwargs["direct"] for call in measure.call_args_list], [False, True])
        self.assertEqual(result["L"]["status"], "NOT_VERIFIED")
        self.assertIsNone(result["L"]["peak_lag_frames"])


def benchmark(frames, candidates, lag):
    args = frames, candidates, lag
    results = []
    for direct in (True, False):
        started = time.perf_counter()
        results.append(accumulate(*args, direct=direct))
        print(f"{'legacy' if direct else 'optimized'}: wall={time.perf_counter() - started:.3f}s, "
              f"cumulative peak RSS={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB (Linux)",
              flush=True)
    print(f"max_absolute_error={compare(results[1], results[0]):.3e}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="In-memory streaming correlation benchmark")
    parser.add_argument("--frames", type=int, default=11_411_904)
    parser.add_argument("--candidates", type=int, default=8)
    parser.add_argument("--lag", type=int, default=128)
    opts = parser.parse_args()
    benchmark(opts.frames, opts.candidates, opts.lag)
