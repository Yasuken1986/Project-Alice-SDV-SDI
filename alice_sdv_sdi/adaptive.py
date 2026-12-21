"""Independent conservative decisions for future adaptive routes.

This layer proposes comparisons and considers alternatives. It does not invoke
models, fuse audio, determine perceptual quality or replace final outputs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import json
from typing import Protocol

from .coverage import Comparison, ListeningReview, Requirement, ReviewState, _gaps
from .observation import Observation, Region, Source
from .selection import Branch, Candidate, Catalog, validate_candidate


class Action(str, Enum):
    MAINTAIN_BASE = "maintain_base"
    PROPOSE_COMPARISON = "propose_comparison"
    REQUEST_REVIEW = "request_review"
    ABSTAIN = "abstain"
    CONSIDER_ALTERNATIVE = "consider_alternative"


@dataclass(frozen=True)
class Need:
    """Human or separately documented indication, not a validated quality score."""

    description: str
    source_id: str
    region: Region
    provenance: str
    limitation: str

    def __post_init__(self):
        if not all((self.description, self.source_id, self.provenance, self.limitation)):
            raise ValueError("need, origin and limitation must be explicit")


@dataclass(frozen=True)
class AdaptiveDecision:
    execution_id: str
    song_id: str
    branch: str
    action: Action
    base_candidate_id: str | None
    complement_candidate_id: str | None
    reason: str
    evidence: tuple[str, ...]
    limitations: tuple[str, ...]
    trace: dict

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class Strategy(Protocol):
    """Future strategy plugin; no consensus or additional model execution implied."""

    def decide(self, context: "DecisionContext") -> AdaptiveDecision: ...


@dataclass(frozen=True)
class DecisionContext:
    execution_id: str
    song_id: str
    branch: Branch
    base: Candidate | None
    complement: Candidate | None
    need: Need | None = None
    comparison: Comparison | None = None
    requirements: tuple[Requirement, ...] = ()
    review: ListeningReview | None = None
    required_priorities: tuple[str, ...] = ()
    uncertainties: tuple[str, ...] = ()


# These are protected review aspects, not weights, scores or thresholds.
PROTECTED_PRIORITIES = {
    Branch.SDV: frozenset({"naturalness", "timbre", "breathing", "articulation",
                           "original_reverb", "vocal_tails", "vocal_space"}),
    Branch.SDI: frozenset({"lead_vocal_leakage", "backing_vocal_leakage",
                           "vocal_reverb_leakage", "instrumental_body", "attacks",
                           "transients", "instrumental_timbre", "instrumental_tails",
                           "instrumental_reverb", "instrumental_space"}),
}


BASE_IDS = {
    Branch.SDV: "mvsep-reverb-removal",
    Branch.SDI: "mvsep-karaoke",
}


def _source_matches(source: Source, candidate: Candidate, catalog: Catalog, song_id: str) -> bool:
    model = catalog.get(candidate.model_id)
    return (source.song_id == song_id and source.candidate_id == candidate.id
            and source.branch == candidate.branch.value and source.model_id == candidate.model_id
            and source.file_path == candidate.file_path and source.file_sha256 == candidate.file_sha256
            and source.checkpoint == model.checkpoint and source.component == candidate.component
            and source.configuration == model.configuration and source.semantics == candidate.semantics
            and source.semantic_status == candidate.semantic_status.value)


def _review_covers(review: ListeningReview, context: DecisionContext,
                   base_source: Source, alt_source: Source) -> bool:
    if (review.state != ReviewState.COMPLETE or review.result != "prefer_complement"
            or review.protected_preserved is not True or not review.notes.strip() or review.song_id != context.song_id
            or review.branch != context.branch.value or review.reference != base_source.reference
            or not PROTECTED_PRIORITIES[context.branch].issubset(review.priorities)
            or not set(context.required_priorities).issubset(review.priorities)):
        return False
    if set(review.candidates) != {(base_source.candidate_id, base_source.file_sha256),
                                  (alt_source.candidate_id, alt_source.file_sha256)}:
        return False
    return all(not _gaps(req.region, review.passages) for req in context.requirements)


def decide(context: DecisionContext, catalog: Catalog) -> AdaptiveDecision:
    """Keep the named branch base; consider an alternative only with scoped evidence."""
    if not context.execution_id or not context.song_id or not isinstance(context.branch, Branch):
        raise ValueError("execution, song and branch required")
    base, alt = context.base, context.complement
    reasons: list[str] = []
    limits = list(context.uncertainties)

    def result(action: Action, reason: str) -> AdaptiveDecision:
        return AdaptiveDecision(context.execution_id, context.song_id, context.branch.value, action,
                                base.id if base else None, alt.id if alt else None, reason,
                                tuple(reasons), tuple(limits), asdict(context))

    if (base is None or base.branch != context.branch or base.model_id != BASE_IDS[context.branch]
            or not validate_candidate(base, catalog).valid or not catalog.get(base.model_id).is_base):
        limits.append("Primary base unavailable or invalid; no replacement inferred")
        return result(Action.REQUEST_REVIEW, "Primary base requires review")

    reasons.append(f"Primary base: {base.model_id} / {base.id}")
    if context.uncertainties:
        return result(Action.ABSTAIN, "Uncertainty prevents comparison; retain valid base")
    if context.need is None:
        return result(Action.MAINTAIN_BASE, "No documented need; retain primary base")
    need = context.need
    reasons.append(f"Need: {need.description}; provenance: {need.provenance}")
    limits.append(need.limitation)
    if alt is None:
        return result(Action.PROPOSE_COMPARISON, "Documented need; request an eligible complement")
    if alt.branch != context.branch or alt.id == base.id or not validate_candidate(alt, catalog).valid:
        limits.append("Complement invalid or outside this branch")
        return result(Action.ABSTAIN, "Retain valid primary base")
    if context.comparison is None:
        return result(Action.PROPOSE_COMPARISON, "Compare eligible complement against primary base")
    comparison = context.comparison
    if not comparison.comparable or len(comparison.coverages) != 2 or not context.requirements:
        limits.extend(comparison.reasons or ("Required comparison coverage unavailable",))
        return result(Action.ABSTAIN, "Comparison incomplete or not comparable; retain base")
    sources = [coverage.source for coverage in comparison.coverages]
    base_sources = [source for source in sources if source.candidate_id == base.id]
    alt_sources = [source for source in sources if source.candidate_id == alt.id]
    if len(base_sources) != 1 or len(alt_sources) != 1:
        limits.append("Comparison is not bound to this candidate pair")
        return result(Action.ABSTAIN, "Retain valid primary base")
    base_source, alt_source = base_sources[0], alt_sources[0]
    if (need.source_id != base_source.source_id or
            not any(req.region.start <= need.region.start and req.region.end >= need.region.end
                    for req in context.requirements) or
            not _source_matches(base_source, base, catalog, context.song_id) or
            not _source_matches(alt_source, alt, catalog, context.song_id)):
        limits.append("Need or provenance does not match this song and candidate pair")
        return result(Action.ABSTAIN, "Retain valid primary base")
    # A Comparison must be made for the same requirements as this decision.
    for coverage in comparison.coverages:
        for req in context.requirements:
            spans = [item.region for item in coverage.observed
                     if item.channel == req.channel and item.feature == req.feature]
            if not coverage.complete or _gaps(req.region, spans):
                limits.append("Comparison does not cover the requested region and feature")
                return result(Action.ABSTAIN, "Retain valid primary base")
    reasons.append("Comparable declared observations for the requested regions")
    if context.review is None or not _review_covers(context.review, context, base_source, alt_source):
        limits.append("Specific human listening evidence or its coverage is incomplete")
        return result(Action.REQUEST_REVIEW, "Keep base while the comparison is reviewed")
    reasons.append(f"Human review: {context.review.reviewer}; {context.review.notes}")
    return result(Action.CONSIDER_ALTERNATIVE,
                  "Song-specific review supports considering the complement; base remains reference")
