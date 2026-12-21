"""Synthetic comparison contracts; no real files or provider calls."""
from dataclasses import replace
import math
from pathlib import Path
import random
import struct
import tempfile
import unittest

from mata import comparisons as c
from mata import correspondence as temporal
from mata.observers import Band, Region, SpectrumConfig, State, analyze
from mata.streaming import Status


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        rng = random.Random(247)
        self.frames = [(rng.randint(1, 20) / 32, rng.randint(1, 20) / 32)
                       for _ in range(80) for _ in range(8)]
        self.cfg = SpectrumConfig(8, 4, 8, "rectangular", (Band("low", 0, 5512.5),))
        self.mix = self.make("mix", self.frames)
        self.candidate = self.make("candidate", [(l / 2, r / 2) for l, r in self.frames])
        # Test-only construction of a future VERIFIED record, using M2's actual
        # synthetic measurements. The real M2 never returns operational VERIFIED.
        syn = temporal.Calibration(.99, .1, temporal.Provenance.SYNTHETIC,
                                   temporal.Scope.SYNTHETIC_TEST, "a" * 64)
        measured = temporal.verify_correspondence(self.mix.source, self.candidate.source,
                                                   window_frames=8, max_lag_hops=3,
                                                   calibration=syn, block_frames=31)
        self.assertIs(measured.status, temporal.Correspondence.INSUFFICIENT)
        self.assertIs(measured.synthetic_outcome, temporal.Correspondence.VERIFIED)
        pretend_calibration = temporal.Calibration(.99, .1, temporal.Provenance.INDEPENDENT_REFERENCE,
                                                   temporal.Scope.REAL_OUTPUT, "b" * 64)
        self.synthetic_verified = replace(measured, status=temporal.Correspondence.VERIFIED,
                                          calibration=pretend_calibration, synthetic_outcome=None)
        self.ref = self.item(self.mix, "mix")
        self.left = self.ref
        self.right = self.item(self.candidate, "candidate", self.synthetic_verified)
        self.actual_m2 = measured

    def make(self, name, frames):
        path = self.root / (name + ".wav")
        data = b"".join(struct.pack("<ff", *pair) for pair in frames)
        path.write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(data), b"WAVE",
                                     b"fmt ", 16, 3, 2, 44100, 352800, 8, 32,
                                     b"data", len(data)) + data)
        result = analyze(path, self.cfg, regions=(Region("passage", 40, 400),), block_frames=17)
        self.assertTrue(result.complete)
        return result

    def item(self, analysis, role, evidence=None, method="rms", channel="L", band=None):
        obs = next(o for o in analysis.observations if o.region.name == "song" and o.method == method
                   and o.channel == channel and (o.band.name if o.band else None) == band)
        ctx = (c.SourceContext("mix-id", "song-id", "mix", "mixture", True) if role == "mix" else
               c.SourceContext("candidate-id", "song-id", "candidate", "vocal", True,
                               "SDV", "model-id", "checkpoint", "configuration"))
        return c.Input(ctx, analysis, obs, evidence)

    def altered_observation(self, item, **kwargs):
        old = item.observation
        new = replace(old, **kwargs)
        analysis = replace(item.analysis, observations=tuple(new if x == old else x for x in item.analysis.observations))
        return replace(item, analysis=analysis, observation=new)

    def check(self, state, left=None, right=None, **kwargs):
        result = c.compare(left or self.left, right or self.right, reference=kwargs.get("reference", self.ref))
        self.assertIs(result.state, state, result.reason)
        return result

    def test_complete_comparison_and_reproducibility(self):
        result = self.check(c.ComparisonState.COMPARABLE)
        self.assertAlmostEqual(result.delta, -self.left.observation.value / 2)
        self.assertAlmostEqual(result.ratio, .5)
        self.assertEqual(result, self.check(c.ComparisonState.COMPARABLE))
        self.assertIn("no quality ranking", result.limits[0])
        self.assertFalse(hasattr(result, "winner"))

    def test_real_m2_must_abstain(self):
        for evidence in (None, self.actual_m2, replace(self.synthetic_verified, calibration=None)):
            self.check(c.ComparisonState.ABSTAINED, right=replace(self.right, temporal=evidence))

    def test_units_metric_channel_and_region_mismatch(self):
        for fields in (dict(unit="other"), dict(method="dc"), dict(channel="R"),
                       ):
            self.check(c.ComparisonState.NO_COMPARABLE, right=self.altered_observation(self.right, **fields))
        region_obs = next(o for o in self.right.analysis.observations
                          if o.region.name == "passage" and o.method == "rms" and o.channel == "L")
        self.check(c.ComparisonState.NO_COMPARABLE, right=replace(self.right, observation=region_obs))

    def test_spectrum_configuration_and_signal_difference(self):
        left = self.item(self.mix, "mix", method="mean_periodogram")
        right = self.item(self.candidate, "candidate", self.synthetic_verified, method="mean_periodogram")
        result = self.check(c.ComparisonState.COMPARABLE, left=left, right=right)
        self.assertTrue(all(math.isfinite(x) for x in result.delta))
        self.assertEqual(result.limits[1], "spectral power differences are not spectra of signal differences")
        grid = replace(right.observation.grid, config=replace(self.cfg, window="sine"))
        self.check(c.ComparisonState.NO_COMPARABLE, left=left,
                   right=self.altered_observation(right, grid=grid))
        power_l = self.item(self.mix, "mix", method="band_power", band="low")
        power_r = self.item(self.candidate, "candidate", self.synthetic_verified, method="band_power", band="low")
        result = self.check(c.ComparisonState.COMPARABLE, left=power_l, right=power_r)
        self.assertAlmostEqual(result.ratio, .25)

    def test_coverage_provenance_semantics_and_temporal_scope(self):
        bad_analysis = replace(self.right.analysis, state=State.PARTIAL)
        self.check(c.ComparisonState.ABSTAINED, right=replace(self.right, analysis=bad_analysis))
        self.check(c.ComparisonState.ABSTAINED, right=replace(self.right,
                   context=replace(self.right.context, checkpoint=None)))
        self.check(c.ComparisonState.NO_COMPARABLE, right=replace(self.right,
                   context=replace(self.right.context, song_id="different")))
        self.check(c.ComparisonState.ABSTAINED, right=replace(self.right,
                   temporal=replace(self.synthetic_verified, output_path="not-the-candidate")))
        self.check(c.ComparisonState.ABSTAINED, right=replace(self.right,
                   temporal=replace(self.synthetic_verified, regions=(), guards=(), tail=None)))
        self.check(c.ComparisonState.ABSTAINED, right=self.altered_observation(self.right, sha256="c"*64))
        all_left = tuple(replace(region, channel="L") for region in self.synthetic_verified.regions)
        self.check(c.ComparisonState.ABSTAINED, right=replace(self.right,
                   temporal=replace(self.synthetic_verified, regions=all_left)))

    def test_missing_nonfinite_and_undefined_values(self):
        for value in (None, float("nan"), float("inf")):
            self.check(c.ComparisonState.ABSTAINED, right=self.altered_observation(self.right, value=value))
        self.check(c.ComparisonState.ABSTAINED, right=self.altered_observation(self.right, state=State.PARTIAL))
        self.check(c.ComparisonState.ABSTAINED, right=self.altered_observation(self.right, measured_frames=1))

    def test_candidate_semantics_and_reference(self):
        second = replace(self.right, context=replace(self.right.context, source_id="other", branch="SDI"))
        self.check(c.ComparisonState.NO_COMPARABLE, left=self.right, right=second)
        self.check(c.ComparisonState.ABSTAINED, reference=self.right)

    def test_two_candidates_and_all_observer_metrics(self):
        second = self.make("other-candidate", [(l / 4, r / 4) for l, r in self.frames])
        syn = temporal.Calibration(.99, .1, temporal.Provenance.SYNTHETIC,
                                   temporal.Scope.SYNTHETIC_TEST, "a" * 64)
        evidence = temporal.verify_correspondence(self.mix.source, second.source,
                                                   window_frames=8, max_lag_hops=3,
                                                   calibration=syn, block_frames=9)
        fake = replace(evidence, status=temporal.Correspondence.VERIFIED,
                       calibration=self.synthetic_verified.calibration, synthetic_outcome=None)
        for method, channel, band in (("rms", "M", None), ("energy", "S", None),
                                      ("sample_peak", "R", None), ("balance", "L/R", None),
                                      ("uncentered_correlation", "L/R", None),
                                      ("side_fraction", "M/S", None),
                                      ("band_fraction", "R", "low")):
            with self.subTest(method=method):
                left = self.item(self.candidate, "candidate", self.synthetic_verified,
                                 method=method, channel=channel, band=band)
                right = self.item(second, "candidate", fake, method=method, channel=channel, band=band)
                right = replace(right, context=replace(right.context, source_id="second-candidate"))
                self.check(c.ComparisonState.COMPARABLE, left=left, right=right)

    def test_incomplete_and_undefined_spectra_abstain(self):
        left = self.item(self.mix, "mix", method="mean_periodogram")
        right = self.item(self.candidate, "candidate", self.synthetic_verified, method="mean_periodogram")
        self.check(c.ComparisonState.ABSTAINED, left=left,
                   right=self.altered_observation(right, value=(float("nan"),)))
        self.check(c.ComparisonState.ABSTAINED, left=left,
                   right=self.altered_observation(right, grid=None))
        self.check(c.ComparisonState.ABSTAINED, left=left,
                   right=self.altered_observation(right, state=State.UNAVAILABLE))

    def test_zero_denominator_and_signed_measures(self):
        left = self.altered_observation(self.left, value=0.0)
        result = self.check(c.ComparisonState.COMPARABLE, left=left)
        self.assertIsNone(result.ratio)
        self.assertIn("nonzero", result.ratio_reason)
        left = self.item(self.mix, "mix", method="dc")
        right = self.item(self.candidate, "candidate", self.synthetic_verified, method="dc")
        result = self.check(c.ComparisonState.COMPARABLE, left=left, right=right)
        self.assertIsNone(result.ratio)
        self.assertIn("signed", result.ratio_reason)
