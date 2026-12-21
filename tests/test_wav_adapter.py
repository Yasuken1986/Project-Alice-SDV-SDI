"""Only small, generated WAV fixtures; no music or external codecs."""
import hashlib
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import wave

from alice_sdv_sdi import wav_adapter as wav
from alice_sdv_sdi.numeric_executor import execute
from mata.streaming import read_wav as read_mata, Status


class WavAdapterTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.out = self.root / 'result.wav'
        self.samples = struct.pack('<ffff', 0.25, -0.5, -0.0, 2.0)

    def pcm(self, *, channels=2, rate=44100, samples=(32767, -32768, -1, 42)):
        path = self.root / 'pcm.wav'
        with wave.open(str(path), 'wb') as stream:
            stream.setparams((channels, 2, rate, 0, 'NONE', 'not compressed'))
            stream.writeframes(struct.pack(f'<{len(samples)}h', *samples))
        return path

    def test_pcm_conversion_order_and_geometry(self):
        path = self.pcm()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        result = wav.read_wav(path, expected_frames=2, expected_sha256=digest)
        self.assertEqual(result.data, struct.pack('<ffff', 32767/32768, -1, -1/32768, 42/32768))
        self.assertEqual((result.frames, result.sha256, result.source_encoding), (2, digest, 'PCM_16'))
        self.assertEqual(result.duration_seconds, 2/44100)

    def test_pcm_widths_and_float32_rounding(self):
        for width, payload, expected in (
            (1, bytes((0, 255)), (-1.0, 127/128)),
            (3, bytes.fromhex('000080ffff7f'), (-1.0, 8388607/8388608)),
            (4, struct.pack('<ii', -2147483648, 2147483647), (-1.0, 1.0)),
        ):
            with self.subTest(width=width):
                with wave.open(str(self.out), 'wb') as stream:
                    stream.setparams((2, width, 44100, 0, 'NONE', 'not compressed'))
                    stream.writeframes(payload)
                self.assertEqual(struct.unpack('<ff', wav.read_wav(self.out).data), expected)

    def test_float32_roundtrip_and_mata_compatibility(self):
        written = wav.write_wav(self.out, self.samples, expected_frames=2)
        self.assertEqual(written.sha256, hashlib.sha256(self.out.read_bytes()).hexdigest())
        result = wav.read_wav(self.out, expected_sha256=written.sha256)
        self.assertEqual((result.data, result.frames, result.source_encoding), (self.samples, 2, 'FLOAT'))
        observed = []
        mata = read_mata(self.out, observed.append)
        self.assertIs(mata.status, Status.COMPLETE)
        self.assertEqual((mata.info.channels, mata.info.sample_rate, mata.completed_frames), (2, 44100, 2))
        self.assertEqual(b''.join(block.data for block in observed), self.samples)

    def test_wrong_channels_or_rate(self):
        for channels, rate in ((1, 44100), (4, 44100), (2, 48000)):
            with self.subTest(channels=channels, rate=rate), self.assertRaisesRegex(ValueError, '44100'):
                wav.read_wav(self.pcm(channels=channels, rate=rate))

    def test_invalid_files(self):
        data = self.pcm().read_bytes()
        for raw in (b'', b'broken', data[:-1], b'RIFX' + data[4:], data + b'!', self.pcm(samples=()).read_bytes()):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.out.write_bytes(raw)
                wav.read_wav(self.out)

    def test_bad_hash_and_dimensions(self):
        path = self.pcm()
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            wav.read_wav(path, expected_sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'frame count'):
            wav.read_wav(path, expected_frames=3)
        for payload in (b'', self.samples[:-1], struct.pack('<ff', float('nan'), 0)):
            with self.assertRaises(ValueError):
                wav.write_wav(self.out, payload)
        with self.assertRaisesRegex(ValueError, 'frame count'):
            wav.write_wav(self.out, self.samples, expected_frames=3)
        self.assertFalse(self.out.exists())

    def test_reject_nonfinite_float_input(self):
        wav.write_wav(self.out, self.samples)
        self.out.write_bytes(self.out.read_bytes()[:-4] + struct.pack('<f', float('inf')))
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            wav.read_wav(self.out)

    def test_existing_original_hardlink_and_symlinks_are_preserved(self):
        path = self.pcm()
        before = path.read_bytes()
        hard = self.root / 'hard.wav'
        sym = self.root / 'sym.wav'
        os.link(path, hard)
        sym.symlink_to(path)
        for dest in (path, hard, sym):
            with self.assertRaises(FileExistsError):
                wav.write_wav(dest, self.samples)
        self.assertEqual(path.read_bytes(), before)
        with self.assertRaises(OSError):
            wav.read_wav(sym)
        self.assertTrue(sym.is_symlink())

    def test_invalid_paths_and_fifo_rejected(self):
        path = self.pcm()
        alias = self.root / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        for invalid in (self.root / '..' / 'x.wav', self.root / 'x.flac', alias / path.name):
            with self.subTest(invalid=invalid), self.assertRaises((ValueError, OSError)):
                wav.read_wav(invalid)
            with self.assertRaises((ValueError, OSError)):
                wav.write_wav(invalid, self.samples)
        fifo = self.root / 'fifo.wav'
        os.mkfifo(fifo)
        with self.assertRaisesRegex(ValueError, 'regular'):
            wav.read_wav(fifo)

    def test_write_failure_and_interrupt_clean_only_owned_temp(self):
        path = self.pcm()
        other = self.root / '.alice-wav-unrelated'
        other.touch()
        before = path.read_bytes()
        for error in (OSError('disk full'), KeyboardInterrupt()):
            def fail(stream, header, data):
                stream.write(header + data[:4])
                raise error
            with patch.object(wav, '_write', side_effect=fail):
                with self.assertRaises(type(error)) as caught:
                    wav.write_wav(self.out, self.samples)
            self.assertIs(caught.exception, error)
            self.assertEqual(set(self.root.iterdir()), {path, other})
            self.assertEqual(path.read_bytes(), before)

    def test_valid_but_altered_temporary_is_rejected(self):
        def alter(stream, header, data):
            stream.write(header + bytes(len(data)))
        with patch.object(wav, '_write', side_effect=alter):
            with self.assertRaisesRegex(ValueError, 'temporary WAV SHA-256'):
                wav.write_wav(self.out, self.samples)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_atomically_reject_racing_destination(self):
        link = os.link
        def race(*args, **kwargs):
            self.out.write_bytes(b'competing writer')
            return link(*args, **kwargs)
        with patch.object(wav.os, 'link', side_effect=race):
            with self.assertRaises(FileExistsError):
                wav.write_wav(self.out, self.samples)
        self.assertEqual(self.out.read_bytes(), b'competing writer')
        self.assertEqual(list(self.root.iterdir()), [self.out])

    def test_executor_remains_closed(self):
        self.assertEqual(execute(None, None, None, None, None, None).status, 'ABSTENTION')
