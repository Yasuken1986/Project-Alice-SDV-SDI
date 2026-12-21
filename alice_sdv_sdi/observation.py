"""Read-only observations of caller-supplied L/R frames.

No reader, model, resampler, or output-audio writer is provided here. Callers
must supply the frames from the identified source and their time reference.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Iterable, Protocol


class EvidenceStatus(str, Enum):
    OBSERVED = "observed"
    INCOMPLETE = "incomplete"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Source:
    song_id: str
    source_id: str
    file_path: str
    file_sha256: str
    provenance: str
    reference: str
    sample_rate: int
    candidate_id: str | None = None
    branch: str | None = None
    semantics: str | None = None
    semantic_status: str = "unknown"
    model_id: str | None = None
    checkpoint: str | None = None
    component: str | None = None
    configuration: str | None = None

    def __post_init__(self):
        if not all((self.song_id, self.source_id, self.file_path, self.file_sha256,
                    self.provenance, self.reference)) or self.sample_rate <= 0:
            raise ValueError("song, source, file, digest, provenance and reference are required")
        if self.semantic_status not in {"confirmed", "declared", "unknown"}:
            raise ValueError("invalid semantic status")


@dataclass(frozen=True)
class Region:
    start: int
    end: int

    def __post_init__(self):
        if isinstance(self.start, bool) or isinstance(self.end, bool) or self.start < 0 or self.end <= self.start:
            raise ValueError("region must be a non-empty, non-negative frame interval")


@dataclass(frozen=True)
class Observation:
    source: Source
    region: Region
    channel: str
    feature: str
    value: float | None
    units: str
    method: str
    version: str
    configuration: str
    status: EvidenceStatus
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        if self.channel not in {"L", "R"} or not all((self.feature, self.units, self.method,
                                                       self.version, self.configuration)):
            raise ValueError("channel, feature, units, method and configuration are required")
        if self.value is not None and not math.isfinite(self.value):
            raise ValueError("non-finite observation")
        if self.status == EvidenceStatus.OBSERVED and self.value is None:
            raise ValueError("observed evidence must have a value")


class Observer(Protocol):
    """Extension point for future features; implementations must remain read-only."""

    def observe(self, source: Source, frames: Iterable[tuple[float, float]], *,
                region: Region) -> tuple[Observation, ...]: ...


@dataclass(frozen=True)
class StereoEnergyObserver:
    """Mean squared sample value and peak magnitude per channel, no gain changes."""

    configuration: str
    version: str = "1"

    def observe(self, source: Source, frames: Iterable[tuple[float, float]], *,
                region: Region) -> tuple[Observation, ...]:
        if not self.configuration or not self.version:
            raise ValueError("configuration and version required")
        # The iterable starts at region.start. A short source yields explicitly
        # incomplete evidence; samples after region.end are not consumed.
        sums = [0.0, 0.0]
        peaks = [0.0, 0.0]
        count = 0
        iterator = iter(frames)
        for _ in range(region.end - region.start):
            try:
                left, right = next(iterator)
            except StopIteration:
                break
            if not math.isfinite(left) or not math.isfinite(right):
                raise ValueError("non-finite sample")
            for index, value in enumerate((left, right)):
                sums[index] += value * value
                peaks[index] = max(peaks[index], abs(value))
                if not math.isfinite(sums[index]):
                    raise ValueError("energy overflow")
            count += 1
        complete = count == region.end - region.start
        status = EvidenceStatus.OBSERVED if complete else EvidenceStatus.INCOMPLETE
        limits = () if complete else ("insufficient frames for requested interval",)
        # Values from truncated intervals must not be interpreted as covering
        # the entire region. Their actual extent is preserved when non-empty.
        actual = Region(region.start, region.start + count) if count else region
        result = []
        for index, channel in enumerate(("L", "R")):
            for feature, value, units in (
                ("mean_square", sums[index] / count if count else None, "sample_squared"),
                ("peak_magnitude", peaks[index] if count else None, "sample"),
            ):
                result.append(Observation(source, actual, channel, feature, value, units,
                                          "stereo_energy", self.version, self.configuration,
                                          status, limits))
        return tuple(result)


def observe_wav(source: Source, observer: Observer, *, region: Region) -> tuple[Observation, ...]:
    """Read the exact WAV referenced by source without modifying its samples.

    The current phase-1 reader admits IEEE float32 stereo at 44.1 kHz only.
    Its temporal reference is declared by the caller; alignment is not checked.
    """
    from pathlib import Path
    import struct
    from .audio import inspect_wav, sha256

    path = Path(source.file_path)
    if sha256(path) != source.file_sha256:
        raise ValueError("source hash mismatch")
    info = inspect_wav(path)
    if source.sample_rate != info.sample_rate:
        raise ValueError("declared sample rate does not match source")
    with path.open("rb") as stream:
        stream.seek(info.data_offset + min(region.start, info.frames) * 8)

        def frames():
            remaining = max(0, min(info.frames, region.end) - region.start)
            for _ in range(remaining):
                data = stream.read(8)
                if len(data) != 8:
                    raise ValueError("truncated frame")
                yield struct.unpack("<ff", data)

        observations = observer.observe(source, frames(), region=region)
    if sha256(path) != source.file_sha256:
        raise ValueError("source changed during observation")
    if any(observation.source != source for observation in observations):
        raise ValueError("observer returned evidence for a different source")
    return observations
