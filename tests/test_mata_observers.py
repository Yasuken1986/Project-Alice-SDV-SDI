"""Synthetic, independently calculated checks for MATA acoustic observations."""
import cmath
from dataclasses import replace
import hashlib
import json
from dataclasses import asdict
import math
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import soundfile

from mata.observers import Band, Region, SpectrumConfig, State, analyze
from mata.streaming import ReadInterrupted, Result, Status, read_audio

FS = 44100
# Generators use binary32 WAV; precision bounds account for binary32
# quantization (~6e-8 relative) and binary64 accumulation/FFT error.
FLOAT32_PLACES = 7


class ObserversTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "synthetic.wav"
        self.cfg = SpectrumConfig(16, 8, 16, "rectangular", (
            Band("low", 0, 5512.5), Band("high", 5512.5, FS / 2),
            Band("beyond", FS / 2, FS)))

    def write(self, frames, *, double=False):
        align = 16 if double else 8
        data = b"".join(struct.pack("<dd" if double else "<ff", *pair) for pair in frames)
        self.path.write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(data), b"WAVE",
                                          b"fmt ", 16, 3, 2, FS, FS * align, align,
                                          align * 4, b"data", len(data)) + data)

    def get(self, result, method, ch, name="song", band=None):
        return next(o for o in result.observations if (o.method, o.channel, o.region.name)
                    == (method, ch, name) and (o.band.name if o.band else None) == band)

    def test_silence_is_complete_and_json_finite(self):
        self.write([(0, 0)] * 17)
        result = analyze(self.path, self.cfg, block_frames=3)
        self.assertTrue(result.complete)
        json.dumps(asdict(result), allow_nan=False)
        for ch in ("L", "R"):
            self.assertEqual(self.get(result, "rms", ch).value, 0)
            self.assertEqual(sum(self.get(result, "mean_periodogram", ch).value), 0)
            self.assertEqual(self.get(result, "band_power", ch, band="low").value, 0)
            self.assertIs(self.get(result, "band_fraction", ch, band="low").state, State.UNAVAILABLE)
            self.assertIs(self.get(result, "band_power", ch, band="beyond").state, State.NOT_APPLICABLE)
        self.assertIsNone(self.get(result, "uncentered_correlation", "L/R").value)
        self.assertIsNone(self.get(result, "balance", "L/R").value)
        self.assertIsNone(self.get(result, "side_fraction", "M/S").value)

    def test_impulses_and_signed_dc_by_region(self):
        self.write([(0, 0), (0.75, -0.5), (-1.5, 1.25), (0.25, -0.5)])
        result = analyze(self.path, self.cfg, regions=(Region("passage", 1, 3),), block_frames=1)
        self.assertTrue(result.complete)
        self.assertEqual(self.get(result, "dc", "L").value, -0.125)
        self.assertEqual(self.get(result, "dc", "R", "passage").value, 0.375)
        self.assertEqual(self.get(result, "dc", "L", "passage").value, -0.375)
        peak = self.get(result, "sample_peak", "L")
        self.assertEqual((peak.value, peak.peak_frame), (1.5, 2))
        self.assertEqual(self.get(result, "sample_peak", "R").value, 1.25)
        self.assertEqual(self.get(result, "rms", "L", "passage").value,
                         math.sqrt((.75**2 + 1.5**2) / 2))

    def test_stereo_mid_side_and_polarity(self):
        for scale, mid, side in ((1, .5, 0), (-1, 0, .5)):
            with self.subTest(scale=scale):
                self.write([(0.5, scale * 0.5), (-0.5, -scale * 0.5)] * 8)
                result = analyze(self.path, self.cfg)
                self.assertEqual(self.get(result, "rms", "M").value, mid)
                self.assertEqual(self.get(result, "rms", "S").value, side)
                self.assertEqual(self.get(result, "side_fraction", "M/S").value, 1 if side else 0)
                self.assertEqual(self.get(result, "balance", "L/R").value, 0)
                self.assertEqual(self.get(result, "uncentered_correlation", "L/R").value, scale)
                for ch in ("L", "R"):
                    self.assertEqual(self.get(result, "energy", ch).value, 4)

    def test_single_active_channel(self):
        for frame, expected in (((.5, 0), 1), ((0, .5), -1)):
            self.write([frame] * 7)
            result = analyze(self.path, self.cfg)
            self.assertEqual(self.get(result, "balance", "L/R").value, expected)
            self.assertIs(self.get(result, "uncentered_correlation", "L/R").state, State.UNAVAILABLE)
            self.assertEqual(self.get(result, "rms", "M").value, .25)
            self.assertEqual(self.get(result, "rms", "S").value, .25)

    def test_known_tones_and_unilateral_dc_nyquist(self):
        frames = [(0.5 * math.sin(math.tau * i / 16) + 0.25 * math.cos(math.tau * 4 * i / 16),
                   .25 + .5 * (-1)**i) for i in range(32)]
        self.write(frames)
        result = analyze(self.path, self.cfg)
        self.assertAlmostEqual(self.get(result, "rms", "L").value, math.sqrt(.5**2/2 + .25**2/2),
                               places=FLOAT32_PLACES)
        for band, expected in (("low", .5**2/2), ("high", .25**2/2)):
            self.assertAlmostEqual(self.get(result, "band_power", "L", band=band).value,
                                   expected, places=FLOAT32_PLACES)
        out = self.get(result, "mean_periodogram", "R")
        self.assertEqual(out.grid.frequencies_hz[-1], FS / 2)
        self.assertAlmostEqual(out.value[0] * out.grid.step_hz, .25**2, places=14)
        self.assertAlmostEqual(out.value[-1] * out.grid.step_hz, .5**2, places=14)
        self.assertAlmostEqual(self.get(result, "band_power", "R", band="high").value, .5**2, places=14)

    def test_cross_block_tail_and_reference_direct_dft_odd_fft(self):
        signal = [(.25 * (i % 5 - 2), .125 * (i % 7 - 3)) for i in range(23)]
        self.write(signal)
        original = self.path.read_bytes()
        config = SpectrumConfig(7, 4, 9, "sine")
        results = [analyze(self.path, config, regions=(Region("subset", 2, 12),), block_frames=n)
                   for n in (1, 3, 64)]
        self.assertTrue(all(r.complete for r in results))
        self.assertTrue(all(r.observations == results[0].observations for r in results))
        self.assertEqual(self.path.read_bytes(), original)
        out = self.get(results[0], "mean_periodogram", "L")
        self.assertEqual(out.sha256, hashlib.sha256(original).hexdigest())
        # Starts 0,4,8,12,16: last window ends exactly at frame 23.
        self.assertEqual((out.grid.windows, out.grid.last_window_frames), (5, 7))
        ref = [[] for _ in range(5)]
        for start in range(0, 17, 4):
            weights = [math.sin(math.pi * (i+.5)/7) for i in range(7)]
            for k in range(5):
                x = sum(signal[start+i][0] * weights[i] * cmath.exp(-2j*math.pi*k*i/9)
                        for i in range(7))
                ref[k].append((1 if k == 0 else 2) * abs(x)**2 / (FS * sum(w*w for w in weights)))
        for actual, expected in zip(out.value, ref):
            self.assertTrue(math.isclose(actual, sum(expected)/5, rel_tol=1e-13))
        # The subset has one full window and an unpadded, independently
        # normalized six-frame tail on the same FFT grid.
        sub = self.get(results[0], "mean_periodogram", "L", "subset")
        self.assertEqual((sub.grid.region_origin_frame, sub.grid.windows, sub.grid.last_window_frames),
                         (2, 2, 6))
        expected = []
        for start, length in ((2, 7), (6, 6)):
            w = [math.sin(math.pi * (i+.5)/length) for i in range(length)]
            x = sum(signal[start+i][0] * w[i] * cmath.exp(-2j*math.pi*i/9) for i in range(length))
            expected.append(2 * abs(x)**2 / (FS * sum(v*v for v in w)))
        self.assertTrue(math.isclose(sub.value[1], sum(expected)/2, rel_tol=1e-13))

    def test_flac_and_wav_produce_the_same_observations(self):
        frames = [(.25 * (i % 5 - 2), .125 * (i % 7 - 3)) for i in range(29)]
        self.write(frames)
        flac = self.path.with_suffix(".flac")
        with soundfile.SoundFile(flac, "w", FS, 2, "PCM_24") as writer:
            writer.buffer_write(b"".join(struct.pack("=ii", int(l * 2**31), int(r * 2**31))
                                         for l, r in frames), dtype="int32")
        wav_result = analyze(self.path, self.cfg, block_frames=2)
        flac_result = analyze(flac, self.cfg, block_frames=11)
        self.assertTrue(wav_result.complete and flac_result.complete)
        self.assertEqual(flac_result.observations, tuple(
            replace(o, source=str(flac), sha256=flac_result.read.sha256) for o in wav_result.observations))

    def test_no_operational_output_on_reader_or_observer_failure(self):
        self.write([(0.5, -0.25)] * 30)
        for mode in ("gap", "interrupted", "incomplete", "dropped"):
            def reader(path, consume, **kwargs):
                if mode == "gap":
                    return read_audio(path, lambda b: consume(replace(b, start=b.start + 1)), **kwargs)
                if mode == "interrupted":
                    raise ReadInterrupted(Result(Status.INTERRUPTED, 30, 0, 0, reason="synthetic"))
                if mode == "incomplete":
                    return read_audio(path, lambda b: False, **kwargs)
                return read_audio(path, lambda b: consume(b) if b.index == 0 else None, **kwargs)
            with self.subTest(mode=mode), patch("mata.observers.read_audio", side_effect=reader):
                result = analyze(self.path, self.cfg, block_frames=4)
                self.assertFalse(result.complete)
                self.assertFalse(result.observations)
                self.assertTrue(result.reason)
                self.assertIsNotNone(result.affected_interval)
                if mode == "dropped":
                    self.assertEqual(result.affected_interval, (4, 30))

    def test_invalid_region_and_overflow_fail_closed(self):
        self.write([(0.5, -0.25)] * 30)
        result = analyze(self.path, self.cfg, regions=(Region("outside", 20, 31),))
        self.assertEqual((result.state, result.affected_interval), (State.ERROR, (30, 31)))
        self.assertFalse(result.observations)
        self.write([(1e300, -1e300)] * 4, double=True)
        result = analyze(self.path, self.cfg)
        self.assertIs(result.state, State.ERROR)
        self.assertFalse(result.observations)
