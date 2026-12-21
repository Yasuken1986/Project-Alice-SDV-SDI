"""Controlled stereo WAV transport; independent of execution and authorization."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import io
import math
import os
from pathlib import Path
import re
import secrets
import stat
import struct

from mata.streaming import Block, _inspect_wav

RATE = 44100
FRAME_BYTES = 8
MAX_WAV_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class WavAudio:
    """Verified snapshot, with interleaved little-endian float32 samples."""
    data: bytes
    frames: int
    sha256: str
    source_encoding: str

    @property
    def duration_seconds(self) -> float:
        return self.frames / RATE


@dataclass(frozen=True)
class WrittenWav:
    frames: int
    sha256: str


@contextmanager
def _directory(path):
    # Open each component relative to a pinned descriptor. Never follow symlinks.
    absolute = path.absolute()
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(absolute.anchor, flags)
    try:
        for name in absolute.parts[1:]:
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def _path(value):
    path = Path(value)
    if path.suffix.lower() != '.wav' or '..' in path.parts:
        raise ValueError('expected a .wav path without parent traversal')
    return path


def _check_geometry(expected_frames):
    if expected_frames is not None and (type(expected_frames) is not int or expected_frames < 1):
        raise ValueError('expected_frames must be a positive integer')


def _snapshot(fd):
    before = os.fstat(fd)
    if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_WAV_BYTES:
        raise ValueError('expected a nonempty regular file within WAV size limit')
    with os.fdopen(os.dup(fd), 'rb') as stream:
        stream.seek(0)
        raw = stream.read(before.st_size + 1)
    after = os.fstat(fd)
    if (len(raw) != before.st_size
            or (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
        raise ValueError('WAV changed during read')
    return raw


def _finite(data):
    if any(not (math.isfinite(l) and math.isfinite(r)) for l, r in struct.iter_unpack('<ff', data)):
        raise ValueError('nonfinite float32 sample')


def _decode(raw, expected_frames):
    offset, info = _inspect_wav(io.BytesIO(raw), len(raw))
    if info.frames * FRAME_BYTES > MAX_WAV_BYTES:
        raise ValueError('float32 representation exceeds size limit')
    if expected_frames is not None and expected_frames != info.frames:
        raise ValueError('unexpected WAV frame count')
    data = raw[offset:offset + info.frames * info.frame_bytes]
    if info.subtype != 'FLOAT':
        if info.subtype not in ('PCM_U8', 'PCM_16', 'PCM_24', 'PCM_32') or info.bits != info.storage_bits:
            raise ValueError('expected IEEE float32 or full-width integer PCM')
        block = Block(0, 0, info.frames, RATE, data, info=info)
        converted = bytearray(info.frames * FRAME_BYTES)
        for i, pair in enumerate(block.frames()):
            struct.pack_into('<ff', converted, i * FRAME_BYTES, *pair)
        data = bytes(converted)
    _finite(data)
    return data, info


def read_wav(path, *, expected_sha256=None, expected_frames=None) -> WavAudio:
    """Validate everything before returning samples; hash the original file bytes."""
    path = _path(path)
    _check_geometry(expected_frames)
    if expected_sha256 is not None and (type(expected_sha256) is not str
                                      or not re.fullmatch(r'[0-9a-f]{64}', expected_sha256)):
        raise ValueError('expected_sha256 must be a lowercase SHA-256 digest')
    with _directory(path.parent) as directory:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            raw = _snapshot(fd)
        finally:
            os.close(fd)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError('WAV SHA-256 mismatch')
    data, info = _decode(raw, expected_frames)
    return WavAudio(data, info.frames, digest, info.subtype)


def _header(size):
    return (struct.pack('<4sI4s4sIHHIIHHH', b'RIFF', size + 50, b'WAVE', b'fmt ', 18,
                        3, 2, RATE, RATE * FRAME_BYTES, FRAME_BYTES, 32, 0)
            + struct.pack('<4sII4sI', b'fact', 4, size // FRAME_BYTES, b'data', size))


def _write(stream, header, data):
    for part in (header, data):
        if stream.write(part) != len(part):
            raise OSError('short WAV write')
    stream.flush()
    os.fsync(stream.fileno())


def write_wav(path, data: bytes, *, expected_frames=None) -> WrittenWav:
    """Publish a verified float32 WAV atomically, without replacing any entry."""
    path = _path(path)
    _check_geometry(expected_frames)
    if (type(data) is not bytes or not data or len(data) % FRAME_BYTES
            or len(data) + 58 > MAX_WAV_BYTES):
        raise ValueError('expected complete interleaved stereo float32 frames within WAV size limit')
    frames = len(data) // FRAME_BYTES
    if expected_frames is not None and expected_frames != frames:
        raise ValueError('unexpected output frame count')
    _finite(data)
    header = _header(len(data))
    digest = hashlib.sha256(header)
    digest.update(data)
    expected = digest.hexdigest()
    with _directory(path.parent) as directory:
        # The link also enforces no replacement if another writer wins after this check.
        try:
            os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError(f'WAV destination exists: {path}')
        temp = '.alice-wav-' + secrets.token_hex(16)
        fd = os.open(temp, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        try:
            try:
                with os.fdopen(fd, 'w+b', closefd=False) as stream:
                    _write(stream, header, data)
                raw = _snapshot(fd)
                _decode(raw, frames)
                if hashlib.sha256(raw).hexdigest() != expected:
                    raise ValueError('temporary WAV SHA-256 mismatch')
            finally:
                os.close(fd)
            os.link(temp, path.name, src_dir_fd=directory, dst_dir_fd=directory,
                    follow_symlinks=False)
        except BaseException as error:
            try:
                os.unlink(temp, dir_fd=directory)
            except BaseException as cleanup:
                raise error from cleanup
            raise
        else:
            os.unlink(temp, dir_fd=directory)
    return WrittenWav(frames, expected)
