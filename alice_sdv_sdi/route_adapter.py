"""Translate a bound engine plan into a gate request, without evaluating it."""

from dataclasses import dataclass, fields, is_dataclass
import re
from typing import Mapping

from mata.streaming import Status
from . import compatibility_gate as gate
from . import engines as motor
from .input_manifest import SourceReference
from .m1_binding import Binding


@dataclass(frozen=True)
class HostSource:
    declaration: SourceReference
    immutable_ref: str


@dataclass(frozen=True)
class HostRoute:
    candidate_id: str
    song_id: str
    run_id: str
    pass_id: str
    recipe_id: str
    configuration: gate.Configuration
    provider_input: gate.Artifact
    sources: tuple[HostSource, ...]


@dataclass(frozen=True)
class PreparedRoute:
    plan: motor.Assessment
    operation: gate.Operation


@dataclass(frozen=True)
class PreparationDiagnostic:
    code: str
    field: str
    message: str


class _Rejected(Exception):
    def __init__(self, code: str, field: str, message: str):
        self.diagnostic = PreparationDiagnostic(code, field, message)


_RECIPES = {
    motor.Engine.SDV: {"rr-b", "rr-a-minus-d"},
    motor.Engine.SDI: {"k-e", "k-c-plus-d"},
}
# The step semantics and ordering are taken from engines.operations_for.
_RECIPE_REVISION = "engines:v1:"


def _text(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _hash(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _exact(value, expected) -> bool:
    # Dataclass equality can equate bool/int and str/Enum, including inside
    # a nested operation. Check types at each level before comparing values.
    if type(value) is not type(expected):
        return False
    if value is expected:
        return True
    if is_dataclass(expected):
        return all(_exact(getattr(value, f.name), getattr(expected, f.name)) for f in fields(expected))
    if type(expected) is tuple:
        return len(value) == len(expected) and all(_exact(v, e) for v, e in zip(value, expected))
    return value == expected


def _require(ok: bool, code: str, field: str, message: str) -> None:
    if not ok:
        raise _Rejected(code, field, message)


def prepare(binding: Binding, branch: motor.Engine, candidate: motor.Candidate,
            attempt: str, host_registry: Mapping[str, HostRoute]) -> PreparedRoute | PreparationDiagnostic:
    """Prepare a request or return the first deterministic rejection."""
    try:
        return _prepare(binding, branch, candidate, attempt, host_registry)
    except _Rejected as exc:
        return exc.diagnostic


def _prepare(binding: Binding, branch: motor.Engine, candidate: motor.Candidate,
             attempt: str, host_registry: Mapping[str, HostRoute]) -> PreparedRoute:
    _require(isinstance(binding, Binding) and binding.catalog is not None
             and not binding.diagnostics and not binding.ingestion.rejected,
             "invalid_binding", "binding", "a successful global M1 binding is required")
    _require(type(branch) is motor.Engine, "invalid_branch", "branch", "expected Engine.SDV or Engine.SDI")
    _require(type(candidate) is motor.Candidate and _text(candidate.id) and _text(candidate.recipe_id),
             "invalid_candidate", "candidate", "expected a catalog Candidate")
    _require(_text(attempt), "invalid_attempt", "attempt", "expected a nonempty attempt ID")
    catalog = binding.catalog
    plans = catalog.sdv if branch is motor.Engine.SDV else catalog.sdi
    matches = [p for p in plans if p.candidate.id == candidate.id]
    if not matches and any(p.candidate.id == candidate.id for p in catalog.sdv + catalog.sdi):
        raise _Rejected("wrong_branch", "candidate", "candidate belongs to the other branch")
    _require(candidate.recipe_id in _RECIPES[branch], "unsupported_recipe", "candidate.recipe_id",
             "recipe is outside operational V1 scope for this branch")
    _require(len(matches) == 1 and _exact(candidate, matches[0].candidate),
             "candidate_mismatch", "candidate",
             "candidate differs from the bound plan or is absent; inspect catalog omissions")
    plan = matches[0]
    origin, run = plan.candidate.origin, catalog.run

    original = motor.operations_for(branch, run, plan.candidate)
    _require(bool(original.operations) and _exact(plan.operations, original.operations)
             and _exact(plan.recipe, original.recipe),
             "plan_mismatch", "operations", original.reason if not original.operations
             else "graph differs from the engine recipe")

    _require(isinstance(host_registry, Mapping), "invalid_host_registry", "host_registry",
             "expected a mapping of candidate IDs to host route records")
    host = host_registry.get(candidate.id)
    _require(type(host) is HostRoute, "missing_host_route", "host_registry", "expected host record for exact candidate")
    for name, expected in (("candidate_id", candidate.id), ("song_id", run.song_id), ("run_id", run.run_id),
                           ("pass_id", origin.pass_id), ("recipe_id", candidate.recipe_id)):
        _require(_exact(getattr(host, name), expected), "provenance_mismatch", name,
                 "host route does not match catalog provenance")
    _require(type(host.sources) is tuple and all(type(source) is HostSource
             and type(source.declaration) is SourceReference for source in host.sources),
             "invalid_host_sources", "sources", "expected host source records with explicit declarations")
    config = host.configuration
    _require(type(config) is gate.Configuration and _text(config.path_revision),
             "invalid_configuration", "configuration.path_revision", "explicit host path revision required")
    for name, expected in (
        ("provider", origin.provider), ("family", origin.family.value), ("model", origin.model),
        ("checkpoint", origin.checkpoint), ("version", origin.version),
        ("effective_config_sha256", origin.config_sha256),
        ("mode", str(origin.add_opt2) if origin.add_opt2 is not None else None),
        ("native_stem", ",".join(stem.slot for stem in plan.candidate.stems)),
    ):
        _require(_exact(getattr(config, name), expected), "provenance_mismatch", f"configuration.{name}",
                 "host configuration does not match catalog provenance")

    def unique(records, key, source_id, field):
        found = [record for record in records if key(record) == source_id]
        _require(len(found) == 1, "source_reference_count", field, "expected exactly one record for this source")
        return found[0]

    def translate_leaf(artifact: motor.Artifact, pass_id: str) -> gate.Artifact:
        sid = artifact.source_id
        read = artifact.read
        _require(read.status is Status.COMPLETE and _hash(read.sha256),
                 "incomplete_source", sid, "complete M1 result and SHA-256 required")
        evidence = unique(binding.evidence, lambda e: e.source_id, sid, sid)
        declaration = unique(binding.ingestion.sources, lambda s: s.source_id, sid, sid)
        _require(_exact(evidence.result, read) and _exact(evidence.sha256, read.sha256)
                 and _exact(declaration.sha256, read.sha256) and _exact(evidence.pass_id, pass_id)
                 and _exact(evidence.m1_reference, declaration.m1_reference),
                 "binding_mismatch", sid, "artifact does not match bound M1 evidence")
        record = unique(host.sources, lambda s: s.declaration.source_id, sid, sid)
        _require(type(record) is HostSource and _exact(record.declaration, declaration)
                 and _text(record.immutable_ref) and _exact(record.immutable_ref, declaration.location),
                 "host_source_mismatch", sid, "host immutable reference must match the bound location")
        return gate.Artifact(sid, read.sha256, record.immutable_ref)

    mix = translate_leaf(run.mix, "")
    leaves = {mix.id: mix}
    for stem in plan.candidate.stems:
        leaves[stem.artifact.source_id] = translate_leaf(stem.artifact, origin.pass_id)
    provider_input = host.provider_input
    _require(type(provider_input) is gate.Artifact and _text(provider_input.id)
             and _hash(provider_input.sha256) and _text(provider_input.immutable_ref),
             "invalid_provider_input", "provider_input", "exact effective provider input required")
    _require(_exact(provider_input, mix), "provider_input_mismatch", "provider_input",
             "provider input must match the bound original Mix")
    _require(len({leaf.immutable_ref for leaf in leaves.values()}) == len(leaves),
             "host_source_mismatch", "sources", "different graph sources share one immutable reference")

    steps = tuple(gate.Step(op.step, tuple(
        gate.Operand(leaves[term.operand.source_id] if isinstance(term.operand, motor.Artifact)
                     else term.operand.step, term.sign)
        for term in op.terms
    )) for op in plan.operations)
    final = plan.operations[-1]
    _require(final.start == 0 and final.end > 0 and final.sample_rate == 44100 and final.channels == ("L", "R"),
             "unsupported_geometry", "operation", "gate V1 requires full 44.1 kHz stereo scope")
    operation = gate.Operation(
        song_id=run.song_id, run_id=run.run_id, attempt_id=attempt, candidate_id=candidate.id,
        engine=branch.value, estimate_role="instrumental" if branch is motor.Engine.SDV else "vocal",
        recipe_revision=_RECIPE_REVISION + candidate.recipe_id, provider_pass_id=origin.pass_id,
        configuration=config, mix=mix, provider_input=provider_input, steps=steps,
        frame_count=final.end, sample_rate=final.sample_rate, channels=final.channels,
    )
    return PreparedRoute(plan, operation)


def diagnostic_direct(operation: gate.Operation, mix: gate.Artifact, stem: gate.Artifact,
                      frames: int) -> None:
    """Validate a hypothetical B operation without preparing an executable route."""
    issue = gate._problem(operation)
    if issue:
        raise ValueError(issue)
    expected = (gate.Operand(mix, 1), gate.Operand(stem, -1))
    slot = "instrumental" if operation.engine == "SDV" else "vocals"
    if (operation.recipe_revision != _RECIPE_REVISION + "direct"
            or operation.configuration.family not in {f.value for f in motor.COMPLEMENTS}
            or operation.configuration.native_stem != slot
            or operation.frame_count != frames or operation.mix != mix
            or operation.provider_input != mix or len(operation.steps) != 1
            or operation.steps[0].operands != expected or mix.id == stem.id):
        raise ValueError("direct diagnostic does not match the exact operands, role or geometry")
