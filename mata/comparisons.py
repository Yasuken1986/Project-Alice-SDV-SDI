"""Compare complete MATA observations; never read or modify audio."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
import re

from .correspondence import Correspondence, Provenance, Scope, TemporalEvidence
from .observers import Analysis, Observation, State
from .streaming import Status


class ComparisonState(str, Enum):
    COMPARABLE = "COMPARABLE"
    NO_COMPARABLE = "NO_COMPARABLE"
    ABSTAINED = "ABSTAINED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class SourceContext:
    """Caller-declared source identity and confirmed output semantics."""

    source_id: str
    song_id: str
    role: str  # mix or candidate
    semantics: str
    semantics_confirmed: bool
    branch: str | None = None
    model: str | None = None
    checkpoint: str | None = None
    configuration: str | None = None


@dataclass(frozen=True)
class Input:
    context: SourceContext
    analysis: Analysis
    observation: Observation
    temporal: TemporalEvidence | None = None


@dataclass(frozen=True)
class Comparison:
    state: ComparisonState
    reason: str
    left: Input
    right: Input
    operation: str
    delta: float | tuple[float, ...] | None = None
    ratio: float | tuple[float, ...] | None = None
    ratio_reason: str | None = None
    limits: tuple[str, ...] = ()


# These definitions belong to the MATA M3 version 1 contract. Unknown methods
# and representations must be registered explicitly in a future version.
_METRICS = {
    "energy": ("amplitude²·frame", {"L", "R", "M", "S"}, True),
    "rms": ("amplitude", {"L", "R", "M", "S"}, True),
    "sample_peak": ("amplitude", {"L", "R"}, True),
    "dc": ("amplitude", {"L", "R"}, False),
    "balance": ("ratio", {"L/R"}, False),
    "side_fraction": ("ratio", {"M/S"}, True),
    "uncentered_correlation": ("ratio", {"L/R"}, False),
    "mean_periodogram": ("amplitude²/Hz", {"L", "R"}, True),
    "band_power": ("amplitude²", {"L", "R"}, True),
    "band_fraction": ("ratio", {"L", "R"}, True),
}
_SPECTRAL = {"mean_periodogram", "band_power", "band_fraction"}
_BANDED = {"band_power", "band_fraction"}


def _source_issue(item: Input) -> str | None:
    c, a, o = item.context, item.analysis, item.observation
    if (not c.source_id.strip() or not c.song_id.strip() or c.role not in {"mix", "candidate"}
            or not c.semantics.strip() or c.semantics_confirmed is not True):
        return "source identity, provenance or confirmed semantics missing"
    if c.role == "candidate" and not all((c.branch, c.model, c.checkpoint, c.configuration)):
        return "candidate branch, model, checkpoint or configuration missing"
    if (a.state is not State.OK or a.read is None or a.read.status is not Status.COMPLETE
            or a.read.info is None or not a.read.sha256 or not a.source):
        return "source analysis or whole-song read is incomplete"
    r = a.read
    if (not re.fullmatch(r"[0-9a-f]{64}", r.sha256) or r.expected_frames != r.info.frames
            or r.completed_frames != r.info.frames or r.info.sample_rate <= 0 or r.info.channels != 2
            or o.source != a.source or o.sha256 != r.sha256):
        return "file identity or whole-song coverage inconsistent"
    if sum(x == o for x in a.observations) != 1:
        return "observation is missing or ambiguous in analysis"
    song = [p for p in a.progress if p.region.name == "song" and p.region.start == 0
            and p.region.end == r.info.frames]
    region = [p for p in a.progress if p.region == o.region]
    if (len(song) != 1 or len(region) != 1
            or any(not p.finalized or p.level_stereo_frames != p.region.end - p.region.start
                   or p.spectral_frames != p.region.end - p.region.start or p.spectral_windows < 1
                   for p in (song[0], region[0]))
            or o.region.end > r.info.frames or o.measured_frames != o.region.end - o.region.start):
        return "measurement coverage is missing or incomplete"
    return None


def _valid_value(o: Observation) -> bool:
    value = o.value
    if o.method == "mean_periodogram":
        return (isinstance(value, tuple) and o.grid is not None
                and len(value) == len(o.grid.frequencies_hz) and bool(value)
                and all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in value))
    return type(value) in (int, float) and math.isfinite(value)


def _covered(intervals: tuple[tuple[int, int], ...], start: int, end: int) -> bool:
    cursor = start
    for left, right in sorted(intervals):
        if right <= cursor:
            continue
        if left > cursor:
            return False
        cursor = max(cursor, right)
        if cursor >= end:
            return True
    return False


def _temporal_issue(item: Input, reference: Input) -> str | None:
    t = item.temporal
    if t is None:
        return "temporal evidence missing"
    # M2 deliberately does not issue operational VERIFIED at this revision.
    # Never promote synthetic_outcome or a declared reference to verification.
    if t.status is not Correspondence.VERIFIED or t.synthetic_outcome is not None:
        return "temporal correspondence is not operationally verified"
    if (t.method != "rms-pearson-thirds-v4" or len(t.regions) != 6
            or any(sum(r.channel == ch for r in t.regions) != 3 for ch in ("L", "R"))
            or not all(r.decisive and r.best_lag_frames == 0 and r.start_frame < r.end_frame
                       for r in t.regions)
            or len(t.guards) != 2
            or not all(g.consistent and g.compared_frames == g.end_frame - g.start_frame > 0
                       for g in t.guards)
            or (t.tail is not None and not (t.tail.consistent and
                                             t.tail.compared_frames == t.tail.end_frame - t.tail.start_frame > 0))):
        return "temporal method or supporting evidence is insufficient"
    if (t.calibration is None or t.calibration.provenance is not Provenance.INDEPENDENT_REFERENCE
            or t.calibration.scope is not Scope.REAL_OUTPUT):
        return "temporal calibration is not appropriate for real outputs"
    if (t.mix is None or t.output is None or t.mix.status is not Status.COMPLETE
            or t.output.status is not Status.COMPLETE or t.mix.info is None or t.output.info is None
            or t.mix_path != reference.analysis.source or t.output_path != item.analysis.source
            or t.mix.sha256 != reference.analysis.read.sha256
            or t.output.sha256 != item.analysis.read.sha256
            or t.mix.info != reference.analysis.read.info or t.output.info != item.analysis.read.info):
        return "temporal evidence does not bind the same files and geometry"
    start, end = item.observation.region.start, item.observation.region.end
    edge_intervals = tuple((e.start_frame, e.end_frame) for e in (*t.guards, *((t.tail,) if t.tail else ())))
    for channel in ("L", "R"):
        intervals = tuple((r.start_frame, r.end_frame) for r in t.regions if r.channel == channel)
        if not _covered(intervals + edge_intervals, start, end):
            return "temporal evidence does not cover both channels of the requested interval"
    return None


def compare(left: Input, right: Input, *, reference: Input) -> Comparison:
    """Compare right minus left in a common reference; no signal subtraction.

    `reference` identifies the Mix, including a complete analysis and a valid
    observation. Candidate evidence must be tied to this same Mix. Inputs are
    trusted as records from their producers; source semantics are declarations.
    """
    def result(state: ComparisonState, reason: str, **kwargs) -> Comparison:
        return Comparison(state, reason, left, right, "right_minus_left", **kwargs)

    for item in (left, right, reference):
        issue = _source_issue(item)
        if issue:
            return result(ComparisonState.ABSTAINED, issue)
    if reference.context.role != "mix":
        return result(ComparisonState.ABSTAINED, "a Mix reference is required")
    if any(x.context.song_id != reference.context.song_id for x in (left, right)):
        return result(ComparisonState.NO_COMPARABLE, "song identities differ")
    if left.context.source_id == right.context.source_id and left.analysis.source != right.analysis.source:
        return result(ComparisonState.ABSTAINED, "source ID refers to multiple files")
    for item in (left, right):
        if item.context.role == "mix" and (item.context.source_id != reference.context.source_id
                                           or item.analysis.source != reference.analysis.source
                                           or item.analysis.read.sha256 != reference.analysis.read.sha256):
            return result(ComparisonState.ABSTAINED, "Mix does not match reference")
    if left.context.role == right.context.role == "candidate":
        if (left.context.branch != right.context.branch or
                left.context.semantics != right.context.semantics):
            return result(ComparisonState.NO_COMPARABLE, "candidate branches or output semantics differ")
    lo, ro = left.observation, right.observation
    if lo.state is not State.OK or ro.state is not State.OK:
        return result(ComparisonState.ABSTAINED, "observation is unavailable or incomplete")
    if lo.method != ro.method or lo.version != ro.version:
        return result(ComparisonState.NO_COMPARABLE, "measurement semantics or version differ")
    definition = _METRICS.get(lo.method)
    if definition is None or lo.version != "1":
        return result(ComparisonState.ABSTAINED, "measurement method or version not recognized")
    unit, channels, nonnegative = definition
    if lo.unit != ro.unit or lo.unit != unit:
        return result(ComparisonState.NO_COMPARABLE, "units or scale differ")
    if lo.channel != ro.channel or lo.channel not in channels:
        return result(ComparisonState.NO_COMPARABLE, "channel or representation differs")
    if (lo.region.start, lo.region.end) != (ro.region.start, ro.region.end):
        return result(ComparisonState.NO_COMPARABLE, "temporal regions differ")
    if (left.analysis.read.info.sample_rate, left.analysis.read.info.frames) != (
            right.analysis.read.info.sample_rate, right.analysis.read.info.frames):
        return result(ComparisonState.NO_COMPARABLE, "sample rate or duration differs")
    if lo.method in _SPECTRAL:
        if lo.grid is None or ro.grid is None:
            return result(ComparisonState.ABSTAINED, "spectral configuration missing")
        if lo.grid != ro.grid or lo.band != ro.band:
            return result(ComparisonState.NO_COMPARABLE, "spectral configuration or band differs")
        if ((lo.method in _BANDED) != (lo.band is not None)
                or lo.grid.sample_rate_hz != left.analysis.read.info.sample_rate
                or lo.grid.region_origin_frame != lo.region.start):
            return result(ComparisonState.ABSTAINED, "spectral configuration inconsistent")
    elif lo.grid is not None or ro.grid is not None or lo.band is not None or ro.band is not None:
        return result(ComparisonState.ABSTAINED, "unexpected measurement configuration")
    if not _valid_value(lo) or not _valid_value(ro):
        return result(ComparisonState.ABSTAINED, "value is missing, invalid or non-finite")
    values_l = lo.value if isinstance(lo.value, tuple) else (lo.value,)
    values_r = ro.value if isinstance(ro.value, tuple) else (ro.value,)
    if len(values_l) != len(values_r) or (nonnegative and any(v < 0 for v in (*values_l, *values_r))):
        return result(ComparisonState.ABSTAINED, "invalid measurement shape or domain")
    if (lo.method in {"side_fraction", "band_fraction"} and any(v > 1 for v in (*values_l, *values_r))
            or lo.method in {"balance", "uncentered_correlation"}
            and any(abs(v) > 1 for v in (*values_l, *values_r))):
        return result(ComparisonState.ABSTAINED, "value outside measurement domain")
    for item in (left, right):
        if item.context.role == "candidate":
            issue = _temporal_issue(item, reference)
            if issue:
                return result(ComparisonState.ABSTAINED, issue)
    try:
        delta = tuple(b - a for a, b in zip(values_l, values_r, strict=True))
        if not all(math.isfinite(x) for x in delta):
            raise ArithmeticError("non-finite difference")
        ratio = None
        reason = None
        if not nonnegative:
            reason = "ratio is not defined for this signed measure"
        elif any(x == 0 for x in values_l):
            reason = "ratio requires nonzero reference values"
        else:
            ratio = tuple(b / a for a, b in zip(values_l, values_r, strict=True))
            if not all(math.isfinite(x) for x in ratio):
                ratio, reason = None, "ratio overflows"
        vector = isinstance(lo.value, tuple)
        return result(ComparisonState.COMPARABLE, "compatible scoped observations",
                      delta=delta if vector else delta[0],
                      ratio=ratio if vector or ratio is None else ratio[0], ratio_reason=reason,
                      limits=("right minus left; no quality ranking or source attribution",
                              "spectral power differences are not spectra of signal differences",
                              "envelope correspondence does not establish sample-level alignment"))
    except ArithmeticError as exc:
        return result(ComparisonState.FAILED, str(exc))


def synthetic_levels(result: Comparison) -> dict | None:
    """Side-by-side descriptors on the fixture grid, never an M4 clearance."""
    left, right = result.left, result.right
    a, b = left.observation, right.observation
    if (any(_source_issue(item) or item.analysis.read.info.container != "MEMORY"
            or item.observation.state is not State.OK for item in (left, right))
            or left.context.song_id != right.context.song_id
            or left.context.branch != right.context.branch
            or left.context.semantics != right.context.semantics
            or (a.method, a.channel, a.region, a.version, a.unit, a.grid, a.band)
            != (b.method, b.channel, b.region, b.version, b.unit, b.grid, b.band)
            or not _valid_value(a) or not _valid_value(b)):
        return None
    # Only compare aggregate descriptors on declared fixture coordinates.
    # Do not turn a result into COMPARABLE or claim temporal correspondence.
    if a.method == "mean_periodogram":
        delta = tuple(y - x for x, y in zip(a.value, b.value, strict=True))
    else:
        delta = b.value - a.value
    return {"reference": a.value, "candidate": b.value, "unit": a.unit,
            "descriptor_delta": delta,
            "method": a.method, "channel": a.channel, "region": a.region.name,
            "scope": "synthetic descriptors only; temporal equivalence not asserted"}
