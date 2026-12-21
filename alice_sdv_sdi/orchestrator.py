"""Build song-scoped candidates and delegate independent synthetic decisions."""

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Iterable

from .engines import (
    COMPLEMENTS, RECIPES, Assessment, Candidate, Decision, Engine, MATAReference,
    ModelRun, Policy, Role, Run, Stem, SyntheticEvidence, decide_sdi, decide_sdv,
    operations_for,
)


@dataclass(frozen=True)
class DerivationReference:
    """Supplied semantic evidence for the result of a recipe on these exact stems."""

    origin: ModelRun
    recipe_id: str
    stems: tuple[Stem, ...]
    reference: str


@dataclass(frozen=True)
class Omission:
    origin: ModelRun
    reason: str
    engine: Engine | None = None
    recipe_id: str | None = None
    slot: str | None = None


@dataclass(frozen=True)
class Catalog:
    run: Run
    sdv: tuple[Assessment, ...]
    sdi: tuple[Assessment, ...]
    omissions: tuple[Omission, ...]


@dataclass(frozen=True)
class BranchInput:
    policy: Policy | None = None
    synthetic_evidence: tuple[SyntheticEvidence, ...] = ()
    mata: tuple[MATAReference, ...] = ()


@dataclass(frozen=True)
class SongDecision:
    sdv: Decision
    sdi: Decision


def _origin_key(origin: ModelRun) -> tuple:
    return (origin.pass_id, origin.family.value, origin.provider, origin.model,
            origin.checkpoint, origin.version, origin.config_sha256, origin.add_opt2)


def _candidate_id(origin: ModelRun, engine: Engine, recipe: str,
                  stems: tuple[Stem, ...], semantics: str | None) -> str:
    run = origin.run
    payload = (run.song_id, run.run_id, run.mix.source_id, run.mix.read.sha256,
               _origin_key(origin), engine.value, recipe, semantics,
               [(stem.slot, stem.role.value, stem.artifact.source_id, stem.artifact.read.sha256,
                 stem.semantics_ref) for stem in stems])
    encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return "route-v1-" + sha256(encoded).hexdigest()


def build_catalog(run: Run, model_runs: Iterable[ModelRun], stems: Iterable[Stem], *,
                  derivations: Iterable[DerivationReference] = ()) -> Catalog:
    """Plan only complete routes; reject ambiguity instead of guessing slots."""
    registered = set(model_runs)
    by_origin = defaultdict(lambda: defaultdict(set))
    references = defaultdict(set)
    plans: dict[Engine, list[Assessment]] = {Engine.SDV: [], Engine.SDI: []}
    omissions = set()

    for stem in set(stems):
        if stem.origin not in registered:
            omissions.add(Omission(stem.origin, "stem origin is not registered", slot=stem.slot))
        elif stem.origin.run == run:
            by_origin[stem.origin][stem.slot].add(stem)
    for record in derivations:
        if (isinstance(record.reference, str) and record.reference.strip()
                and len(record.stems) == len(set(record.stems))
                and all(stem.origin == record.origin for stem in record.stems)):
            references[record.origin, record.recipe_id, frozenset(record.stems)].add(record.reference)

    def plan(origin: ModelRun, engine: Engine, recipe_id: str,
             operands: tuple[Stem, ...], semantic_ref: str | None = None) -> None:
        if any(not isinstance(stem.role, Role) for stem in operands):
            omissions.add(Omission(origin, "stem lacks registered semantics", engine, recipe_id))
            return
        candidate = Candidate(_candidate_id(origin, engine, recipe_id, operands, semantic_ref),
                              recipe_id, origin, operands, semantic_ref)
        assessment = operations_for(engine, run, candidate)
        if assessment.operations:
            plans[engine].append(assessment)
        else:
            omissions.add(Omission(origin, assessment.reason, engine, recipe_id,
                                   operands[0].slot if recipe_id == "direct" else None))

    for origin in registered:
        if origin.run != run:
            omissions.add(Omission(origin, "model run does not refer to the requested run and Mix"))
            continue
        if origin.family in COMPLEMENTS:
            slots = by_origin.get(origin, {})
            if not slots:
                omissions.add(Omission(origin, "no registered stems for complementary model"))
            for slot in slots:
                options = slots[slot]
                if len(options) != 1:
                    omissions.add(Omission(origin, "ambiguous stem slot", recipe_id="direct", slot=slot))
                    continue
                stem, = options
                engine = {Role.INSTRUMENTAL: Engine.SDV, Role.VOCAL: Engine.SDI}.get(stem.role)
                if engine is None:
                    omissions.add(Omission(origin, "no complete component semantics for either motor",
                                           recipe_id="direct", slot=slot))
                    continue
                plan(origin, engine, "direct", (stem,))
            continue

        for recipe in RECIPES:
            if recipe.family is not origin.family:
                continue
            operands = []
            missing = False
            for slot, _, role in recipe.terms:
                if role is None:  # Mix is supplied by Run; never substitute a stem.
                    continue
                options = by_origin.get(origin, {}).get(slot, ())
                if len(options) != 1:
                    omissions.add(Omission(origin, "ambiguous stem slot" if options else "missing stem slot",
                                           recipe.engine, recipe.id, slot))
                    missing = True
                    continue
                stem, = options
                operands.append(stem)
            if missing:
                continue
            semantic_ref = None
            if len(recipe.terms) > 1:
                choices = references.get((origin, recipe.id, frozenset(operands)), ())
                if len(choices) != 1:
                    omissions.add(Omission(origin, "ambiguous derived semantic reference" if choices
                                           else "missing derived semantic reference", recipe.engine, recipe.id))
                    continue
                semantic_ref, = choices
            plan(origin, recipe.engine, recipe.id, tuple(operands), semantic_ref)

    def sorted_plans(engine: Engine) -> tuple[Assessment, ...]:
        return tuple(sorted(plans[engine], key=lambda item: item.candidate.id))

    def omission_key(item: Omission) -> str:
        origin_run = item.origin.run
        return json.dumps((_origin_key(item.origin), origin_run.song_id, origin_run.run_id,
                           origin_run.mix.source_id, origin_run.mix.read.sha256, repr(origin_run.mix.read),
                           item.engine, item.recipe_id, item.slot, item.reason))

    return Catalog(run, sorted_plans(Engine.SDV), sorted_plans(Engine.SDI),
                   tuple(sorted(omissions, key=omission_key)))


def policy_for(catalog: Catalog, engine: Engine, preferred_ids: Iterable[str], reference: str) -> Policy:
    """Resolve exact branch IDs; invalid IDs raise rather than dropping policy."""
    if engine is not Engine.SDV and engine is not Engine.SDI:
        raise ValueError("unknown engine")
    assessments = catalog.sdv if engine is Engine.SDV else catalog.sdi
    by_id = {item.candidate.id: item.candidate for item in assessments}
    ids = tuple(preferred_ids)
    if len(set(ids)) != len(ids) or any(candidate_id not in by_id for candidate_id in ids):
        raise ValueError("policy contains duplicate or unknown candidate IDs for this branch")
    return Policy(engine, catalog.run, tuple(by_id[candidate_id] for candidate_id in ids), reference)


def orchestrate(catalog: Catalog, *, sdv: BranchInput = BranchInput(),
                sdi: BranchInput = BranchInput()) -> SongDecision:
    """Forward each branch's evidence and policy to its existing selector."""
    return SongDecision(
        decide_sdv(catalog.run, tuple(item.candidate for item in catalog.sdv),
                   synthetic_evidence=sdv.synthetic_evidence, policy=sdv.policy, mata=sdv.mata),
        decide_sdi(catalog.run, tuple(item.candidate for item in catalog.sdi),
                   synthetic_evidence=sdi.synthetic_evidence, policy=sdi.policy, mata=sdi.mata),
    )
