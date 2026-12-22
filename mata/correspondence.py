"""Read-only temporal diagnostics for one Mix and one MVSEP output."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import re
from pathlib import Path
from io import BytesIO
import struct
from tempfile import TemporaryFile
from typing import BinaryIO

from .streaming import Block, ReadFailure, ReadInterrupted, Result, Status, SyntheticStereo, read_audio

_PAIR = struct.Struct("<dd")
METHOD = "rms-pearson-thirds-v4"


class Correspondence(str, Enum):
    VERIFIED = "verified"
    NOT_VERIFIED = "not_verified"
    INSUFFICIENT = "insufficient"


class Provenance(str, Enum):
    SYNTHETIC = "synthetic"
    INDEPENDENT_REFERENCE = "independent_reference"


class Scope(str, Enum):
    SYNTHETIC_TEST = "synthetic_test"
    REFERENCE_VALIDATION = "reference_validation"
    REAL_OUTPUT = "real_output"


@dataclass(frozen=True)
class Calibration:
    """Criteria and claimed provenance; an artifact digest is not authorization."""

    min_correlation: float
    min_peak_gap: float
    provenance: Provenance
    scope: Scope
    artifact_sha256: str

    def __post_init__(self) -> None:
        if (not 0 < self.min_correlation <= 1 or not 0 < self.min_peak_gap <= 2
                or not isinstance(self.provenance, Provenance) or not isinstance(self.scope, Scope)
                or not re.fullmatch(r"[0-9a-f]{64}", self.artifact_sha256)):
            raise ValueError("calibration needs cutoffs, structured provenance and scope, and an artifact SHA-256")
        if self.provenance is Provenance.SYNTHETIC and self.scope is not Scope.SYNTHETIC_TEST:
            raise ValueError("synthetic provenance is restricted to synthetic tests")


@dataclass(frozen=True)
class ZeroLagEvidence:
    start_frame: int
    end_frame: int
    compared_frames: int
    equal: tuple[bool, bool]
    active: tuple[bool, bool]
    envelope_scores: tuple[float | None, float | None]
    consistent: bool
    rms_window_frames: int = 1


# Preserve the name used for partial-tail evidence before guard checks.
TailEvidence = ZeroLagEvidence


@dataclass(frozen=True)
class RegionEvidence:
    channel: str
    start_frame: int
    end_frame: int
    pairs_per_lag: int
    scores: tuple[float | None, ...]
    best_lag_frames: int | None
    peak_gap: float | None
    decisive: bool


@dataclass(frozen=True)
class TemporalEvidence:
    status: Correspondence
    reason: str
    mix_path: str
    output_path: str
    mix: Result | None
    output: Result | None
    window_frames: int
    max_lag_hops: int
    calibration: Calibration | None
    regions: tuple[RegionEvidence, ...] = ()
    tail: TailEvidence | None = None
    synthetic_outcome: Correspondence | None = None
    method: str = METHOD
    sample_exact_verified: bool = False
    guards: tuple[ZeroLagEvidence, ...] = ()

    @property
    def comparison_intervals(self) -> tuple[tuple[int, int], ...]:
        """Mix support for the lag grid and actually compared zero-lag frames."""
        intervals = [(r.start_frame, r.end_frame) for r in self.regions if r.channel == "L"]
        edges = (*self.guards, self.tail) if self.tail is not None else self.guards
        intervals.extend((edge.start_frame, edge.start_frame + edge.compared_frames)
                         for edge in edges if edge.compared_frames)
        return tuple(sorted(intervals))

    @property
    def hop_frames(self) -> int:
        return self.window_frames


class _Envelope:
    """Write one pair of RMS values per window, including a partial tail."""

    def __init__(self, spool: BinaryIO, window: int, edge_spool: BinaryIO | None = None,
                 guard_frames: int = 0):
        self.spool = spool
        self.edge_spool = edge_spool
        self.guard_frames = guard_frames
        self.window = window
        self.frames = self.count = self.windows = 0
        self.peak = [0.0, 0.0]
        self.scale = [0.0, 0.0]
        self.squares = [0.0, 0.0]

    def consume(self, block: Block) -> None:
        if block.start != self.frames or block.continuity != "contiguous":
            raise ValueError("discontinuous RMS input")
        edge_bytes = bytearray()
        tail_start = block.info.frames // self.window * self.window if block.info else block.end
        # Spool prefix guard, suffix guard, then partial tail, in time order.
        guard = _guard_width(tail_start, self.guard_frames)
        for frame, pair in enumerate(block.frames(), block.start):
            if self.edge_spool is not None and (frame < guard or frame >= tail_start - guard):
                edge_bytes.extend(_PAIR.pack(*pair))
            self.count += 1
            for ch, value in enumerate(pair):
                # Scaled sum of squares avoids overflow for finite float64 WAV.
                magnitude = abs(value)
                scale = self.scale[ch]
                if magnitude > scale:
                    self.squares[ch] = 1 + self.squares[ch] * (scale / magnitude) ** 2
                    self.scale[ch] = magnitude
                elif scale:
                    self.squares[ch] += (magnitude / scale) ** 2
            if self.count == self.window:
                self.flush()
        if edge_bytes and self.edge_spool.write(edge_bytes) != len(edge_bytes):
            raise OSError("incomplete edge scratch write")
        self.frames += block.count

    def flush(self) -> None:
        if self.count == 0:
            return
        pair = tuple(self.scale[ch] * math.sqrt(self.squares[ch] / self.count) for ch in range(2))
        if self.spool.write(_PAIR.pack(*pair)) != _PAIR.size:
            raise OSError("incomplete RMS scratch write")
        for ch in range(2):
            self.peak[ch] = max(self.peak[ch], pair[ch])
        self.windows += 1
        self.count = 0
        self.scale = [0.0, 0.0]
        self.squares = [0.0, 0.0]


class _Pearson:
    def __init__(self) -> None:
        self.n = 0
        self.x = self.y = self.xx = self.yy = self.xy = 0.0

    def add(self, x: float, y: float) -> None:
        self.n += 1
        dx, dy = x - self.x, y - self.y
        self.x += dx / self.n
        self.y += dy / self.n
        self.xx += dx * (x - self.x)
        self.yy += dy * (y - self.y)
        self.xy += dx * (y - self.y)

    def score(self) -> float | None:
        if self.n < 3 or self.xx <= 0 or self.yy <= 0:
            return None
        return max(-1.0, min(1.0, self.xy / math.sqrt(self.xx) / math.sqrt(self.yy)))


def _scores(mix: _Envelope, output: _Envelope, start: int, stop: int,
            margin: int, calibration: Calibration | None) -> tuple[RegionEvidence, ...]:
    scores: list[list[float | None]] = [[], []]
    for lag in range(-margin, margin + 1):
        mix.spool.seek(start * _PAIR.size)
        output.spool.seek((start + lag) * _PAIR.size)
        stats = [_Pearson(), _Pearson()]
        for _ in range(start, stop):
            x = _PAIR.unpack(mix.spool.read(_PAIR.size))
            y = _PAIR.unpack(output.spool.read(_PAIR.size))
            for ch in range(2):
                if mix.peak[ch] and output.peak[ch]:
                    stats[ch].add(x[ch] / mix.peak[ch], y[ch] / output.peak[ch])
        for ch in range(2):
            scores[ch].append(stats[ch].score())
    evidence = []
    for channel, channel_scores in zip(("L", "R"), scores):
        ranked = sorted(((score, i - margin) for i, score in enumerate(channel_scores)
                         if score is not None), reverse=True)
        gap = ranked[0][0] - ranked[1][0] if len(ranked) >= 2 else None
        best = ranked[0][1] * mix.window if gap is not None and gap > 0 else None
        decisive = (best is not None and len(ranked) == len(channel_scores)
                    and calibration is not None and ranked[0][0] >= calibration.min_correlation
                    and gap >= calibration.min_peak_gap)
        evidence.append(RegionEvidence(channel, start * mix.window, stop * mix.window,
                                       stop - start, tuple(channel_scores), best, decisive=decisive,
                                       peak_gap=gap))
    return tuple(evidence)


def _guard_width(full_frames: int, requested: int) -> int:
    return requested if full_frames >= 2 * requested else 0


def _compare_zero_lag(mix: BinaryIO, output: BinaryIO, start: int, end: int,
                      *, spool_offset: int, calibration: Calibration | None) -> ZeroLagEvidence:
    """Compare one-frame RMS (absolute magnitude) at matching coordinates."""
    def pairs():
        mix.seek(spool_offset * _PAIR.size)
        output.seek(spool_offset * _PAIR.size)
        for _ in range(start, end):
            x, y = mix.read(_PAIR.size), output.read(_PAIR.size)
            if len(x) != _PAIR.size or len(y) != _PAIR.size:
                break
            yield _PAIR.unpack(x), _PAIR.unpack(y)

    # Scale descriptors by local peaks for numerical conditioning, as in the
    # lag search. This leaves Pearson unchanged and never changes the audio.
    x_peak, y_peak = [0.0, 0.0], [0.0, 0.0]
    for x, y in pairs():
        for ch in range(2):
            x_peak[ch] = max(x_peak[ch], abs(x[ch]))
            y_peak[ch] = max(y_peak[ch], abs(y[ch]))

    equal, active = [True, True], [False, False]
    stats = [_Pearson(), _Pearson()]
    compared = 0
    for x, y in pairs():
        for ch, (left, right) in enumerate(zip(x, y)):
            equal[ch] &= left == right
            active[ch] |= left != 0 and right != 0
            if x_peak[ch] and y_peak[ch]:
                stats[ch].add(abs(left) / x_peak[ch], abs(right) / y_peak[ch])
        compared += 1
    scores = (stats[0].score(), stats[1].score())
    consistent = (compared == end - start and calibration is not None
                  and all(score is not None and score >= calibration.min_correlation
                          for score in scores))
    return ZeroLagEvidence(start, end, compared, tuple(equal), tuple(active), scores, consistent)


def verify_correspondence(mix_path: str | Path, output_path: str | Path, *,
                          window_frames: int, max_lag_hops: int,
                          calibration: Calibration | None = None,
                          block_frames: int = 4096) -> TemporalEvidence:
    """Measure one pair. Without calibration, report evidence but abstain."""
    if type(window_frames) is not int or window_frames < 1:
        raise ValueError("window_frames must be a positive integer")
    if type(max_lag_hops) is not int or max_lag_hops < 1:
        raise ValueError("max_lag_hops must be a positive integer")
    mix = output = None
    tail = None
    guards = ()
    guard_frames = max_lag_hops * window_frames
    criteria = calibration if calibration and calibration.scope is Scope.SYNTHETIC_TEST else None

    def report(status: Correspondence, reason: str,
               regions: tuple[RegionEvidence, ...] = (),
               synthetic: Correspondence | None = None) -> TemporalEvidence:
        return TemporalEvidence(status, reason, str(mix_path), str(output_path), mix, output,
                                window_frames, max_lag_hops, calibration, regions, tail, synthetic, guards=guards)

    try:
        spool = BytesIO if type(mix_path) is type(output_path) is SyntheticStereo else TemporaryFile
        with (spool() as mix_spool, spool() as output_spool,
              spool() as mix_edge, spool() as output_edge):
            envelopes = (_Envelope(mix_spool, window_frames, mix_edge, guard_frames),
                         _Envelope(output_spool, window_frames, output_edge, guard_frames))
            for index, (path, envelope) in enumerate(zip((mix_path, output_path), envelopes)):
                try:
                    result = read_audio(path, envelope.consume, block_frames=block_frames)
                except (ReadFailure, ReadInterrupted) as exc:
                    result = exc.result
                if index == 0:
                    mix = result
                else:
                    output = result
                label = ("Mix", "output")[index]
                if result.status is not Status.COMPLETE or result.info is None:
                    return report(Correspondence.INSUFFICIENT, f"{label}: {result.status.value}: {result.reason or 'missing metadata'}")
                if envelope.frames != result.info.frames or not result.sha256:
                    return report(Correspondence.INSUFFICIENT, f"{label}: measurement coverage incomplete")
                envelope.flush()
                if envelope.windows != (envelope.frames + window_frames - 1) // window_frames:
                    return report(Correspondence.INSUFFICIENT, f"{label}: incomplete RMS windows")

            if (mix.info.sample_rate, mix.info.channels, mix.info.frames) != (
                    output.info.sample_rate, output.info.channels, output.info.frames):
                return report(Correspondence.NOT_VERIFIED, "incompatible geometry")
            total = mix.info.frames // window_frames
            tail_start = total * window_frames
            guard = _guard_width(tail_start, guard_frames)
            if guard:
                guards = (_compare_zero_lag(mix_edge, output_edge, 0, guard, spool_offset=0, calibration=criteria),
                          _compare_zero_lag(mix_edge, output_edge, tail_start - guard,
                                            tail_start, spool_offset=guard, calibration=criteria))
            if tail_start < mix.info.frames:
                tail = _compare_zero_lag(mix_edge, output_edge, tail_start, mix.info.frames,
                                         spool_offset=2 * guard, calibration=criteria)
            margin = max_lag_hops
            usable = total - 2 * margin
            # Two pairs give |r|=1 whenever defined; require at least three
            # in each of the start, middle and end regions.
            if usable < 9:
                return report(Correspondence.INSUFFICIENT, "too few comparable full windows per region")
            bounds = [margin + usable * i // 3 for i in range(4)]
            regions = tuple(e for a, b in zip(bounds, bounds[1:])
                            for e in _scores(*envelopes, a, b, margin, criteria))
            status = Correspondence.INSUFFICIENT
            if criteria is None:
                reason = "no validated and authorized operational calibration"
            elif not all(e.decisive for e in regions):
                reason = "ambiguous or insufficient channel/region evidence"
            elif {e.best_lag_frames for e in regions} != {0}:
                status = Correspondence.NOT_VERIFIED
                reason = "nonzero or inconsistent regional lags in synthetic diagnostic"
            elif not all(edge.consistent for edge in guards):
                reason = "guard windows lack sufficient zero-lag envelope evidence"
            elif tail is not None and not tail.consistent:
                reason = "partial tail lacks consistent active zero-lag evidence"
            else:
                status = Correspondence.VERIFIED
                reason = "zero lag on the RMS grid in synthetic diagnostic only"
            return report(Correspondence.INSUFFICIENT, reason, regions,
                          status if criteria is not None else None)
    except (OSError, struct.error, KeyboardInterrupt) as exc:
        return report(Correspondence.INSUFFICIENT, f"measurement interrupted or failed: {type(exc).__name__}: {exc}")
