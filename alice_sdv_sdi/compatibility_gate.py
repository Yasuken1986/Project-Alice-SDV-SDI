"""Independent, fail-closed evidence gate. Does not read or render signals."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import re
from typing import Callable, Protocol


class Status(str, Enum):
    ADMISSIBLE = "ADMISSIBLE"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    INCOMPATIBLE = "INCOMPATIBLE"
    ABSTENTION = "ABSTENTION"


class Property(str, Enum):
    IDENTITY = "identity_and_provenance"
    SEMANTICS = "stem_semantics"
    STRUCTURE = "structure_and_integrity"
    TIME = "sample_index_correspondence"
    POLARITY = "polarity"
    SCALE = "amplitude_scale"
    PHASE = "component_phase_fidelity"
    PATH = "configuration_path_accreditation"
    PASSAGE = "pass_and_artifact_verification"


class EvidenceDomain(str, Enum):
    OPERATIONAL = "operational"
    SYNTHETIC = "synthetic"


class Finding(str, Enum):
    ACCREDITED = "accredited"
    VIOLATION = "violation"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class Artifact:
    id: str
    sha256: str
    immutable_ref: str


@dataclass(frozen=True)
class Configuration:
    provider: str
    family: str
    model: str
    checkpoint: str
    version: str
    effective_config_sha256: str
    path_revision: str
    native_stem: str
    mode: str | None = None


@dataclass(frozen=True)
class Operand:
    source: Artifact | str  # A string references an earlier step.
    sign: int


@dataclass(frozen=True)
class Step:
    id: str
    operands: tuple[Operand, ...]
    materialized: Artifact | None = None


@dataclass(frozen=True)
class Operation:
    song_id: str
    run_id: str
    attempt_id: str
    candidate_id: str
    engine: str
    estimate_role: str
    recipe_revision: str
    provider_pass_id: str
    configuration: Configuration
    mix: Artifact
    provider_input: Artifact
    steps: tuple[Step, ...]
    frame_count: int
    sample_rate: int
    channels: tuple[str, str] = ("L", "R")
    contract_version: int = 1


class _ScopedStep(Protocol):
    @property
    def id(self) -> str: ...


class _VersionedScope(Protocol):
    @property
    def steps(self) -> tuple[_ScopedStep, ...]: ...

    @property
    def frame_count(self) -> int: ...

    @property
    def channels(self) -> tuple[str, str]: ...

    @property
    def sha256(self) -> str: ...


@dataclass(frozen=True)
class ReviewAction:
    action: str
    evidence_source: str


@dataclass(frozen=True)
class VerifiedEvidence:
    """Data record; its type and fields do not authenticate its provenance."""

    id: str
    operation: Operation | _VersionedScope
    step_id: str
    property: Property
    finding: Finding
    authority: str
    method_revision: str
    record_ref: str
    reason: str
    interval: tuple[int, int]
    channels: tuple[str, ...]
    domain: EvidenceDomain
    limitations: tuple[str, ...] = ()
    review: ReviewAction | None = None
    # A positive passage finding must cite the exact positive path record.
    path_evidence_id: str | None = None


Verifier = Callable[[Operation], tuple[VerifiedEvidence, ...]]


@dataclass(frozen=True)
class Criterion:
    step_id: str
    property: Property
    finding: Finding
    reason: str
    evidence_ids: tuple[str, ...] = ()
    review_actions: tuple[ReviewAction, ...] = ()


@dataclass(frozen=True)
class EvidenceConflict:
    id: str
    records: tuple[VerifiedEvidence, ...]


@dataclass(frozen=True)
class Decision:
    status: Status
    operation: Operation | _VersionedScope
    criteria: tuple[Criterion, ...]
    evidence: tuple[VerifiedEvidence, ...]
    ignored_evidence: tuple[str, ...]
    reason: str
    conflicts: tuple[EvidenceConflict, ...] = ()


def _text(value: str) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _digest(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None


def _artifact(value: Artifact) -> bool:
    return _text(value.id) and _text(value.immutable_ref) and _digest(value.sha256)


def _problem(op: Operation) -> str | None:
    config = op.configuration
    if not all(map(_text, (op.song_id, op.run_id, op.attempt_id, op.candidate_id,
                           op.recipe_revision, op.provider_pass_id, config.provider,
                           config.family, config.model, config.checkpoint, config.version,
                           config.path_revision, config.native_stem))):
        return "incomplete operation provenance"
    if not (_artifact(op.mix) and _artifact(op.provider_input) and _digest(config.effective_config_sha256)):
        return "incomplete artifact identity or configuration digest"
    if op.contract_version != 1 or type(op.frame_count) is not int or op.frame_count <= 0:
        return "unsupported contract version or incomplete frame scope"
    if op.sample_rate != 44100 or op.channels != ("L", "R"):
        return "declared structure outside the V1 operation scope"
    role = {"SDV": "instrumental", "SDI": "vocal"}.get(op.engine)
    if role is None or role != op.estimate_role:
        return "subtrahend role does not match the motor"
    if type(op.steps) is not tuple or not op.steps or op.steps[-1].materialized is not None:
        return "missing final step or final step already materialized"
    seen = set()
    reachable = {op.steps[-1].id}
    for step in op.steps:
        if (not _text(step.id) or step.id in seen or
                type(step.operands) is not tuple or len(step.operands) < 2):
            return "invalid or duplicate operation step"
        if step.materialized is not None and not _artifact(step.materialized):
            return "incomplete materialized intermediate identity"
        for term in step.operands:
            if type(term.sign) is not int or term.sign not in (-1, 1):
                return "invalid operand sign"
            if isinstance(term.source, str):
                if term.source not in seen:
                    return "step references an unknown or later step"
            elif not isinstance(term.source, Artifact) or not _artifact(term.source):
                return "incomplete operand identity"
        seen.add(step.id)
    for step in reversed(op.steps):
        if step.id not in reachable:
            return "operation contains a step unrelated to the final subtraction"
        reachable.update(term.source for term in step.operands if isinstance(term.source, str))
    final = op.steps[-1].operands
    if len(final) != 2 or final[0] != Operand(op.mix, 1) or final[1].sign != -1:
        return "final step must subtract the estimate from the exact Mix"
    return None


def _classify(criteria: tuple[Criterion, ...]) -> Status:
    """State rules only. The test suite simulates them without creating a Decision."""
    if any(item.finding is Finding.VIOLATION for item in criteria):
        return Status.INCOMPATIBLE
    if criteria and all(item.finding is Finding.ACCREDITED for item in criteria):
        return Status.ADMISSIBLE
    if any(item.review_actions for item in criteria if item.finding is Finding.UNRESOLVED):
        return Status.REVIEW_REQUIRED
    return Status.ABSTENTION


def _review_key(review: ReviewAction | None) -> tuple[str, ...]:
    return () if review is None else (review.action, review.evidence_source)


def _record_key(item: VerifiedEvidence) -> tuple:
    # Operation and domain are already fixed by validation. This order is
    # purely representational; neither evidence nor actions are prioritized.
    return (item.id, item.step_id, item.property.value, item.finding.value,
            item.record_ref, item.reason, item.authority, item.method_revision,
            item.interval, item.channels, item.limitations, _review_key(item.review),
            item.path_evidence_id or "")


def _review_actions(records: tuple[VerifiedEvidence, ...]) -> tuple[ReviewAction, ...]:
    actions = {item.review for item in records
               if type(item.review) is ReviewAction
               and _text(item.review.action) and _text(item.review.evidence_source)}
    return tuple(sorted(actions, key=_review_key))


def _criteria(op: Operation | _VersionedScope, evidence: tuple[VerifiedEvidence, ...],
              conflicts: tuple[EvidenceConflict, ...] = ()) -> tuple[Criterion, ...]:
    findings = []
    for step in op.steps:
        records = tuple(item for item in evidence if item.step_id == step.id)
        good_paths = {item.id for item in records if item.property is Property.PATH
                      and item.finding is Finding.ACCREDITED}
        for prop in Property:
            matching = tuple(item for item in records if item.property is prop)
            negative = any(item.finding is Finding.VIOLATION for item in matching)
            disputed = tuple(item for conflict in conflicts for item in conflict.records
                             if item.step_id == step.id and item.property is prop)
            positive = not disputed and not any(item.finding is Finding.UNRESOLVED
                                                 for item in matching) and any(
                           item.finding is Finding.ACCREDITED and
                           (prop is not Property.PASSAGE or item.path_evidence_id in good_paths)
                           for item in matching)
            finding = (Finding.VIOLATION if negative else
                       Finding.ACCREDITED if positive else Finding.UNRESOLVED)
            actions = _review_actions(tuple(item for item in matching if item.finding is Finding.UNRESOLVED)
                                      + disputed)
            reason = {
                Finding.VIOLATION: "scoped evidence confirms a violation",
                Finding.ACCREDITED: "property accredited for this step",
                Finding.UNRESOLVED: ("conflicting verifier record ID; reconciliation required" if disputed
                                     else "passage lacks a linked path accreditation"
                                     if matching and prop is Property.PASSAGE
                                     else "no conclusive evidence for this property"),
            }[finding]
            findings.append(Criterion(step.id, prop, finding, reason,
                                      tuple(dict.fromkeys(item.id for item in matching + disputed)), actions))
    return tuple(findings)


def _matches_scope(op: Operation | _VersionedScope, item: VerifiedEvidence) -> bool:
    return (item.operation == op and type(item.step_id) is str
            and item.step_id in {step.id for step in op.steps}
            and (type(op) is Operation or (type(item.operation) is type(op)
                                          and item.operation.sha256 == op.sha256)))


def _check_record(op: Operation | _VersionedScope, item: VerifiedEvidence) -> str | None:
    if type(item) is not VerifiedEvidence or item.domain is not EvidenceDomain.OPERATIONAL:
        return "not an operational verifier record"
    if type(item.id) is not str or not _text(item.id):
        return "invalid verifier record ID: expected a plain string"
    if not _matches_scope(op, item):
        return f"{item.id}: evidence scope does not match the operation"
    if not isinstance(item.finding, Finding):
        return f"{item.id}: invalid finding"
    if not isinstance(item.property, Property):
        return f"{item.id}: invalid property"
    if not all(type(value) is str and _text(value)
               for value in (item.authority, item.method_revision, item.record_ref, item.reason)):
        return f"{item.id}: incomplete verifier record"
    if item.path_evidence_id is not None and (type(item.path_evidence_id) is not str
                                                or not _text(item.path_evidence_id)):
        return f"{item.id}: invalid path evidence reference"
    if (type(item.interval) is not tuple or len(item.interval) != 2
            or any(type(index) is not int for index in item.interval)):
        return f"{item.id}: invalid interval; expected two integer frame indices"
    start, stop = item.interval
    if not 0 <= start < stop <= op.frame_count:
        return f"{item.id}: coverage outside the operation"
    if (type(item.channels) is not tuple or any(type(channel) is not str for channel in item.channels)
            or item.channels not in (("L",), ("R",), op.channels)):
        return f"{item.id}: invalid channels"
    if type(item.limitations) is not tuple or any(type(value) is not str for value in item.limitations):
        return f"{item.id}: invalid limitations"
    if item.review is not None and (type(item.review) is not ReviewAction
                                    or any(type(value) is not str for value in _review_key(item.review))):
        return f"{item.id}: invalid review action"
    if item.finding is Finding.ACCREDITED and (item.interval != (0, op.frame_count)
                                                or item.channels != op.channels):
        return f"{item.id}: accreditation does not cover both channels and all frames"
    return None


def evaluate(operation: Operation) -> Decision:
    """Unconfigured public entry point: there is no operational verifier."""
    return _evaluate_with_verifier(operation, verifier=None)


def _evaluate_with_verifier(operation: Operation, *, verifier: Verifier | None) -> Decision:
    """Internal adapter hook, reserved for trusted host composition.

    Python privacy, the callback, and the returned records do not authenticate
    anything. Never expose this hook or its verifier choice to request data.
    """
    try:
        problem = _problem(operation)
    except (AttributeError, TypeError, ValueError):
        problem = "malformed operation"
    if problem:
        return Decision(Status.ABSTENTION, operation, (), (), (), problem)
    return _evaluate_validated(operation, verifier=verifier)


def _evaluate_validated(operation: Operation | _VersionedScope, *, verifier) -> Decision:
    """Shared evidence reducer; callers must validate their operation version first."""
    groups = defaultdict(list)
    ignored = []
    if verifier is not None:
        try:
            records = tuple(verifier(operation))
        except Exception as exc:
            ignored.append(f"operational verifier failed ({type(exc).__name__})")
        else:
            for index, item in enumerate(records):
                try:
                    problem = _check_record(operation, item)
                except Exception as exc:
                    ignored.append(f"record {index}: validation failed ({type(exc).__name__})")
                    continue
                if problem is not None:
                    ignored.append(problem)
                    continue
                try:
                    groups[item.id].append(item)
                except Exception as exc:
                    ignored.append(f"record {index}: grouping failed ({type(exc).__name__})")
    accepted = tuple(items[0] for _, items in sorted(groups.items()) if len(items) == 1)
    conflicts = tuple(EvidenceConflict(record_id, tuple(sorted(items, key=_record_key)))
                      for record_id, items in sorted(groups.items()) if len(items) > 1)
    criteria = _criteria(operation, accepted, conflicts)
    status = _classify(criteria)
    reason = {
        Status.ADMISSIBLE: "all required properties accredited for every step",
        Status.INCOMPATIBLE: "at least one demonstrated incompatibility",
        Status.REVIEW_REQUIRED: "unresolved evidence with an identified review action",
        Status.ABSTENTION: ("no operational verifier configured" if verifier is None
                            else "insufficient operational evidence with no identified review action"),
    }[status]
    return Decision(status, operation, criteria, accepted, tuple(sorted(ignored)), reason, conflicts)
