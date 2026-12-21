"""Observation, comparison and human listening coverage; no quality scoring."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import json
from typing import Iterable

from .observation import EvidenceStatus, Observation, Region, Source


@dataclass(frozen=True)
class Requirement:
    region: Region
    channel: str
    feature: str

    def __post_init__(self):
        if self.channel not in {"L", "R"} or not self.feature:
            raise ValueError("a specific L/R channel and feature are required")


@dataclass(frozen=True)
class Coverage:
    source: Source
    observations: tuple[Observation, ...]
    observed: tuple[Requirement, ...]
    missing: tuple[Requirement, ...]
    unknown: tuple[Requirement, ...]
    complete: bool


def _gaps(region: Region, intervals: Iterable[Region]) -> tuple[Region, ...]:
    start = region.start
    missing = []
    for span in sorted(intervals, key=lambda item: (item.start, item.end)):
        if span.end <= start or span.start >= region.end:
            continue
        if span.start > start:
            missing.append(Region(start, min(span.start, region.end)))
        start = max(start, min(span.end, region.end))
        if start >= region.end:
            break
    if start < region.end:
        missing.append(Region(start, region.end))
    return tuple(missing)


def observation_coverage(source: Source, requirements: tuple[Requirement, ...],
                         observations: tuple[Observation, ...]) -> Coverage:
    """Evaluate caller-specified regions/features; missing is never signal absence."""
    if not requirements:
        raise ValueError("explicit requirements are required; no default thresholds")
    if any(o.source != source for o in observations):
        raise ValueError("observations must refer to the requested source")
    observed, missing, unknown = [], [], []
    for req in requirements:
        matched = [o for o in observations if o.channel == req.channel and o.feature == req.feature]
        intervals = [o.region for o in matched if o.status == EvidenceStatus.OBSERVED]
        for o in matched:
            left, right = max(o.region.start, req.region.start), min(o.region.end, req.region.end)
            if left < right:
                item = Requirement(Region(left, right), req.channel, req.feature)
                (observed if o.status == EvidenceStatus.OBSERVED else unknown).append(item)
        for gap in _gaps(req.region, intervals):
            missing.append(Requirement(gap, req.channel, req.feature))
    return Coverage(source, observations, tuple(observed), tuple(missing), tuple(unknown), not missing and not unknown)


@dataclass(frozen=True)
class Comparison:
    comparable: bool
    coverages: tuple[Coverage, ...]
    reasons: tuple[str, ...]


def compare_coverage(requirements: tuple[Requirement, ...],
                     evidence: tuple[tuple[Source, tuple[Observation, ...]], ...]) -> Comparison:
    """Compare declared measurement coverage; never rank candidate quality."""
    if len(evidence) < 2 or len({source.source_id for source, _ in evidence}) != len(evidence):
        raise ValueError("two or more distinct sources are required")
    coverages = tuple(observation_coverage(source, requirements, obs) for source, obs in evidence)
    sources = [source for source, _ in evidence]
    reasons = []
    if not all(c.complete for c in coverages):
        reasons.append("required observations missing or incomplete")
    if (len({s.song_id for s in sources}) != 1 or len({s.reference for s in sources}) != 1
            or len({s.sample_rate for s in sources}) != 1 or len({s.branch for s in sources}) != 1):
        reasons.append("song, temporal reference, sample rate or branch differ")
    if (any(not s.candidate_id or not s.model_id or not s.checkpoint or not s.component
            or not s.configuration or s.semantic_status != "confirmed" or not s.semantics
            for s in sources) or len({s.semantics for s in sources}) != 1):
        reasons.append("candidate identity or confirmed comparable semantics missing")
    # Methods, units and analysis configuration must match for each requirement.
    for req in requirements:
        signatures = []
        for source, observations in evidence:
            matches = {(o.method, o.version, o.configuration, o.units) for o in observations
                       if o.source == source and o.channel == req.channel and o.feature == req.feature
                       and o.status == EvidenceStatus.OBSERVED
                       and o.region.start < req.region.end and o.region.end > req.region.start}
            signatures.append(matches)
        if not signatures[0] or any(sig != signatures[0] for sig in signatures[1:]) or len(signatures[0]) != 1:
            reasons.append(f"measurement configuration differs or is ambiguous: {req.channel}/{req.feature}")
    return Comparison(not reasons, coverages, tuple(reasons))


class ReviewState(str, Enum):
    PENDING = "pending"
    COMPLETE = "complete"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True)
class ListeningReview:
    """A human-entered record; no part of this class performs listening."""

    reviewer: str
    song_id: str
    branch: str
    reference: str
    candidates: tuple[tuple[str, str], ...]  # candidate ID, file SHA-256
    passages: tuple[Region, ...]
    priorities: tuple[str, ...]
    result: str
    notes: str
    state: ReviewState
    protected_preserved: bool | None = None

    def __post_init__(self):
        if not self.reviewer or not self.song_id or not self.branch or not self.reference:
            raise ValueError("review identity and scope required")
        if not self.candidates or any(not cid or not digest for cid, digest in self.candidates):
            raise ValueError("reviewed candidate identities and hashes required")
        if not self.passages or not self.priorities:
            raise ValueError("listened regions and perceptual priorities required")

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
