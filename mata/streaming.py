"""Read-only, bounded-memory stereo WAV streaming and fail-closed coverage.

This module supports RIFF/WAVE IEEE float32 stereo at its native sample rate.
The input format is intentionally limited; unsupported formats fail explicitly.
Frame intervals are zero-based and half-open. A complete result certifies only
this read, never acoustic analysis, temporal alignment or adaptive eligibility.

At most one configured block (<= MAX_BLOCK_FRAMES), fixed-size hash buffers,
and constant-sized progress/first-failure metadata are retained here. The
consumer must not retain blocks if it needs the same memory bound. Hashing and
metadata checks detect changes but cannot guarantee an immutable input against
an adversary modifying and restoring it during the read.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import math
import os
from pathlib import Path
import struct
from typing import Callable, Iterator

MAX_BLOCK_FRAMES = 65536
FRAME_BYTES = 8
FORMAT = "wav-ieee-float32-le-stereo"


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

    @property
    def end(self) -> int:
        return self.start + self.count

    def frames(self) -> Iterator[tuple[float, float]]:
        """Yield original L/R pairs without changing gain or channel order."""
        return struct.iter_unpack("<ff", self.data)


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

    def __init__(self, expected_frames: int | None, sample_rate: int):
        if (expected_frames is not None and
                (type(expected_frames) is not int or expected_frames <= 0)):
            raise ValueError("expected frames must be positive or unknown")
        if type(sample_rate) is not int or sample_rate <= 0:
            raise ValueError("sample rate must be positive")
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
                      index, start, end, reason, self.rate)

    def accept(self, block: Block) -> None:
        if self.failure or self.finished:
            raise RuntimeError("continuity is already closed")
        reason = None
        if not isinstance(block, Block):
            reason = "invalid block type"
        elif (type(block.index) is not int or type(block.start) is not int or
              type(block.count) is not int or block.index < 0 or block.start < 0 or
              block.count <= 0 or block.count > MAX_BLOCK_FRAMES or
              type(block.data) is not bytes or len(block.data) != block.count * FRAME_BYTES or
              block.sample_rate != self.rate or block.channels != ("L", "R") or
              block.format != FORMAT or block.continuity != "contiguous"):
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


def _inspect(stream, size: int) -> tuple[int, int, int]:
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
        elif kind == b"data":
            if data is not None:
                raise ValueError("multiple data chunks")
            data = start, length
        stream.seek(start + length + length % 2)
    if fmt is None or data is None:
        raise ValueError("missing format or data chunk")
    encoding, channels, rate, byte_rate, align, bits = fmt
    if (encoding != 3 or channels != 2 or rate <= 0 or bits != 32 or
            align != FRAME_BYTES or byte_rate != rate * FRAME_BYTES):
        raise ValueError("unsupported WAV: expected stereo IEEE float32")
    offset, length = data
    if not length or length % FRAME_BYTES:
        raise ValueError("empty or incomplete stereo frames")
    return offset, length // FRAME_BYTES, rate


def read_wav(path: str | Path, consume: Callable[[Block], object], *,
             block_frames: int = 4096) -> Result:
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
            if not os.path.isfile(path):
                raise ValueError("input must be a regular file")
            offset, expected, rate = _inspect(stream, stat.st_size)
            tracker = Continuity(expected, rate)
            stream.seek(0)
            original_hash = _hash(stream)
            stream.seek(offset)
            observed_hash = hashlib.sha256()
            while tracker.next_frame < expected:
                count = min(block_frames, expected - tracker.next_frame)
                affected = (tracker.next_block, tracker.next_frame, tracker.next_frame + count)
                raw = stream.read(count * FRAME_BYTES)
                if len(raw) != count * FRAME_BYTES:
                    raise EOFError("truncated data while reading")
                block = Block(tracker.next_block, tracker.next_frame, count, rate, raw)
                tracker.accept(block)
                observed_hash.update(raw)
                if consume(block) is False:
                    return tracker._result(Status.INCOMPLETE, "consumer stopped read",
                                           index=block.index, start=block.start, end=block.end)
                affected = None
            stream.seek(offset)
            if _hash(stream, expected * FRAME_BYTES) != observed_hash.hexdigest():
                raise ValueError("audio data changed during reading")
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
            return Result(**{**result.__dict__, "sha256": original_hash})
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
