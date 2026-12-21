"""Read-only temporal diagnostics for one Mix and one MVSEP output."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from pathlib import Path
import struct
from tempfile import TemporaryFile
from typing import BinaryIO

from .streaming import Block, ReadFailure, ReadInterrupted, Result, Status, read_audio

_PAIR = struct.Struct("<dd")
METHOD = "rms-pearson-thirds-v1"


class Correspondence(str, Enum):
    VERIFIED = "verified"
    NOT_VERIFIED = "not_verified"
    INSUFFICIENT = "insufficient"


@dataclass(frozen=True)
class Calibration:
    """Decision criteria supplied by the caller, with a calibration reference."""

    min_correlation: float
    min_peak_gap: float
    reference: str

    def __post_init__(self) -> None:
        if (not 0 < self.min_correlation <= 1 or not 0 < self.min_peak_gap <= 2
                or not self.reference.strip()):
            raise ValueError("positive correlation and peak gap cutoffs and calibration reference required")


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
    method: str = METHOD
    sample_exact_verified: bool = False

    @property
    def hop_frames(self) -> int:
        return self.window_frames


class _Envelope:
    """Write one pair of RMS values per window, including a partial tail."""

    def __init__(self, spool: BinaryIO, window: int):
        self.spool = spool
        self.window = window
        self.frames = self.count = self.windows = 0
        self.peak = [0.0, 0.0]
        self.scale = [0.0, 0.0]
        self.squares = [0.0, 0.0]

    def consume(self, block: Block) -> None:
        if block.start != self.frames or block.continuity != "contiguous":
            raise ValueError("discontinuous RMS input")
        for pair in block.frames():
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

    def report(status: Correspondence, reason: str,
               regions: tuple[RegionEvidence, ...] = ()) -> TemporalEvidence:
        return TemporalEvidence(status, reason, str(mix_path), str(output_path), mix, output,
                                window_frames, max_lag_hops, calibration, regions)

    try:
        with TemporaryFile() as mix_spool, TemporaryFile() as output_spool:
            envelopes = (_Envelope(mix_spool, window_frames), _Envelope(output_spool, window_frames))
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
            margin = max_lag_hops
            usable = total - 2 * margin
            # Two pairs give |r|=1 whenever defined; require at least three
            # in each of the start, middle and end regions.
            if usable < 9:
                return report(Correspondence.INSUFFICIENT, "too few comparable full windows per region")
            bounds = [margin + usable * i // 3 for i in range(4)]
            regions = tuple(e for a, b in zip(bounds, bounds[1:])
                            for e in _scores(*envelopes, a, b, margin, calibration))
            if calibration is None:
                return report(Correspondence.INSUFFICIENT, "no calibrated decision criteria", regions)
            if not all(e.decisive for e in regions):
                return report(Correspondence.INSUFFICIENT, "ambiguous or insufficient channel/region evidence", regions)
            lags = {e.best_lag_frames for e in regions}
            if lags != {0}:
                return report(Correspondence.NOT_VERIFIED, "nonzero or inconsistent regional lags", regions)
            return report(Correspondence.VERIFIED, "zero lag on the RMS grid only", regions)
    except (OSError, struct.error, KeyboardInterrupt) as exc:
        return report(Correspondence.INSUFFICIENT, f"measurement interrupted or failed: {type(exc).__name__}: {exc}")
