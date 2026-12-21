"""Independent SDV/SDI route planning and synthetic subtraction only."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
import hashlib
import math
import re
import struct
from typing import Mapping, Sequence

from mata.streaming import Result, Status


class Engine(str, Enum):
    SDV = "SDV"
    SDI = "SDI"


class Family(str, Enum):
    REVERB_REMOVAL = "MVSEP Reverb Removal"
    KARAOKE = "MVSEP Karaoke"
    BS_ROFORMER = "BS-Roformer"
    MEL_BAND = "Mel-Band RoFormer"
    BS_POLARFORMER = "BS PolarFormer"
    SUBROFORMER = "SubRoformer"


class Role(str, Enum):
    INSTRUMENTAL = "instrumental_estimate"
    VOCAL = "full_vocal_estimate"
    RR_RESTORED = "rr_restored_instrumental_plus_lead"
    RR_REVERB = "rr_reverberant_component"
    RR_DRY = "rr_dry_voice"
    K_BACK_INSTRUM = "karaoke_back_instrumental"
    K_BACK = "karaoke_backing_voice"
    K_LEAD = "karaoke_lead_voice"


@dataclass(frozen=True)
class Recipe:
    id: str
    engine: Engine
    family: Family
    terms: tuple[tuple[str, int, Role | None], ...]
    primary: bool = False


RR, K = Family.REVERB_REMOVAL, Family.KARAOKE
SDV, SDI = Engine.SDV, Engine.SDI
I, V = Role.INSTRUMENTAL, Role.VOCAL

RECIPES = (
    Recipe("rr-b", SDV, RR, (("B", 1, I),), True),
    Recipe("rr-a-minus-d", SDV, RR, (("A", 1, Role.RR_RESTORED), ("D", -1, Role.RR_DRY))),
    Recipe("rr-m-minus-e", SDV, RR, (("M", 1, None), ("E", -1, V))),
    Recipe("rr-e", SDI, RR, (("E", 1, V),)),
    Recipe("rr-d-plus-c", SDI, RR, (("D", 1, Role.RR_DRY), ("C", 1, Role.RR_REVERB))),
    Recipe("k-e", SDI, K, (("E", 1, V),), True),
    Recipe("k-c-plus-d", SDI, K, (("C", 1, Role.K_BACK), ("D", 1, Role.K_LEAD))),
    Recipe("k-b", SDV, K, (("B", 1, I),)),
    Recipe("k-a-minus-c", SDV, K, (("A", 1, Role.K_BACK_INSTRUM), ("C", -1, Role.K_BACK))),
)
COMPLEMENTS = frozenset((Family.BS_ROFORMER, Family.MEL_BAND,
                         Family.BS_POLARFORMER, Family.SUBROFORMER))


@dataclass(frozen=True)
class Artifact:
    source_id: str
    read: Result


@dataclass(frozen=True)
class Run:
    run_id: str
    song_id: str
    mix: Artifact


@dataclass(frozen=True)
class ModelRun:
    pass_id: str
    run: Run
    family: Family
    provider: str
    model: str
    checkpoint: str
    version: str
    config_sha256: str
    add_opt2: int | None = None


@dataclass(frozen=True)
class Stem:
    slot: str
    role: Role
    artifact: Artifact
    origin: ModelRun
    semantics_ref: str | None


@dataclass(frozen=True)
class Candidate:
    id: str
    recipe_id: str
    origin: ModelRun
    stems: tuple[Stem, ...]
    # Some derivations require assessing the resulting component, not just
    # confirming the labels of the input stems.
    estimate_semantics_ref: str | None = None


@dataclass(frozen=True)
class Term:
    slot: str
    sign: int
    operand: Artifact | Operation


@dataclass(frozen=True)
class Operation:
    run: Run
    candidate: Candidate
    recipe: Recipe
    step: str
    terms: tuple[Term, ...]
    start: int
    end: int
    sample_rate: int
    channels: tuple[str, str] = ("L", "R")


class Finding(str, Enum):
    SUPPORTED = "supported"
    INCOMPATIBLE = "incompatible"
    UNACCREDITED = "unaccredited"


@dataclass(frozen=True)
class SyntheticEvidence:
    """Fixture evidence only; matching MATA lag or headers cannot supply it."""

    operation: Operation
    fixture_ref: str
    sample_grid: Finding
    structure: Finding
    scale: Finding
    polarity_and_phase: Finding


@dataclass(frozen=True)
class Assessment:
    candidate: Candidate
    recipe: Recipe | None
    operations: tuple[Operation, ...]
    findings: tuple[SyntheticEvidence, ...]
    state: str
    reason: str


@dataclass(frozen=True)
class MATAReference:
    """Native outcome/reference from an existing record; carries no authority."""

    record_id: str
    module: str
    native_state: str


@dataclass(frozen=True)
class Policy:
    """Explicit, branch and run specific order of reviewed individual routes."""

    engine: Engine
    run: Run
    preferred: tuple[Candidate, ...]
    reference: str


@dataclass(frozen=True)
class Decision:
    engine: Engine
    run: Run
    state: str
    reason: str
    selected: Assessment | None
    assessments: tuple[Assessment, ...]
    mata: tuple[MATAReference, ...]
    policy_ref: str | None


def _sha256(value: str | None) -> bool:
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _text(value: str | None) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _geometry(artifact: Artifact) -> tuple[int, int, int] | None:
    result = artifact.read
    info = result.info
    if (not _text(artifact.source_id) or result.status is not Status.COMPLETE or
            not _sha256(result.sha256) or info is None or info.channels != 2 or
            info.sample_rate <= 0 or info.frames <= 0 or result.completed_blocks <= 0 or
            result.sample_rate != info.sample_rate or
            not result.expected_frames == result.completed_frames == info.frames):
        return None
    return info.sample_rate, info.channels, info.frames


def _recipe(candidate: Candidate, engine: Engine) -> Recipe | None:
    family = candidate.origin.family
    if not isinstance(family, Family):
        return None
    for recipe in RECIPES:
        if (candidate.recipe_id, engine, family) == (recipe.id, recipe.engine, recipe.family):
            return recipe
    if family in COMPLEMENTS and candidate.recipe_id == "direct" and len(candidate.stems) == 1:
        slot = candidate.stems[0].slot
        if _text(slot) and slot != "M":
            return Recipe("direct", engine, family, ((slot, 1, I if engine is SDV else V),))
    return None


def _plan(engine: Engine, run: Run, candidate: Candidate) -> Assessment:
    recipe = _recipe(candidate, engine)

    def blocked(state: str, reason: str) -> Assessment:
        return Assessment(candidate, recipe, (), (), state, reason)

    if recipe is None:
        return blocked("INCOMPATIBLE", "recipe does not belong to this engine and family")
    origin = candidate.origin
    if origin.run != run or any(stem.origin != origin for stem in candidate.stems):
        return blocked("INCOMPATIBLE", "different Mix, pass, model or configuration")
    if origin.family is K and (type(origin.add_opt2) is not int or origin.add_opt2 not in (0, 1)):
        return blocked("UNACCREDITED", "unconfirmed Karaoke add_opt2")
    if (not all(map(_text, (candidate.id, run.run_id, run.song_id, origin.pass_id,
                            origin.provider, origin.model, origin.checkpoint, origin.version)))
            or not _sha256(origin.config_sha256)):
        return blocked("UNACCREDITED", "incomplete provenance")
    stems = {stem.slot: stem for stem in candidate.stems}
    slots = {slot for slot, _, role in recipe.terms if role is not None}
    if stems.keys() != slots or len(stems) != len(candidate.stems):
        return blocked("INCOMPATIBLE", "missing, extra or duplicate stem slots")
    if any(stems[slot].role is not role for slot, _, role in recipe.terms if role is not None):
        return blocked("INCOMPATIBLE", "stem semantics do not match the family recipe")
    if (any(not _text(stem.semantics_ref) for stem in stems.values()) or
            (len(recipe.terms) > 1 and not _text(candidate.estimate_semantics_ref))):
        return blocked("UNACCREDITED", "missing stem or derived estimate semantics reference")

    geometry = _geometry(run.mix)
    terms = tuple(Term(slot, sign, run.mix if role is None else stems[slot].artifact)
                  for slot, sign, role in recipe.terms)
    operand_geometry = tuple(_geometry(stems[slot].artifact) if role is not None else geometry
                             for slot, _, role in recipe.terms)
    if geometry is None or any(value is None for value in operand_geometry):
        return blocked("UNACCREDITED", "missing complete, hashed read evidence")
    if any(value != geometry for value in operand_geometry):
        return blocked("INCOMPATIBLE", "operand geometry differs from Mix")
    rate, _, frames = geometry
    operations = []
    if len(terms) > 1:
        derived = Operation(run, candidate, recipe, "estimate-v1", terms, 0, frames, rate)
        operations.append(derived)
        subtract = Term("estimate-v1", -1, derived)
    else:
        subtract = Term(terms[0].slot, -1, terms[0].operand)
    operations.append(Operation(run, candidate, recipe, "mix-minus-estimate-v1",
                                (Term("M", 1, run.mix), subtract),
                                0, frames, rate))
    return Assessment(candidate, recipe, tuple(operations), (), "UNACCREDITED",
                      "sample-wise evidence not yet accredited")


def _assess(engine: Engine, run: Run, candidate: Candidate,
            evidence: Sequence[SyntheticEvidence]) -> Assessment:
    plan = _plan(engine, run, candidate)
    if not plan.operations:
        return plan
    # Real M1 results can describe a plan. Only explicit fixture metadata can
    # enter the synthetic path; no operational authority exists in this module.
    artifacts = (run.mix, *(stem.artifact for stem in candidate.stems))
    if not all(artifact.read.info is not None and
               (artifact.read.info.container, artifact.read.info.subtype,
                artifact.read.info.bits, artifact.read.info.storage_bits)
               == ("SYNTHETIC", "FLOAT64", 64, 64) for artifact in artifacts):
        return replace(plan, reason="operational sample-wise evidence intake is unavailable")
    matched = []
    missing = []
    incompatible = []
    for operation in plan.operations:
        matches = [item for item in evidence
                   if type(item) is SyntheticEvidence and item.operation == operation]
        if len(matches) != 1 or not _text(matches[0].fixture_ref):
            missing.append(operation.step)
            continue
        item = matches[0]
        matched.append(item)
        checks = (item.sample_grid, item.structure, item.scale, item.polarity_and_phase)
        if any(check is Finding.INCOMPATIBLE for check in checks):
            incompatible.append(operation.step)
        elif any(check is not Finding.SUPPORTED for check in checks):
            missing.append(operation.step)
    if incompatible:
        state, reason = "INCOMPATIBLE", "incompatible " + ", ".join(incompatible)
    elif missing:
        state, reason = "UNACCREDITED", "missing or unaccredited evidence: " + ", ".join(missing)
    else:
        state, reason = "SYNTHETIC_ADMISSIBLE", "exact fixture evidence for every operation"
    return Assessment(candidate, plan.recipe, plan.operations, tuple(matched), state, reason)


def operations_for(engine: Engine, run: Run, candidate: Candidate) -> Assessment:
    """Describe requested operations without accrediting them."""
    return _plan(engine, run, candidate)


def _decide(engine: Engine, run: Run, candidates: Sequence[Candidate], *,
            synthetic_evidence: Sequence[SyntheticEvidence] = (),
            policy: Policy | None = None,
            mata: Sequence[MATAReference] = ()) -> Decision:
    assessments = tuple(_assess(engine, run, candidate, synthetic_evidence) for candidate in candidates)
    active = [item for item in assessments if item.state == "SYNTHETIC_ADMISSIBLE"]
    by_id = {item.candidate.id: item for item in assessments}

    def result(state: str, reason: str, selected: Assessment | None = None, *,
               policy_ref: str | None = None) -> Decision:
        return Decision(engine, run, state, reason, selected, assessments, tuple(mata), policy_ref)

    if len(by_id) != len(assessments):
        return result("ABSTENTION", "candidate IDs must be unique within the decision")
    if policy is not None:
        if policy.engine is not engine or policy.run != run:
            return result("REVIEW_REQUIRED", "policy scope differs from the engine or run")
        if not _text(policy.reference):
            return result("REVIEW_REQUIRED", "policy has no review reference")
        preferred_ids = {preferred.id for preferred in policy.preferred}
        if len(preferred_ids) != len(policy.preferred):
            return result("REVIEW_REQUIRED", "policy contains duplicate candidate IDs")
        for preferred in policy.preferred:
            if preferred.id not in by_id or by_id[preferred.id].candidate != preferred:
                return result("REVIEW_REQUIRED", "policy references a candidate outside this decision")
        for preferred in policy.preferred:
            item = by_id[preferred.id]
            if item.state == "SYNTHETIC_ADMISSIBLE":
                return result("SYNTHETIC_ROUTE", "reviewed route order", item,
                              policy_ref=policy.reference)
        return result("REVIEW_REQUIRED" if active else "ABSTENTION",
                      "no admissible route within the policy", policy_ref=policy.reference)
    if not active:
        return result("ABSTENTION", "no route with sufficient evidence")
    if len(active) > 1:
        return result("REVIEW_REQUIRED", "multiple admissible routes without a policy")
    sole = active[0]
    if sole.recipe is not None and sole.recipe.primary:
        return result("SYNTHETIC_BASE", "only admissible route is the base", sole)
    return result("REVIEW_REQUIRED", "only admissible route is not a base and no policy was supplied")


def decide_sdv(run: Run, candidates: Sequence[Candidate], *,
               synthetic_evidence: Sequence[SyntheticEvidence] = (),
               policy: Policy | None = None, mata: Sequence[MATAReference] = ()) -> Decision:
    return _decide(SDV, run, candidates, synthetic_evidence=synthetic_evidence, policy=policy, mata=mata)


def decide_sdi(run: Run, candidates: Sequence[Candidate], *,
               synthetic_evidence: Sequence[SyntheticEvidence] = (),
               policy: Policy | None = None, mata: Sequence[MATAReference] = ()) -> Decision:
    return _decide(SDI, run, candidates, synthetic_evidence=synthetic_evidence, policy=policy, mata=mata)


def render_synthetic(decision: Decision,
                     fixtures: Mapping[str, bytes]) -> tuple[tuple[float, float], ...]:
    """Evaluate only digest-bound, interleaved little-endian float64 fixtures."""
    selected = decision.selected
    if decision.state not in ("SYNTHETIC_BASE", "SYNTHETIC_ROUTE") or selected is None:
        raise ValueError("no selected synthetic route")
    checked = _assess(decision.engine, decision.run, selected.candidate, selected.findings)
    if checked != selected or checked.state != "SYNTHETIC_ADMISSIBLE":
        raise ValueError("selected route does not match its evidence")

    def read(artifact: Artifact):
        raw = fixtures.get(artifact.source_id)
        if (type(raw) is not bytes or len(raw) != artifact.read.completed_frames * 16
                or hashlib.sha256(raw).hexdigest() != artifact.read.sha256):
            raise ValueError("fixture bytes do not match validated artifact")
        return struct.iter_unpack("<dd", raw)

    def evaluate(operand: Artifact | Operation):
        if isinstance(operand, Artifact):
            yield from read(operand)
            return
        first, second = operand.terms
        for (a, c), (b, d) in zip(evaluate(first.operand), evaluate(second.operand), strict=True):
            result = first.sign * a + second.sign * b, first.sign * c + second.sign * d
            if not all(map(math.isfinite, result)):
                raise ValueError("non-finite synthetic result")
            yield result

    return tuple(evaluate(checked.operations[-1]))
