"""Read-only, bounded-memory stereo WAV and FLAC streaming.

The file reader supports 44.1 kHz stereo and validates coverage independently
of acoustic analysis or presentation. Unsupported encodings fail explicitly.
Frame intervals are zero-based and half-open. A complete result certifies only
this read, never acoustic analysis, temporal alignment or adaptive eligibility.

A fixed number of configured block buffers (<= MAX_BLOCK_FRAMES each),
fixed-size hash buffers,
and constant-sized progress/first-failure metadata are retained here. The
consumer must not retain blocks if it needs the same memory bound. Hashing and
metadata checks detect changes but cannot guarantee an immutable input against
an adversary modifying and restoring it during the read.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
from enum import Enum
import hashlib
import math
import os
from pathlib import Path
from stat import S_ISREG
import struct
import sys
from typing import Callable, Iterator

MAX_BLOCK_FRAMES = 65536
FRAME_BYTES = 8
FORMAT = "wav-ieee-float32-le-stereo"
RATE = 44100


@dataclass(frozen=True)
class AudioInfo:
    container: str
    subtype: str
    bits: int
    sample_rate: int
    channels: int
    frames: int
    size_bytes: int
    storage_bits: int
    numeric_type: str = "float64"

    @property
    def frame_bytes(self) -> int:
        return self.storage_bits // 8 * self.channels


class Status(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    INTERRUPTED = "interrupted"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Block:
    index: int
    start: int
    count: int
    sample_rate: int
    data: bytes
    channels: tuple[str, str] = ("L", "R")
    format: str = FORMAT
    continuity: str = "contiguous"

    info: AudioInfo | None = None

    @property
    def end(self) -> int:
        return self.start + self.count

    def frames(self) -> Iterator[tuple[float, float]]:
        """Yield original L/R pairs without changing gain or channel order."""
        if self.info is None or self.info.subtype == "FLOAT":
            return struct.iter_unpack("<ff", self.data)
        if self.info.subtype == "DOUBLE":
            return struct.iter_unpack("<dd", self.data)
        width = self.info.storage_bits // 8
        scale = 1 << (self.info.storage_bits - 1)
        order = sys.byteorder if self.info.container == "FLAC" else "little"

        def sample(offset: int) -> float:
            raw = self.data[offset:offset + width]
            value = raw[0] - 128 if self.info.subtype == "PCM_U8" else int.from_bytes(
                raw, order, signed=True)
            return value / scale

        return ((sample(i), sample(i + width)) for i in range(0, len(self.data), 2 * width))


@dataclass(frozen=True)
class Result:
    status: Status
    expected_frames: int | None
    completed_frames: int
    completed_blocks: int
    affected_block: int | None = None
    affected_start: int | None = None
    affected_end: int | None = None
    reason: str | None = None
    sample_rate: int | None = None
    sha256: str | None = None
    info: AudioInfo | None = None


class ReadFailure(Exception):
    """Failure with immutable diagnostic result; original error is chained."""

    def __init__(self, result: Result):
        super().__init__(result.reason)
        self.result = result


class ReadInterrupted(KeyboardInterrupt):
    """An interrupted read with a diagnostic result and chained interruption."""

    def __init__(self, result: Result):
        super().__init__(result.reason)
        self.result = result


class Continuity:
    """Validate one block at a time; stop permanently at the first anomaly."""

    def __init__(self, expected_frames: int | None, sample_rate: int, *,
                 info: AudioInfo | None = None):
        if (expected_frames is not None and
                (type(expected_frames) is not int or expected_frames <= 0)):
            raise ValueError("expected frames must be positive or unknown")
        if type(sample_rate) is not int or sample_rate <= 0:
            raise ValueError("sample rate must be positive")
        self.info = info
        self.expected = expected_frames
        self.rate = sample_rate
        self.next_frame = 0
        self.next_block = 0
        self.failure: Result | None = None
        self.finished = False
        self.previous_start: int | None = None

    def _result(self, status: Status, reason: str | None = None, *,
                index: int | None = None, start: int | None = None,
                end: int | None = None) -> Result:
        return Result(status, self.expected, self.next_frame, self.next_block,
                      index, start, end, reason, self.rate, info=self.info)

    def accept(self, block: Block) -> None:
        if self.failure or self.finished:
            raise RuntimeError("continuity is already closed")
        reason = None
        if not isinstance(block, Block):
            reason = "invalid block type"
        elif (type(block.index) is not int or type(block.start) is not int or
              type(block.count) is not int or block.index < 0 or block.start < 0 or
              block.count <= 0 or block.count > MAX_BLOCK_FRAMES or
              type(block.data) is not bytes or len(block.data) != block.count * (self.info.frame_bytes if self.info else FRAME_BYTES) or
              block.sample_rate != self.rate or block.channels != ("L", "R") or
              block.info != self.info or block.format != _format(self.info) or block.continuity != "contiguous"):
            reason = "invalid block"
        elif block.index == self.next_block - 1 and block.start == self.previous_start:
            reason = "repeated block"
        elif block.index < self.next_block or (block.start < self.next_frame and
                                                block.start < (self.previous_start or 0)):
            reason = "out-of-order block"
        elif block.start < self.next_frame:
            reason = "overlap"
        elif block.start > self.next_frame:
            reason = "gap"
        elif block.index != self.next_block:
            reason = "skipped block index"
        elif self.expected is not None and block.end > self.expected:
            reason = "block beyond expected end"
        elif any(not math.isfinite(v) for pair in block.frames() for v in pair):
            reason = "non-finite sample"
        if reason:
            index = getattr(block, "index", None)
            start = getattr(block, "start", None)
            count = getattr(block, "count", None)
            end = start + count if type(start) is int and type(count) is int else None
            self.failure = self._result(Status.FAILED, reason, index=index, start=start, end=end)
            raise ReadFailure(self.failure)
        self.previous_start = block.start
        self.next_frame = block.end
        self.next_block += 1

    def finish(self, *, end_verified: bool) -> Result:
        if self.failure:
            return self.failure
        if self.finished:
            raise RuntimeError("continuity is already closed")
        self.finished = True
        if self.expected is None:
            return self._result(Status.UNKNOWN, "expected length unknown", index=self.next_block,
                                start=self.next_frame)
        if self.next_frame != self.expected or not end_verified:
            return self._result(Status.INCOMPLETE, "full coverage or end not verified",
                                index=self.next_block, start=self.next_frame, end=self.expected)
        return self._result(Status.COMPLETE)


def _hash(stream, size: int | None = None) -> str:
    digest = hashlib.sha256()
    while size is None or size:
        chunk = stream.read(65536 if size is None else min(65536, size))
        if not chunk:
            if size:
                raise EOFError("unexpected end while verifying file")
            break
        digest.update(chunk)
        if size is not None:
            size -= len(chunk)
    return digest.hexdigest()


def _inspect_wav(stream, size: int) -> tuple[int, AudioInfo]:
    stream.seek(0)
    header = stream.read(12)
    if len(header) != 12:
        raise ValueError("truncated RIFF header")
    riff, length, wave = struct.unpack("<4sI4s", header)
    if riff != b"RIFF" or wave != b"WAVE" or length + 8 != size:
        raise ValueError("invalid RIFF/WAVE size or signature")
    fmt = data = None
    while stream.tell() < size:
        hdr = stream.read(8)
        if len(hdr) != 8:
            raise ValueError("truncated chunk header")
        kind, length = struct.unpack("<4sI", hdr)
        start = stream.tell()
        if start + length + length % 2 > size:
            raise ValueError("chunk beyond RIFF boundary")
        if kind == b"fmt ":
            if fmt is not None or length < 16:
                raise ValueError("invalid format chunk")
            fmt = struct.unpack("<HHIIHH", stream.read(16))
            valid_bits = fmt[-1]
            if fmt[0] == 0xFFFE:
                if length < 40:
                    raise ValueError("truncated WAVE extensible format")
                extension, valid_bits, mask, guid = struct.unpack("<HHI16s", stream.read(24))
                if (extension < 22 or extension + 18 > length or
                        guid[4:] != bytes.fromhex("00001000800000aa00389b71")):
                    raise ValueError("unsupported WAVE extensible layout")
                if mask != 3:
                    raise ValueError("WAVE extensible channel mask must specify front left and right (0x3)")
                fmt = (int.from_bytes(guid[:4], "little"), *fmt[1:])
        elif kind == b"data":
            if data is not None:
                raise ValueError("multiple data chunks")
            data = start, length
        stream.seek(start + length + length % 2)
    if fmt is None or data is None:
        raise ValueError("missing format or data chunk")
    encoding, channels, rate, byte_rate, align, bits = fmt
    subtype = {8: "PCM_U8", 16: "PCM_16", 24: "PCM_24", 32: "PCM_32"}.get(bits) if encoding == 1 else (
        {32: "FLOAT", 64: "DOUBLE"}.get(bits) if encoding == 3 else None)
    if (subtype is None or not 0 < valid_bits <= bits or
            (encoding == 3 and valid_bits != bits)):
        raise ValueError("unsupported WAV coding or sample depth")
    _validate_layout(rate, channels)
    if align != channels * (bits // 8) or byte_rate != rate * align:
        raise ValueError("invalid WAV frame size or byte rate")
    offset, length = data
    if not length or length % align:
        raise ValueError("empty or incomplete stereo frames")
    return offset, AudioInfo("WAV", subtype, valid_bits, rate, channels,
                             length // align, size, bits)


def _validate_layout(rate: int, channels: int) -> None:
    if rate != RATE or channels != 2:
        raise ValueError("expected 44100 Hz and two channels")


def _format(info: AudioInfo | None) -> str:
    if info is None or (info.container == "WAV" and info.subtype == "FLOAT"):
        return FORMAT
    return f"{info.container.lower()}-{info.subtype.lower()}-stereo"


@contextmanager
def _reader(stream, size: int, wav_only: bool):
    stream.seek(0)
    if wav_only or stream.read(4) != b"fLaC":
        offset, info = _inspect_wav(stream, size)
        stream.seek(offset)
        observed = hashlib.sha256()

        def read(count):
            raw = stream.read(count * info.frame_bytes)
            observed.update(raw)
            return raw

        def verify():
            stream.seek(offset)
            if _hash(stream, info.frames * info.frame_bytes) != observed.hexdigest():
                raise ValueError("audio data changed during reading")

        yield info, read, verify
        return

    # STREAMINFO declares exact depth and frame count; do not infer them
    # from a filename or round the effective bit depth to a decoder subtype.
    header = stream.read(4)
    metadata = stream.read(34)
    if (len(header) != 4 or header[0] & 0x7F or
            int.from_bytes(header[1:], "big") != 34 or len(metadata) != 34):
        raise ValueError("missing or truncated FLAC STREAMINFO")
    packed = int.from_bytes(metadata[10:18], "big")
    rate, channels = packed >> 44, ((packed >> 41) & 7) + 1
    bits, total = ((packed >> 36) & 31) + 1, packed & ((1 << 36) - 1)
    _validate_layout(rate, channels)
    if not total:
        raise ValueError("FLAC requires a known nonzero length")
    # libsndfile 1.2.2 rejects other effective depths despite FLAC allowing them.
    subtype = {8: "PCM_S8", 16: "PCM_16", 24: "PCM_24"}.get(bits)
    if subtype is None:
        raise ValueError(f"unsupported FLAC depth: {bits} bits (supported: 8, 16, 24)")
    info = AudioInfo("FLAC", subtype, bits, rate, channels, total, size, 32)
    try:
        import soundfile
    except ImportError as exc:
        raise ValueError("FLAC requires SoundFile (see mata/requirements.txt)") from exc
    stream.seek(0)
    expected_md5 = metadata[18:34]
    # FLAC defines MD5 over its decoded, interleaved little-endian PCM.
    digest = hashlib.md5(usedforsecurity=False) if any(expected_md5) else None
    with soundfile.SoundFile(stream, mode="r") as decoder:
        if (decoder.format, decoder.subtype, decoder.samplerate, decoder.channels, decoder.frames) != (
                "FLAC", subtype, rate, channels, total):
            raise ValueError("FLAC decoder and STREAMINFO disagree")

        def read(count):
            # libsndfile left-aligns the signed PCM in native int32.
            raw = bytes(decoder.buffer_read(count, dtype="int32"))
            if digest is not None:
                width = bits // 8
                pcm = bytearray(len(raw) // 4 * width)
                for i in range(width):
                    byte = 4 - width + i if sys.byteorder == "little" else width - 1 - i
                    pcm[i::width] = raw[byte::4]
                digest.update(pcm)
            return raw

        def verify():
            if decoder.buffer_read(1, dtype="int32"):
                raise ValueError("unexpected frames after FLAC end")
            if digest is not None and digest.digest() != expected_md5:
                raise ValueError("FLAC decoded PCM checksum mismatch")

        yield info, read, verify


def read_wav(path: str | Path, consume: Callable[[Block], object], *,
             block_frames: int = 4096) -> Result:
    """Read supported WAV only; use read_audio for WAV or FLAC."""
    return _read_audio(path, consume, block_frames, wav_only=True)


@dataclass(frozen=True)
class SyntheticStereo:
    """Immutable interleaved little-endian float32 frames, never a path."""
    source_id: str
    data: bytes

    def __post_init__(self):
        if (type(self.source_id) is not str or not self.source_id.strip()
                or type(self.data) is not bytes or not self.data or len(self.data) % FRAME_BYTES):
            raise ValueError("expected identified complete stereo float32 frames")

    def __str__(self):
        return "synthetic:" + self.source_id

    def read(self, consume, block_frames):
        if type(block_frames) is not int or not 1 <= block_frames <= MAX_BLOCK_FRAMES:
            raise ValueError("invalid synthetic block size")
        frames = len(self.data) // FRAME_BYTES
        info = AudioInfo("MEMORY", "FLOAT", 32, RATE, 2, frames, len(self.data), 32)
        continuity = Continuity(frames, RATE, info=info)
        for index, start in enumerate(range(0, frames, block_frames)):
            end = min(start + block_frames, frames)
            block = Block(index, start, end - start, RATE,
                          self.data[start * FRAME_BYTES:end * FRAME_BYTES],
                          format=_format(info), info=info)
            continuity.accept(block)
            try:
                if consume(block) is False:
                    return continuity.finish(end_verified=False)
            except Exception as exc:
                raise ReadFailure(replace(continuity.finish(end_verified=False),
                                          status=Status.FAILED, reason=str(exc))) from exc
        return replace(continuity.finish(end_verified=True),
                       sha256=hashlib.sha256(self.data).hexdigest())


def read_audio(path: str | Path | SyntheticStereo, consume: Callable[[Block], object], *,
               block_frames: int = 4096) -> Result:
    if type(path) is SyntheticStereo:
        return path.read(consume, block_frames)
    return _read_audio(path, consume, block_frames, wav_only=False)


def _read_audio(path: str | Path, consume: Callable[[Block], object],
                block_frames: int, *, wav_only: bool) -> Result:
    """Read the entire file, invoking consume per block; False cancels the read.

    A cancelled result is diagnostic only. Read, validation, and consumer
    exceptions are chained to ReadFailure (or ReadInterrupted on Ctrl-C).
    The caller must not retain blocks to preserve bounded memory.
    """
    if type(block_frames) is not int or not 0 < block_frames <= MAX_BLOCK_FRAMES:
        raise ValueError("invalid block_frames")
    tracker: Continuity | None = None
    affected: tuple[int, int, int] | None = None
    try:
        with Path(path).open("rb") as stream:
            stat = os.fstat(stream.fileno())
            if not S_ISREG(stat.st_mode):
                raise ValueError("input must be a regular file")
            original_hash = _hash(stream)
            with _reader(stream, stat.st_size, wav_only) as (info, read, verify):
                tracker = Continuity(info.frames, info.sample_rate, info=info)
                while tracker.next_frame < info.frames:
                    count = min(block_frames, info.frames - tracker.next_frame)
                    affected = (tracker.next_block, tracker.next_frame, tracker.next_frame + count)
                    raw = read(count)
                    if len(raw) != count * info.frame_bytes:
                        raise EOFError("truncated data while reading")
                    block = Block(tracker.next_block, tracker.next_frame, count, info.sample_rate,
                                  raw, format=_format(info), info=info)
                    tracker.accept(block)
                    if consume(block) is False:
                        return tracker._result(Status.INCOMPLETE, "consumer stopped read",
                                               index=block.index, start=block.start, end=block.end)
                    affected = None
                verify()
            stream.seek(0)
            if _hash(stream) != original_hash:
                raise ValueError("file changed during reading")
            end_stat = os.fstat(stream.fileno())
            path_stat = os.stat(path)
            if any((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) !=
                   (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
                   for s in (end_stat, path_stat)):
                raise ValueError("file identity or metadata changed")
            result = tracker.finish(end_verified=True)
            return replace(result, sha256=original_hash)
    except KeyboardInterrupt as exc:
        result = (tracker._result(Status.INTERRUPTED, str(exc) or "read interrupted",
                                  index=affected[0] if affected else None,
                                  start=affected[1] if affected else None,
                                  end=affected[2] if affected else None) if tracker else
                  Result(Status.INTERRUPTED, None, 0, 0, reason=str(exc) or "read interrupted"))
        raise ReadInterrupted(result) from exc
    except ReadFailure:
        raise
    except Exception as exc:
        result = (tracker._result(Status.FAILED, f"{type(exc).__name__}: {exc}",
                                  index=affected[0] if affected else None,
                                  start=affected[1] if affected else None,
                                  end=affected[2] if affected else None) if tracker else
                  Result(Status.FAILED, None, 0, 0, reason=f"{type(exc).__name__}: {exc}"))
        raise ReadFailure(result) from exc
