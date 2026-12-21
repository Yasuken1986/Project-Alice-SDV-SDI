"""Synthetic-only tests for the MATA module 1 read and continuity contracts."""
import hashlib
import struct
import tempfile
import tracemalloc
import unittest
from pathlib import Path
from unittest.mock import patch

from mata.streaming import Block, Continuity, MAX_BLOCK_FRAMES, ReadFailure, ReadInterrupted, Status, read_wav


def wav(path, frames, rate=48000):
    data = b"".join(struct.pack("<ff", *frame) for frame in frames)
    path.write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(data), b"WAVE",
                                 b"fmt ", 16, 3, 2, rate, rate * 8, 8, 32,
                                 b"data", len(data)) + data)


def block(index, start, count=2):
    return Block(index, start, count, 48000, struct.pack("<ff", 0.25, -0.5) * count)


class StreamingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.wav"

    def test_stereo_blocks_indices_and_integrity(self):
        frames = [(0.25, -0.5), (0.5, -0.25), (0.75, -0.75), (0.0, 0.25), (-0.5, 0.5)]
        wav(self.path, frames)
        before = hashlib.sha256(self.path.read_bytes()).hexdigest()
        blocks = []
        result = read_wav(self.path, blocks.append, block_frames=2)
        self.assertEqual(result.status, Status.COMPLETE)
        self.assertEqual((result.expected_frames, result.completed_frames, result.completed_blocks), (5, 5, 3))
        self.assertEqual([(b.index, b.start, b.end, b.count, b.continuity) for b in blocks],
                         [(0, 0, 2, 2, "contiguous"), (1, 2, 4, 2, "contiguous"),
                          (2, 4, 5, 1, "contiguous")])
        self.assertEqual([frame for b in blocks for frame in b.frames()], frames)
        self.assertTrue(all(b.channels == ("L", "R") and b.sample_rate == 48000 for b in blocks))
        self.assertEqual(result.sha256, before)
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), before)

    def test_valid_continuity_and_exact_end(self):
        tracker = Continuity(4, 48000)
        tracker.accept(block(0, 0))
        tracker.accept(block(1, 2))
        self.assertEqual(tracker.finish(end_verified=True).status, Status.COMPLETE)

    def test_partial_and_unverified_end_are_incomplete(self):
        t = Continuity(4, 48000)
        t.accept(block(0, 0))
        result = t.finish(end_verified=True)
        self.assertEqual((result.status, result.completed_frames, result.affected_start, result.affected_end),
                         (Status.INCOMPLETE, 2, 2, 4))
        t = Continuity(2, 48000)
        t.accept(block(0, 0))
        self.assertEqual(t.finish(end_verified=False).status, Status.INCOMPLETE)

    def test_unknown_expected_length(self):
        t = Continuity(None, 48000)
        t.accept(block(0, 0))
        self.assertEqual(t.finish(end_verified=True).status, Status.UNKNOWN)

    def assert_anomaly(self, sequence, message, prefix):
        tracker = Continuity(10, 48000)
        with self.assertRaises(ReadFailure) as caught:
            for item in sequence:
                tracker.accept(item)
        result = caught.exception.result
        self.assertEqual((result.status, result.reason, result.completed_frames),
                         (Status.FAILED, message, prefix))
        self.assertEqual(tracker.finish(end_verified=True), result)
        with self.assertRaises(RuntimeError):
            tracker.accept(block(3, 6))
        return result

    def test_gap(self):
        result = self.assert_anomaly([block(0, 0), block(1, 4)], "gap", 2)
        self.assertEqual((result.affected_start, result.affected_end), (4, 6))

    def test_overlap(self):
        self.assert_anomaly([block(0, 0), block(1, 1)], "overlap", 2)

    def test_repeat(self):
        self.assert_anomaly([block(0, 0), block(0, 0)], "repeated block", 2)

    def test_out_of_order(self):
        self.assert_anomaly([block(0, 0), block(1, 2), block(0, 0)], "out-of-order block", 4)

    def test_skipped_index(self):
        self.assert_anomaly([block(0, 0), block(2, 2)], "skipped block index", 2)

    def test_invalid_and_nonfinite_blocks(self):
        self.assert_anomaly([Block(0, 0, 0, 48000, b"")], "invalid block", 0)
        self.assert_anomaly([Block(0, 0, 1, 48000, struct.pack("<ff", float("nan"), 0.0))],
                            "non-finite sample", 0)

    def test_beyond_expected(self):
        t = Continuity(1, 48000)
        with self.assertRaises(ReadFailure) as caught:
            t.accept(block(0, 0))
        self.assertEqual(caught.exception.result.reason, "block beyond expected end")

    def test_cancel_is_incomplete_even_on_last_block(self):
        wav(self.path, [(0.0, 1.0)] * 5)
        result = read_wav(self.path, lambda b: False, block_frames=2)
        self.assertEqual((result.status, result.completed_frames, result.affected_start), (Status.INCOMPLETE, 2, 0))
        result = read_wav(self.path, lambda b: False, block_frames=5)
        self.assertEqual(result.status, Status.INCOMPLETE)

    def test_interruption_propagates_with_diagnostic(self):
        wav(self.path, [(0.0, 1.0)] * 5)
        def interrupt(b):
            if b.index == 1:
                raise KeyboardInterrupt("cancelled")
        with self.assertRaises(ReadInterrupted) as caught:
            read_wav(self.path, interrupt, block_frames=2)
        self.assertIsInstance(caught.exception.__cause__, KeyboardInterrupt)
        self.assertEqual((caught.exception.result.status, caught.exception.result.completed_frames),
                         (Status.INTERRUPTED, 4))
        self.assertEqual((caught.exception.result.affected_block, caught.exception.result.affected_start,
                          caught.exception.result.affected_end), (1, 2, 4))

    def test_consumer_error_propagates(self):
        wav(self.path, [(0.0, 1.0)] * 4)
        def fail(_):
            raise OSError("simulated read consumer error")
        with self.assertRaises(ReadFailure) as caught:
            read_wav(self.path, fail, block_frames=2)
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertEqual(caught.exception.result.status, Status.FAILED)
        self.assertEqual(caught.exception.result.completed_frames, 2)

    def test_io_failure_during_second_block(self):
        wav(self.path, [(0.0, 1.0)] * 5)
        real_open = Path.open

        class BrokenStream:
            def __init__(self, stream):
                self.stream = stream

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return self.stream.__exit__(*args)

            def __getattr__(self, name):
                return getattr(self.stream, name)

            def read(self, size=-1):
                if self.stream.tell() == 60 and size == 16:
                    raise OSError("synthetic I/O failure")
                return self.stream.read(size)

        with patch.object(Path, "open", lambda path, *a, **kw: BrokenStream(real_open(path, *a, **kw))):
            with self.assertRaises(ReadFailure) as caught:
                read_wav(self.path, lambda _: None, block_frames=2)
        result = caught.exception.result
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertEqual((result.status, result.completed_frames, result.affected_block,
                          result.affected_start, result.affected_end), (Status.FAILED, 2, 1, 2, 4))

    def test_empty_and_truncated_files_fail(self):
        wav(self.path, [])
        with self.assertRaises(ReadFailure) as caught:
            read_wav(self.path, lambda _: None)
        self.assertIn("empty", caught.exception.result.reason)
        wav(self.path, [(0.0, 0.0)] * 4)
        with self.path.open("r+b") as stream:
            stream.truncate(44 + 8)
        with self.assertRaises(ReadFailure) as caught:
            read_wav(self.path, lambda _: None)
        self.assertEqual(caught.exception.result.status, Status.FAILED)

    def test_block_size_is_bounded(self):
        with self.assertRaises(ValueError):
            read_wav(self.path, lambda _: None, block_frames=MAX_BLOCK_FRAMES + 1)

    def test_memory_does_not_grow_with_number_of_blocks(self):
        def make(n):
            payload = struct.pack("<ff", 0.25, -0.5) * 1000
            with self.path.open("wb") as stream:
                stream.write(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + n * 8, b"WAVE",
                                         b"fmt ", 16, 3, 2, 48000, 384000, 8, 32, b"data", n * 8))
                for _ in range(n // 1000):
                    stream.write(payload)
        def peak(n):
            make(n)
            tracemalloc.start()
            result = read_wav(self.path, lambda _: None, block_frames=1024)
            _, measured = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            self.assertEqual(result.status, Status.COMPLETE)
            return measured
        short = peak(20000)
        long = peak(300000)
        print(f"\ntracemalloc peak: 20,000 frames={short} bytes; 300,000 frames={long} bytes")
        # The longer PCM adds 2.24 MB, while fixed-buffer allocation variation
        # is allowed 256 KiB; the consumer deliberately retains no blocks.
        self.assertLess(long - short, 256 * 1024, (short, long))


if __name__ == "__main__":
    unittest.main()
