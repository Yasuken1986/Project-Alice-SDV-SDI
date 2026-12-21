"""Read-only acoustic observations (§4.1 MATA V1); no model decisions."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from pathlib import Path

import numpy as np

from .streaming import Block, ReadFailure, ReadInterrupted, Result, Status, read_audio

VERSION = "1"


class State(str, Enum):
    OK = "OK"
    PARTIAL = "PARCIAL"
    UNAVAILABLE = "NO_DISPONIBLE"
    NOT_APPLICABLE = "NO_APLICABLE"
    ERROR = "ERROR"


@dataclass(frozen=True)
class Region:
    name: str
    start: int
    end: int

    def __post_init__(self) -> None:
        if (not self.name.strip() or type(self.start) is not int or type(self.end) is not int
                or not 0 <= self.start < self.end):
            raise ValueError("region needs a name and a nonempty half-open frame interval")


@dataclass(frozen=True)
class Band:
    name: str
    low_hz: float
    high_hz: float

    def __post_init__(self) -> None:
        if not self.name.strip() or not 0 <= self.low_hz < self.high_hz < math.inf:
            raise ValueError("band needs finite increasing nonnegative frequencies")


@dataclass(frozen=True)
class SpectrumConfig:
    window_frames: int
    hop_frames: int
    fft_frames: int
    window: str
    bands: tuple[Band, ...] = ()

    def __post_init__(self) -> None:
        if (any(type(n) is not int for n in (self.window_frames, self.hop_frames, self.fft_frames))
                or not 1 <= self.hop_frames <= self.window_frames <= self.fft_frames
                or self.window not in ("rectangular", "sine")):
            raise ValueError("require 1 <= hop <= window <= FFT and rectangular or sine window")
        if not isinstance(self.bands, tuple) or len({b.name for b in self.bands}) != len(self.bands):
            raise ValueError("bands must be a tuple of uniquely named bands")


@dataclass(frozen=True)
class SpectralGrid:
    config: SpectrumConfig
    sample_rate_hz: int
    step_hz: float
    frequencies_hz: tuple[float, ...]
    region_origin_frame: int
    windows: int
    last_window_frames: int


@dataclass(frozen=True)
class Observation:
    source: str
    sha256: str
    method: str
    version: str
    channel: str
    region: Region
    measured_frames: int
    value: float | tuple[float, ...] | None
    unit: str
    state: State
    reason: str | None = None
    peak_frame: int | None = None
    grid: SpectralGrid | None = None
    band: Band | None = None


@dataclass(frozen=True)
class Progress:
    region: Region
    level_stereo_frames: int
    spectral_frames: int
    spectral_windows: int
    finalized: bool


@dataclass(frozen=True)
class Analysis:
    source: str
    state: State
    read: Result | None
    observations: tuple[Observation, ...]
    progress: tuple[Progress, ...]
    affected_interval: tuple[int, int] | None = None
    reason: str | None = None

    @property
    def complete(self) -> bool:
        return self.state is State.OK


class _RegionObserver:
    def __init__(self, region: Region, fs: int, config: SpectrumConfig):
        self.region, self.fs, self.config = region, fs, config
        self.count = self.used = self.covered = self.windows = self.last = 0
        self.sums = [0.0, 0.0]
        self.energy = [0.0] * 4
        self.cross = 0.0
        self.peak = [0.0, 0.0]
        self.peak_frame = [region.start, region.start]
        self.buffer = np.empty((config.window_frames, 2))
        self.psd = np.zeros((config.fft_frames // 2 + 1, 2))
        self.weights = self._weights(config.window_frames)
        self.finalized = False

    def _weights(self, n: int) -> np.ndarray:
        if self.config.window == "rectangular":
            return np.ones(n)
        return np.sin(np.pi * (np.arange(n) + .5) / n)

    def push(self, frame: int, l: float, r: float) -> None:
        if frame != self.region.start + self.count:
            raise ValueError("discontinuous region")
        for i, x in enumerate((l, r)):
            self.sums[i] += x
            if abs(x) > self.peak[i]:
                self.peak[i], self.peak_frame[i] = abs(x), frame
        for i, value in enumerate((l, r, l / 2 + r / 2, l / 2 - r / 2)):
            self.energy[i] += value * value
        self.cross += l * r
        self.count += 1
        self.buffer[self.used] = l, r
        self.used += 1
        if self.used == self.config.window_frames:
            self._periodogram(self.weights)
            hop = self.config.hop_frames
            self.used -= hop
            if self.used:
                self.buffer[:self.used] = self.buffer[hop:].copy()

    def _periodogram(self, weights: np.ndarray) -> None:
        nfft = self.config.fft_frames
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            coefficients = np.fft.rfft(self.buffer[:self.used] * weights[:, None], n=nfft, axis=0)
            coefficients /= math.sqrt(self.fs * float(weights @ weights))
            power = np.abs(coefficients) ** 2
            power[1:-1 if nfft % 2 == 0 else None] *= 2
            if not np.isfinite(power).all():
                raise FloatingPointError("non-finite periodogram")
            self.psd += (power - self.psd) / (self.windows + 1)
        self.windows += 1
        self.last = self.used
        self.covered = self.count

    def progress(self) -> Progress:
        return Progress(self.region, self.count, self.covered, self.windows, self.finalized)

    def finish(self, source: str, sha256: str) -> list[Observation]:
        if self.count != self.region.end - self.region.start:
            raise ValueError(f"incomplete region: {self.region.name}")
        if self.covered < self.count:
            self._periodogram(self._weights(self.used))
        if not all(math.isfinite(x) for x in (*self.sums, *self.energy, self.cross)):
            raise FloatingPointError(f"unrepresentable level or stereo statistic: {self.region.name}")
        out = []

        def add(method, channel, value, unit, *, reason=None, state=None, **metadata):
            if isinstance(value, float) and not math.isfinite(value):
                raise FloatingPointError(f"unrepresentable {method}: {self.region.name}")
            out.append(Observation(source, sha256, method, VERSION, channel, self.region,
                                   self.count, value, unit,
                                   state or (State.OK if value is not None else State.UNAVAILABLE),
                                   reason, **metadata))

        for i, ch in enumerate(("L", "R", "M", "S")):
            add("energy", ch, self.energy[i], "amplitude²·frame")
            add("rms", ch, math.sqrt(self.energy[i] / self.count), "amplitude")
            if i < 2:
                add("sample_peak", ch, self.peak[i], "amplitude", peak_frame=self.peak_frame[i])
                add("dc", ch, self.sums[i] / self.count, "amplitude")
        l, r, m, s = self.energy

        def contrast(a, b):
            scale = max(a, b)
            return (a / scale - b / scale) / (a / scale + b / scale) if scale else None

        balance = contrast(l, r)
        ms_scale = max(m, s)
        side = (s / ms_scale) / (m / ms_scale + s / ms_scale) if ms_scale else None
        corr = max(-1.0, min(1.0, self.cross / math.sqrt(l) / math.sqrt(r))) if l and r else None
        add("balance", "L/R", balance, "ratio", reason="zero stereo energy" if balance is None else None)
        add("side_fraction", "M/S", side, "ratio", reason="zero M/S energy" if side is None else None)
        add("uncentered_correlation", "L/R", corr, "ratio",
            reason="zero energy in at least one channel" if corr is None else None)

        step = self.fs / self.config.fft_frames
        frequencies = tuple(i * step for i in range(self.psd.shape[0]))
        grid = SpectralGrid(self.config, self.fs, step, frequencies, self.region.start, self.windows, self.last)
        nyquist = self.fs / 2
        for i, ch in enumerate(("L", "R")):
            density = tuple(map(float, self.psd[:, i]))
            add("mean_periodogram", ch, density, "amplitude²/Hz", grid=grid)
            total = math.fsum(p * step for p in density)
            for band in self.config.bands:
                bins = [j for j, f in enumerate(frequencies)
                        if band.low_hz <= f < band.high_hz or f == band.high_hz == nyquist]
                if band.high_hz > nyquist or not bins:
                    why = "band extends beyond Nyquist" if band.high_hz > nyquist else "no bin centers in band"
                    for method, unit in (("band_power", "amplitude²"), ("band_fraction", "ratio")):
                        add(method, ch, None, unit, state=State.NOT_APPLICABLE, reason=why,
                            grid=grid, band=band)
                    continue
                power = math.fsum(density[j] * step for j in bins)
                add("band_power", ch, power, "amplitude²", grid=grid, band=band)
                add("band_fraction", ch, power / total if total else None, "ratio",
                    reason=None if total else "zero spectral power", grid=grid, band=band)
        self.finalized = True
        return out


def analyze(path: str | Path, config: SpectrumConfig, *, regions: tuple[Region, ...] = (),
            block_frames: int = 4096) -> Analysis:
    """Publish observations atomically after required full-song and region coverage."""
    source = str(path)
    if not isinstance(config, SpectrumConfig) or not isinstance(regions, tuple):
        raise ValueError("expected SpectrumConfig and a tuple of regions")
    if len({r.name for r in regions}) != len(regions) or any(r.name == "song" for r in regions):
        raise ValueError("region names must be unique; 'song' is reserved")
    observers: list[_RegionObserver] = []
    read = None
    cursor = 0
    affected = None

    def consume(block: Block) -> None:
        nonlocal cursor, affected
        affected = (block.start, block.end)
        if block.start != cursor or block.continuity != "contiguous" or block.info is None:
            raise ValueError("discontinuous or unidentified observer input")
        if not observers:
            all_regions = (Region("song", 0, block.info.frames), *regions)
            for region in all_regions:
                if region.end > block.info.frames:
                    affected = (max(region.start, block.info.frames), region.end)
                    raise ValueError(f"region outside source: {region.name}")
                observers.append(_RegionObserver(region, block.sample_rate, config))
        for frame, (l, r) in enumerate(block.frames(), block.start):
            for observer in observers:
                if observer.region.start <= frame < observer.region.end:
                    observer.push(frame, l, r)
            cursor += 1
        if cursor != block.end:
            raise ValueError("block frame count disagrees with observer input")
        affected = None

    def failure(state: State, reason: str) -> Analysis:
        interval = affected
        if interval is None and read:
            end = read.affected_end if read.affected_end is not None else read.expected_frames
            start = read.affected_start if read.affected_start is not None else cursor
            if end is not None and start < end:
                interval = (start, end)
        return Analysis(source, state, read, (), tuple(o.progress() for o in observers), interval, reason)

    try:
        read = read_audio(path, consume, block_frames=block_frames)
    except ReadFailure as exc:
        read = exc.result
        return failure(State.ERROR, read.reason or str(exc))
    except ReadInterrupted as exc:
        read = exc.result
        return failure(State.PARTIAL, read.reason or "interrupted")
    if (read.status is not Status.COMPLETE or not read.sha256 or not read.info
            or not observers or cursor != read.info.frames):
        return failure(State.PARTIAL, read.reason or "full-song coverage not established")

    try:
        observations = []
        for observer in observers:
            affected = (observer.region.start, observer.region.end)
            observations.extend(observer.finish(source, read.sha256))
    except (ValueError, ArithmeticError, MemoryError) as exc:
        return failure(State.ERROR, str(exc))
    except KeyboardInterrupt:
        return failure(State.PARTIAL, "interrupted during observation finalization")
    return Analysis(source, State.OK, read, tuple(observations), tuple(o.progress() for o in observers))
