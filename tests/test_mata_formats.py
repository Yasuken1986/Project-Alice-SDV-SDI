"""Synthetic format and precision checks for the MATA reader."""
import base64
import hashlib
from pathlib import Path
import struct
import tempfile
import tracemalloc
import unittest

import soundfile

from mata.streaming import ReadFailure, Status, read_audio


class FormatTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "audio.unknown"

    def wav(self, data, bits, *, encoding=1, channels=2, rate=44100, extension=b""):
        align = bits // 8 * channels
        fmt = struct.pack("<HHIIHH", encoding, channels, rate, rate * align, align, bits) + extension
        body = (b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt
                + b"data" + struct.pack("<I", len(data)) + data)
        self.path.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)

    def check_read(self, samples, container, subtype, bits):
        original = self.path.read_bytes()
        blocks = []
        result = read_audio(self.path, blocks.append, block_frames=2)
        self.assertEqual(result.status, Status.COMPLETE)
        self.assertEqual((result.info.container, result.info.subtype, result.info.bits),
                         (container, subtype, bits))
        self.assertEqual((result.info.sample_rate, result.info.channels, result.info.frames,
                          result.info.size_bytes, result.info.numeric_type),
                         (44100, 2, len(samples), len(original), "float64"))
        self.assertEqual([(b.index, b.start, b.end, b.channels, b.continuity) for b in blocks],
                         [(0, 0, 2, ("L", "R"), "contiguous"), (1, 2, 3, ("L", "R"), "contiguous")])
        self.assertTrue(all(b.info == result.info for b in blocks))
        self.assertEqual([pair for block in blocks for pair in block.frames()], samples)
        self.assertEqual(result.sha256, hashlib.sha256(original).hexdigest())
        self.assertEqual(self.path.read_bytes(), original)
        return blocks

    def test_wav_pcm_8_16_24_and_32(self):
        for bits in (8, 16, 24, 32):
            with self.subTest(bits=bits):
                scale = 1 << (bits - 1)
                frames = [(scale - 1, -scale), (scale // 2 + 1, -scale // 2), (1, -1)]
                self.wav(b"".join((v if bits > 8 else v + 128).to_bytes(bits // 8, "little",
                                                                        signed=bits > 8)
                                  for frame in frames for v in frame), bits)
                self.check_read([(l / scale, r / scale) for l, r in frames],
                                "WAV", "PCM_U8" if bits == 8 else f"PCM_{bits}", bits)

    def test_wav_extensible_effective_depth(self):
        extension = struct.pack("<HHI", 22, 24, 3) + bytes.fromhex("0100000000001000800000aa00389b71")
        frames = [(8388607, -8388608), (4, -8), (1, -1)]
        self.wav(b"".join(struct.pack("<ii", l << 8, r << 8) for l, r in frames),
                 32, encoding=0xFFFE, extension=extension)
        self.check_read([(l / 2**23, r / 2**23) for l, r in frames], "WAV", "PCM_32", 24)

    def test_wav_extensible_rejects_unspecified_channel_positions(self):
        extension = struct.pack("<HHI", 22, 24, 0) + bytes.fromhex("0100000000001000800000aa00389b71")
        self.wav(bytes(8), 32, encoding=0xFFFE, extension=extension)
        with self.assertRaisesRegex(ReadFailure, "channel mask must specify front left and right"):
            read_audio(self.path, lambda _: self.fail("block delivered without verified L/R"))

    def test_wav_float_preserves_headroom(self):
        frames = [(1.5, -1.75), (-2.0, 2.25), (-0.125, 0.125)]
        self.wav(b"".join(struct.pack("<ff", *pair) for pair in frames), 32, encoding=3)
        self.check_read(frames, "WAV", "FLOAT", 32)

    def test_wav_double_preserves_precision(self):
        frames = [(1 + 2**-40, -1.75), (-2.0, 2.25), (-0.125, 0.125)]
        self.wav(b"".join(struct.pack("<dd", *pair) for pair in frames), 64, encoding=3)
        self.check_read(frames, "WAV", "DOUBLE", 64)

    def write_flac(self, subtype, frames, repeats=1, *, rate=44100, channels=2):
        payload = b"".join(struct.pack("=" + "i" * channels, *frame) for frame in frames)
        with soundfile.SoundFile(self.path, mode="w", format="FLAC", subtype=subtype,
                                 samplerate=rate, channels=channels) as output:
            for _ in range(repeats):
                output.buffer_write(payload, dtype="int32")

    def test_flac_8_16_and_24(self):
        for bits, subtype in ((8, "PCM_S8"), (16, "PCM_16"), (24, "PCM_24")):
            with self.subTest(bits=bits):
                step = 1 << (32 - bits)
                frames = [(2**31 - step, -2**31), (2**30 + step, -2**30), (step, -step)]
                self.write_flac(subtype, frames)
                blocks = self.check_read([(l / 2**31, r / 2**31) for l, r in frames],
                                         "FLAC", subtype, bits)
                self.assertTrue(all(b.info.storage_bits == 32 for b in blocks))
                self.assertEqual(b"".join(b.data for b in blocks),
                                 b"".join(struct.pack("=ii", *pair) for pair in frames))

    def test_flac_20_bit_is_rejected_without_relabeling(self):
        # libFLAC 1.5.0 encoded three 20-bit stereo frames at 44100 Hz:
        # (524287, -524288), (262145, -262145), (1, -1). No audio source file.
        self.path.write_bytes(base64.b64decode(
            "ZkxhQ4AAACIQABAAAAAaAAAaCsRDMAAAAAO5pugrk94pfFEY+Rms7Z3a//hpGgACZwJ///QAAQAAECgAAL//////vcA="))
        with self.assertRaisesRegex(ReadFailure, "unsupported FLAC depth: 20 bits"):
            read_audio(self.path, lambda _: self.fail("unsupported FLAC block delivered"))

    def test_reject_wrong_rate_and_mono_in_each_container(self):
        for container in ("WAV", "FLAC"):
            for rate, channels in ((48000, 2), (44100, 1)):
                with self.subTest(container=container, rate=rate, channels=channels):
                    if container == "WAV":
                        self.wav(bytes(2 * channels), 16, rate=rate, channels=channels)
                    else:
                        self.write_flac("PCM_16", [(0,) * channels], rate=rate, channels=channels)
                    with self.assertRaisesRegex(ReadFailure, "44100 Hz and two channels"):
                        read_audio(self.path, lambda _: None)

    def test_reject_nonfinite_float_data(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self.wav(struct.pack("<ff", 1.5, value), 32, encoding=3)
                with self.assertRaisesRegex(ReadFailure, "non-finite sample"):
                    read_audio(self.path, lambda _: self.fail("invalid block delivered"))

    def test_reject_truncated_flac(self):
        self.write_flac("PCM_24", [(2**30, -2**30)] * 1000, repeats=20)
        with self.path.open("r+b") as f:
            f.truncate(self.path.stat().st_size - 3)
        with self.assertRaises(ReadFailure) as caught:
            read_audio(self.path, lambda _: None)
        self.assertEqual(caught.exception.result.status, Status.FAILED)

    def test_detect_file_changes(self):
        self.wav(bytes(16), 16)

        def change(_):
            with self.path.open("r+b") as f:
                f.seek(44)
                f.write(b"X")

        with self.assertRaisesRegex(ReadFailure, "changed during reading"):
            read_audio(self.path, change, block_frames=2)

    def test_flac_memory_and_small_blocks(self):
        def peak(repeats):
            self.write_flac("PCM_24", [(2**30 + i * 256, -2**30) for i in range(1000)], repeats)
            def consume(block):
                self.assertLessEqual(block.count, 1024)
            tracemalloc.start()
            try:
                result = read_audio(self.path, consume, block_frames=1024)
                _, measured = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertEqual((result.status, result.completed_frames), (Status.COMPLETE, repeats * 1000))
            return measured

        peak(1)  # Warm decoder bindings before comparing allocation peaks.
        short, long = peak(20), peak(300)
        print(f"FLAC tracemalloc peaks: {short}, {long} bytes")
        self.assertLess(long - short, 256 * 1024, (short, long))
