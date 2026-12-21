"""Synthetic-only tests for MATA temporal correspondence."""
from dataclasses import replace
import hashlib
from pathlib import Path
import random
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import soundfile

from mata import correspondence as temporal
from mata.streaming import ReadInterrupted, Result, Status, read_audio


class CorrespondenceTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.mix = Path(tmp.name) / "mix.wav"
        self.output = Path(tmp.name) / "output.wav"
        self.window = 8
        rng = random.Random(187)
        self.signal = [(rng.randint(1, 60) / 64, rng.randint(1, 60) / 64)
                       for _ in range(90)]
        # Synthetic-only: planted peaks have r=1 and independently generated
        # neighboring windows are decorrelated. These are not MVSEP cutoffs.
        self.calibration = temporal.Calibration(
            .99, .1, temporal.Provenance.SYNTHETIC, temporal.Scope.SYNTHETIC_TEST,
            hashlib.sha256(Path(__file__).read_bytes()).hexdigest())

    def frames(self, values, tail=0):
        # Deterministic pulse pattern with varying magnitudes in the tail.
        pulse = [(1/8, 0), (1/2, 1/8), (0, 3/4), (1/4, 0), (0, 1/4)]
        return [pair for pair in values for _ in range(self.window)] + (pulse * tail)[:tail]

    def write(self, path, values, tail=0):
        self.write_frames(path, self.frames(values, tail))

    def write_frames(self, path, values):
        data = b"".join(struct.pack("<ff", *pair) for pair in values)
        path.write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(data), b"WAVE",
                                     b"fmt ", 16, 3, 2, 44100, 352800, 8, 32, b"data", len(data)) + data)

    def verify(self, **options):
        return temporal.verify_correspondence(
            self.mix, self.output, **({"window_frames": 8, "max_lag_hops": 3,
                                      "calibration": self.calibration, "block_frames": 7} | options))

    def test_coincident_with_gain_block_invariance_and_unmodified_files(self):
        self.write(self.mix, self.signal, tail=5)
        self.write_frames(self.output, [(l * 4, r / 2) for l, r in self.frames(self.signal, 5)])
        before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.mix, self.output)]
        a, b = self.verify(), self.verify(block_frames=64)
        self.assertIs(a.status, temporal.Correspondence.INSUFFICIENT)
        self.assertIs(a.synthetic_outcome, temporal.Correspondence.VERIFIED)
        self.assertEqual(a.tail, b.tail)
        self.assertEqual(a.tail.equal, (False, False))
        self.assertTrue(a.tail.consistent)
        self.assertEqual(a.guards, b.guards)
        self.assertFalse(a.sample_exact_verified)
        self.assertEqual(a.regions, b.regions)
        self.assertEqual([e.best_lag_frames for e in a.regions], [0] * 6)
        self.assertEqual([r.completed_frames for r in (a.mix, a.output)], [725, 725])
        self.assertEqual([a.mix.sha256, a.output.sha256], before)
        self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.mix, self.output)], before)

    def test_flac_mix_and_wav_output(self):
        self.mix = self.mix.with_suffix(".flac")
        with soundfile.SoundFile(self.mix, mode="w", format="FLAC", subtype="PCM_24",
                                 samplerate=44100, channels=2) as encoded:
            for left, right in self.signal:
                encoded.buffer_write(struct.pack("=ii", int(left * 2**31), int(right * 2**31))
                                     * self.window, dtype="int32")
        self.write(self.output, self.signal)
        result = self.verify()
        self.assertIs(result.status, temporal.Correspondence.INSUFFICIENT)
        self.assertIs(result.synthetic_outcome, temporal.Correspondence.VERIFIED)
        self.assertEqual((result.mix.info.container, result.output.info.container), ("FLAC", "WAV"))

    def test_known_positive_and_negative_lags_including_search_boundary(self):
        self.write(self.mix, self.signal)
        for lag in (-3, -1, 1, 3):
            shifted = ([(0, 0)] * lag + self.signal[:-lag] if lag > 0 else
                       self.signal[-lag:] + [(0, 0)] * -lag)
            self.write(self.output, shifted)
            with self.subTest(lag=lag):
                result = self.verify()
                self.assertIs(result.synthetic_outcome, temporal.Correspondence.NOT_VERIFIED)
                self.assertEqual([r.best_lag_frames for r in result.regions], [8 * lag] * 6)
                self.assertEqual({r.pairs_per_lag for r in result.regions}, {28})
                self.assertTrue(all(len(r.scores) == 7 for r in result.regions))

    def test_channels_disagree_and_output_is_evaluated_independently(self):
        self.write(self.mix, self.signal)
        delayed = [(0, 0)] + self.signal[:-1]
        self.write(self.output, [(l, dr) for (l, _), (_, dr) in zip(self.signal, delayed)])
        result = self.verify()
        self.assertIs(result.synthetic_outcome, temporal.Correspondence.NOT_VERIFIED)
        self.assertEqual([r.best_lag_frames for r in result.regions], [0, 8] * 3)
        self.write(self.output, self.signal)
        self.assertIs(self.verify().synthetic_outcome, temporal.Correspondence.VERIFIED)

    def test_periodic_ties_and_silence_abstain(self):
        for signal in ([(0, 0)] * 90, [(1, 0), (0, 1)] * 45):
            self.write(self.mix, signal)
            self.write(self.output, signal)
            result = self.verify()
            self.assertIs(result.status, temporal.Correspondence.INSUFFICIENT)
            self.assertFalse(any(r.decisive for r in result.regions))

    def test_short_or_uncalibrated_measurement_abstains(self):
        self.write(self.mix, self.signal)
        self.write(self.output, self.signal)
        result = self.verify(calibration=None)
        self.assertEqual(len(result.regions), 6)
        self.assertIs(result.status, temporal.Correspondence.INSUFFICIENT)
        self.write(self.mix, self.signal[:13])
        self.write(self.output, self.signal[:13])
        self.assertIs(self.verify().status, temporal.Correspondence.INSUFFICIENT)

    def test_geometry_mismatch(self):
        self.write(self.mix, self.signal)
        self.write(self.output, self.signal, tail=1)
        self.assertIs(self.verify().status, temporal.Correspondence.NOT_VERIFIED)

    def test_divisible_and_partial_coverage_at_song_limits(self):
        for tail in (0, 1, 5):
            with self.subTest(tail=tail):
                self.write(self.mix, self.signal, tail=tail)
                self.write(self.output, self.signal, tail=tail)
                a, b = self.verify(block_frames=1), self.verify(block_frames=721)
                self.assertIs(a.status, temporal.Correspondence.INSUFFICIENT)
                expected_status = (temporal.Correspondence.INSUFFICIENT if tail == 1
                                   else temporal.Correspondence.VERIFIED)
                self.assertIs(a.synthetic_outcome, expected_status)
                self.assertEqual(a.regions, b.regions)
                self.assertEqual(a.comparison_intervals, b.comparison_intervals)
                self.assertEqual(a.tail, b.tail)
                self.assertEqual(a.guards, b.guards)
                self.assertEqual(a.mix.completed_frames, 720 + tail)
                expected = ((0, 24), (24, 248), (248, 472), (472, 696), (696, 720))
                self.assertEqual([(edge.start_frame, edge.end_frame, edge.compared_frames)
                                  for edge in a.guards], [(0, 24, 24), (696, 720, 24)])
                self.assertTrue(all(edge.consistent for edge in a.guards))
                self.assertEqual(a.comparison_intervals, expected + (((720, 720 + tail),) if tail else ()))
                self.assertEqual(sum(end - start for start, end in a.comparison_intervals),
                                 a.mix.completed_frames)
                if tail:
                    self.assertEqual(a.comparison_intervals[-1], (720, 720 + tail))
                    self.assertEqual(a.tail.compared_frames, tail)
                    self.assertEqual(a.tail.consistent, tail > 1)
                else:
                    self.assertIsNone(a.tail)
                    self.assertEqual(len(a.comparison_intervals), 5)

    def test_guard_sample_differences_preserve_envelope_and_confirmation(self):
        self.write(self.mix, self.signal)
        self.write(self.output, self.signal)
        reference = self.verify()
        for guard, edge_frame in ((0, 0), (1, 719)):
            with self.subTest(guard=guard):
                frames = [pair for pair in self.signal for _ in range(self.window)]
                left, right = frames[edge_frame]
                frames[edge_frame] = (left, -right)
                self.write_frames(self.output, frames)
                result = self.verify()
                # A sign flip leaves RMS and every Pearson score unchanged.
                self.assertEqual(result.regions, reference.regions)
                self.assertEqual(result.comparison_intervals, reference.comparison_intervals)
                self.assertEqual(result.guards[guard].equal, (True, False))
                self.assertTrue(result.guards[1 - guard].consistent)
                self.assertTrue(result.guards[guard].consistent)
                self.assertIs(result.synthetic_outcome, temporal.Correspondence.VERIFIED)

    def test_silent_channel_in_either_guard_is_insufficient(self):
        for guard, start in ((0, 0), (1, 696)):
            with self.subTest(guard=guard):
                frames = [pair for pair in self.signal for _ in range(self.window)]
                frames[start:start + 24] = [(left, 0) for left, _ in frames[start:start + 24]]
                self.write_frames(self.mix, frames)
                self.write_frames(self.output, frames)
                result = self.verify()
                self.assertTrue(all(e.decisive and e.best_lag_frames == 0 for e in result.regions))
                self.assertEqual(result.guards[guard].equal, (True, True))
                self.assertEqual(result.guards[guard].active, (True, False))
                self.assertEqual(result.guards[guard].compared_frames, 24)
                self.assertIs(result.synthetic_outcome, temporal.Correspondence.INSUFFICIENT)

    def test_polarity_inversion_preserves_timing_including_tail(self):
        frames = self.frames(self.signal, 5)
        self.write_frames(self.mix, frames)
        self.write_frames(self.output, [(-l, -r) for l, r in frames])
        result = self.verify()
        self.assertTrue(all(e.consistent and e.equal == (False, False)
                            for e in (*result.guards, result.tail)))
        self.assertIs(result.synthetic_outcome, temporal.Correspondence.VERIFIED)
        self.assertFalse(result.sample_exact_verified)

    def test_planted_delay_in_each_edge_blocks_confirmation(self):
        frames = self.frames(self.signal, 5)
        for start, end, edge_index in ((0, 24, 0), (696, 720, 1), (720, 725, 2)):
            with self.subTest(start=start, end=end):
                mix = frames.copy()
                # Isolated stereo event, delayed by one frame inside the same edge.
                mix[start:end] = [(0, 0), (1, 1)] + [(0, 0)] * (end - start - 2)
                output = mix.copy()
                output[start:end] = [(0, 0)] + mix[start:end - 1]
                self.write_frames(self.mix, mix)
                self.write_frames(self.output, output)
                result = self.verify()
                self.assertTrue(all(e.decisive and e.best_lag_frames == 0 for e in result.regions))
                edge = (*result.guards, result.tail)[edge_index]
                self.assertEqual(edge.compared_frames, end - start)
                self.assertTrue(all(v < 0 for v in edge.envelope_scores))
                self.assertIs(result.synthetic_outcome, temporal.Correspondence.INSUFFICIENT)

    def test_silent_tail_is_inconclusive(self):
        frames = [pair for pair in self.signal for _ in range(self.window)]
        self.write_frames(self.mix, frames + [(0, 0)])
        self.write_frames(self.output, frames + [(0, 0)])
        result = self.verify()
        self.assertEqual(result.tail.active, (False, False))
        self.assertIs(result.synthetic_outcome, temporal.Correspondence.INSUFFICIENT)

    def test_claimed_real_calibration_cannot_enable_operational_verification(self):
        with self.assertRaises(ValueError):
            replace(self.calibration, scope=temporal.Scope.REAL_OUTPUT)
        with self.assertRaises(ValueError):
            replace(self.calibration, artifact_sha256="free text")
        real_claim = replace(self.calibration, scope=temporal.Scope.REAL_OUTPUT,
                             provenance=temporal.Provenance.INDEPENDENT_REFERENCE)
        self.write(self.mix, self.signal, tail=1)
        self.write(self.output, self.signal, tail=1)
        result = self.verify(calibration=real_claim)
        self.assertIs(result.status, temporal.Correspondence.INSUFFICIENT)
        self.assertIsNone(result.synthetic_outcome)
        self.assertFalse(result.tail.consistent)
        self.assertFalse(any(e.decisive for e in result.regions))

    def test_partial_final_window_is_measured_without_padding(self):
        self.write_frames(self.mix, [(0, 0)] * 8 + [(3, 4), (3, 4)])
        with temporal.TemporaryFile() as spool:
            envelope = temporal._Envelope(spool, 8)
            self.assertIs(read_audio(self.mix, envelope.consume, block_frames=3).status, Status.COMPLETE)
            envelope.flush()
            self.assertEqual((envelope.frames, envelope.windows), (10, 2))
            spool.seek(0)
            self.assertEqual(list(temporal._PAIR.iter_unpack(spool.read())), [(0., 0.), (3., 4.)])

    def test_truncation_and_interrupted_read_never_verify(self):
        self.write(self.mix, self.signal)
        self.write(self.output, self.signal)
        self.output.write_bytes(self.output.read_bytes()[:-1])
        self.assertIs(self.verify().status, temporal.Correspondence.INSUFFICIENT)

        def interrupted(path, consume, **kw):
            if path == self.output:
                raise ReadInterrupted(Result(Status.INTERRUPTED, 720, 10, 2, reason="synthetic stop"))
            return read_audio(path, consume, **kw)

        with patch.object(temporal, "read_audio", side_effect=interrupted):
            result = self.verify()
        self.assertIs(result.status, temporal.Correspondence.INSUFFICIENT)
        self.assertIs(result.output.status, Status.INTERRUPTED)

    def test_discontinuity_and_missing_measurement_coverage(self):
        self.write(self.mix, self.signal)
        self.write(self.output, self.signal)
        for start in (0, 1):
            def incomplete(path, consume, **kw):
                def drop_or_shift(block):
                    if block.index == 0:
                        if start:
                            consume(replace(block, start=start))
                    elif start:
                        consume(block)
                return read_audio(path, drop_or_shift, **kw)
            with patch.object(temporal, "read_audio", side_effect=incomplete):
                self.assertIs(self.verify().status, temporal.Correspondence.INSUFFICIENT)

    def test_subwindow_shift_is_not_sample_exact(self):
        self.write(self.mix, self.signal)
        frames = [pair for pair in self.signal for _ in range(self.window)]
        self.write_frames(self.output, [(0, 0)] + frames[:-1])
        result = self.verify()
        self.assertFalse(result.sample_exact_verified)
        self.assertEqual([r.best_lag_frames for r in result.regions], [0] * 6)
