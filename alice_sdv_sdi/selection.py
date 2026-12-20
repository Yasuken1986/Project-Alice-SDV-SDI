"""Catalog, conservative independent selectors, and diagnostics."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import json
from pathlib import Path
from typing import Mapping


class Branch(str, Enum):
    SDV = "SDV"
    SDI = "SDI"


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    branch: Branch
    separation_goal: str
    checkpoint: str | None = None
    architecture: str | None = None
    output_semantics: str | None = None
    provenance: str | None = None
    configuration: str | None = None
    limitations: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    validation_status: str = "unknown"
    is_base: bool = False

    def __post_init__(self):
        if not self.id or not self.name or not isinstance(self.branch, Branch):
            raise ValueError("model id, name, and valid branch required")


class Catalog:
    def __init__(self):
        self._models: dict[str, Model] = {}

    def register(self, model: Model) -> None:
        if model.id in self._models:
            raise ValueError("duplicate model id")
        if model.is_base and any(m.branch == model.branch and m.is_base for m in self._models.values()):
            raise ValueError("duplicate base for branch")
        self._models[model.id] = model

    def for_branch(self, branch: Branch) -> tuple[Model, ...]:
        return tuple(sorted((m for m in self._models.values() if m.branch == branch), key=lambda m: m.id))

    def get(self, model_id: str) -> Model:
        return self._models[model_id]


def base_catalog() -> Catalog:
    catalog = Catalog()
    catalog.register(Model("mvsep-reverb-removal", "MVSEP Reverb Removal", Branch.SDV,
                           "vocal", is_base=True))
    catalog.register(Model("mvsep-karaoke", "MVSEP Karaoke", Branch.SDI,
                           "instrumental", is_base=True))
    return catalog


@dataclass(frozen=True)
class SongProfile:
    id: str
    density: str | None = None
    band_energy: Mapping[str, float] = field(default_factory=dict)
    dynamics: str | None = None
    transients: str | None = None
    tails: str | None = None
    lead_voice: str | None = None
    backing_vocals: str | None = None
    stereo: str | None = None
    mid_side: str | None = None
    uncertainty: tuple[str, ...] = ()
    disagreement: tuple[str, ...] = ()
    genre: str | None = None

    def __post_init__(self):
        if not self.id:
            raise ValueError("profile id required")


class SemanticStatus(str, Enum):
    CONFIRMED = "confirmed"
    DECLARED = "declared"
    UNKNOWN = "unknown"


class EvidenceKind(str, Enum):
    DOCUMENTED = "documented"
    SYNTHETIC = "synthetic"
    AUDITORY = "auditory"
    HYPOTHESIS = "hypothesis"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Candidate:
    id: str
    model_id: str
    branch: Branch
    provenance: str
    representation: str
    semantics: str
    readable: bool
    integrity_verified: bool
    file_path: str | None = None
    file_sha256: str | None = None
    component: str | None = None
    semantic_status: SemanticStatus = SemanticStatus.UNKNOWN
    semantic_evidence: str | None = None


@dataclass(frozen=True)
class CandidateValidation:
    valid: bool
    issues: tuple[str, ...]


def validate_candidate(candidate: Candidate, catalog: Catalog) -> CandidateValidation:
    issues = []
    try:
        model = catalog.get(candidate.model_id)
        if model.branch != candidate.branch:
            issues.append("model branch mismatch")
        if model.output_semantics and model.output_semantics != candidate.semantics:
            issues.append("model semantics mismatch")
    except KeyError:
        issues.append("unknown model")
    if not candidate.id or not candidate.provenance or not candidate.representation or not candidate.semantics:
        issues.append("missing identity, provenance, representation, or semantics")
    if candidate.semantic_status == SemanticStatus.CONFIRMED and not (
        candidate.semantic_evidence and candidate.semantic_evidence.strip()
        and candidate.semantics.strip().casefold() not in {"", "unknown"}
    ):
        issues.append("confirmed semantics require evidence and a known meaning")
    if not candidate.readable:
        issues.append("not readable")
    if not candidate.integrity_verified:
        issues.append("integrity not verified")
    if not candidate.file_path or not candidate.file_sha256:
        issues.append("file provenance requires path and hash")
    else:
        from .audio import inspect_wav, sha256
        try:
            path = Path(candidate.file_path)
            if not path.is_file() or sha256(path) != candidate.file_sha256:
                issues.append("file hash or type mismatch")
            if candidate.representation == "wav-float32-44100-stereo":
                inspect_wav(path)
            else:
                issues.append("representation not supported for independent verification")
        except (OSError, ValueError):
            issues.append("file unreadable or representation invalid")
    return CandidateValidation(not issues, tuple(issues))


# Rules use explicit profile fields and equality, not inferred quality or numeric thresholds.
RULE_FIELDS = frozenset({"density", "dynamics", "transients", "tails", "lead_voice",
                         "backing_vocals", "stereo", "mid_side"})


@dataclass(frozen=True)
class Rule:
    id: str
    version: str
    branch: Branch
    candidate_id: str
    model_id: str
    checkpoint: str
    conditions: Mapping[str, str]
    validated: bool
    evidence: str | None
    evidence_kind: EvidenceKind = EvidenceKind.UNKNOWN
    component: str | None = None
    required_semantics: str | None = None

    def __post_init__(self):
        if not self.id or not self.version or not self.model_id or not self.checkpoint or not self.conditions or not set(self.conditions) <= RULE_FIELDS:
            raise ValueError("invalid rule identity or profile fields")


@dataclass(frozen=True)
class Decision:
    execution_id: str
    song_id: str
    profile_id: str
    branch: str
    config_id: str
    profile: dict
    considered: tuple[dict, ...]
    evaluated_rules: tuple[dict, ...]
    selected_candidate: str | None
    status: str
    reason: str
    uncertainties: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def write_decision(path: Path, decision: Decision) -> None:
    """Persist an immutable decision record without overwriting existing files."""
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(decision.to_json() + "\n")


def select(branch: Branch, profile: SongProfile, catalog: Catalog, candidates: tuple[Candidate, ...],
           rules: tuple[Rule, ...], *, execution_id: str, song_id: str, config_id: str) -> Decision:
    if not all((execution_id, song_id, config_id)):
        raise ValueError("execution, song and config identities required")
    ids = [c.id for c in candidates]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate candidate id")
    allowed = tuple(c for c in candidates if c.branch == branch)
    validations = {c.id: validate_candidate(c, catalog) for c in allowed}
    valid = {c.id: c for c in allowed if validations[c.id].valid}
    considered = tuple({"id": c.id, "model_id": c.model_id, "valid": validations[c.id].valid,
                        "issues": validations[c.id].issues, "path": c.file_path,
                        "sha256": c.file_sha256, "provenance": c.provenance,
                        "component": c.component, "semantics": c.semantics,
                        "semantic_status": c.semantic_status, "semantic_evidence": c.semantic_evidence,
                        "model": asdict(catalog.get(c.model_id)) if c.model_id in {m.id for m in catalog.for_branch(branch)} else None}
                       for c in sorted(allowed, key=lambda c: c.id))
    evaluated = []
    matches = set()
    for rule in sorted((r for r in rules if r.branch == branch), key=lambda r: (r.id, r.version)):
        matching = all(getattr(profile, key) is not None and getattr(profile, key) == value
                       for key, value in rule.conditions.items())
        candidate = valid.get(rule.candidate_id)
        scoped = (candidate is not None and candidate.model_id == rule.model_id
                  and rule.checkpoint.strip().casefold() not in {"", "unknown"}
                  and catalog.get(rule.model_id).checkpoint == rule.checkpoint
                  and (rule.component is None or candidate.component == rule.component)
                  and (rule.required_semantics is None or (
                      candidate.semantic_status == SemanticStatus.CONFIRMED
                      and candidate.semantics == rule.required_semantics)))
        supported = (rule.validated and rule.evidence_kind == EvidenceKind.AUDITORY
                     and bool(rule.evidence and rule.evidence.strip()) and scoped)
        evaluated.append({"id": rule.id, "version": rule.version, "matched": matching,
                          "supported": supported, "scope_matches": scoped, "evidence": rule.evidence,
                          "evidence_kind": rule.evidence_kind, "validated": rule.validated,
                          "candidate_id": rule.candidate_id, "model_id": rule.model_id,
                          "checkpoint": rule.checkpoint, "component": rule.component,
                          "required_semantics": rule.required_semantics,
                          "conditions": dict(rule.conditions)})
        if matching and supported:
            matches.add(rule.candidate_id)
    warnings = []
    selected = None
    if profile.disagreement or profile.uncertainty:
        warnings.append("Incertidumbre o desacuerdo declarado: solicitar revisión")
        matches.clear()
    if len(matches) == 1:
        selected = next(iter(matches))
        status, reason = "SELECCION_UNICA", "Regla validada y respaldada aplicable"
    else:
        if len(matches) > 1:
            warnings.append("Reglas compatibles con elecciones contradictorias")
        bases = [c.id for c in valid.values() if catalog.get(c.model_id).is_base]
        if len(bases) == 1:
            selected, status, reason = bases[0], "FALLBACK_BASE", "Evidencia insuficiente o conflicto"
        else:
            status, reason = "REQUIERE_REVISION", "No hay una base válida inequívoca"
            warnings.append("No se eligió un candidato")
    uncertainty = tuple(profile.uncertainty) + (() if status == "SELECCION_UNICA" else ("Selección sin regla aplicable inequívoca",))
    return Decision(execution_id, song_id, profile.id, branch.value, config_id, asdict(profile), considered,
                    tuple(evaluated), selected, status, reason, uncertainty, tuple(warnings))


def select_sdv(profile: SongProfile, catalog: Catalog, candidates: tuple[Candidate, ...],
               rules: tuple[Rule, ...], **identity: str) -> Decision:
    return select(Branch.SDV, profile, catalog, candidates, rules, **identity)


def select_sdi(profile: SongProfile, catalog: Catalog, candidates: tuple[Candidate, ...],
               rules: tuple[Rule, ...], **identity: str) -> Decision:
    return select(Branch.SDI, profile, catalog, candidates, rules, **identity)


@dataclass(frozen=True)
class Disagreement:
    state: str
    differences: tuple[str, ...]
    warnings: tuple[str, ...]


def diagnose(observations: Mapping[str, Mapping[str, str | None]]) -> Disagreement:
    """Describe declared comparable observations, not acoustic quality or votes."""
    if len(observations) < 2:
        return Disagreement("NOT_AVAILABLE", (), ("Se requieren al menos dos candidatos",))
    fields = sorted({f for data in observations.values() for f in data})
    if not fields:
        return Disagreement("NOT_AVAILABLE", (), ("No hay observaciones",))
    differences, incomplete = [], False
    for name in fields:
        values = [(cid, observations[cid].get(name)) for cid in sorted(observations)]
        if any(value is None for _, value in values):
            incomplete = True
        elif len({value for _, value in values}) > 1:
            differences.append(f"{name}: " + ", ".join(f"{cid}={value}" for cid, value in values))
    warnings = ["El acuerdo no demuestra calidad; los errores pueden estar correlacionados"]
    if incomplete:
        warnings.append("Observaciones incompletas: solicitar revisión")
    if differences:
        warnings.append("Desacuerdo: solicitar revisión; no identifica al candidato correcto")
    return Disagreement("INCOMPLETE" if incomplete else "OBSERVED", tuple(differences), tuple(warnings))


class FusionState(str, Enum):
    A = "APTO PARA FUSIÓN"
    B = "APTO TRAS TRANSFORMACIÓN INTERMEDIA"
    C = "NO APTO PARA FUSIÓN"


# Evidence values are explicit: yes, correctable, no, unknown.
REQUIRED_CHECKS = ("semantics", "representation", "scale", "relative_phase", "polarity",
                   "residual_delay", "local_stability")


@dataclass(frozen=True)
class Compatibility:
    operation: str
    candidate_ids: tuple[str, ...]
    state: FusionState
    checks: tuple[tuple[str, str], ...]
    reason: str
    evidence_provenance: str | None
    transformation: str | None
    rechecked_controls: tuple[tuple[str, str], ...]
    recheck_provenance: str | None


def check_fusion(operation: str, candidates: tuple[Candidate, ...], catalog: Catalog,
                 checks: Mapping[str, str], transformation: str | None = None, *,
                 evidence_provenance: str | None = None,
                 rechecked_controls: Mapping[str, str] | None = None,
                 recheck_provenance: str | None = None) -> Compatibility:
    """Record caller-supplied checks; no acoustic analysis or automatic alignment."""
    rechecked = tuple((key, (rechecked_controls or {}).get(key, "unknown"))
                      for key in REQUIRED_CHECKS) if rechecked_controls is not None else ()
    if not operation or len(candidates) < 2 or len({c.id for c in candidates}) != len(candidates):
        raise ValueError("operation and distinct candidates required")
    values = {key: checks.get(key, "unknown") for key in REQUIRED_CHECKS}
    if any(value not in {"yes", "correctable", "no", "unknown"} for value in values.values()):
        raise ValueError("invalid compatibility evidence")
    if any(not validate_candidate(c, catalog).valid for c in candidates):
        state, reason = FusionState.C, "Candidato inválido"
    elif len({c.branch for c in candidates}) != 1 or len({c.semantics for c in candidates}) != 1:
        state, reason = FusionState.C, "Ramas o semánticas incompatibles"
    elif not evidence_provenance or not evidence_provenance.strip():
        state, reason = FusionState.C, "Falta procedencia de las comprobaciones"
    elif any(v in {"no", "unknown"} for v in values.values()):
        state, reason = FusionState.C, "Incompatibilidad o evidencia insuficiente"
    elif transformation is not None or "correctable" in values.values():
        if (transformation and transformation.strip() and recheck_provenance
                and recheck_provenance.strip() and rechecked
                and all(value == "yes" for _, value in rechecked)):
            state, reason = FusionState.B, "Transformación documentada con controles declarados de nuevo; exigir A sobre los intermedios"
        else:
            state, reason = FusionState.C, "Falta transformación documentada o nueva comprobación completa"
    else:
        state, reason = FusionState.A, "Controles del llamador satisfechos; no demuestra compatibilidad acústica"
    return Compatibility(operation, tuple(c.id for c in candidates), state, tuple(values.items()),
                         reason, evidence_provenance, transformation, rechecked, recheck_provenance)
