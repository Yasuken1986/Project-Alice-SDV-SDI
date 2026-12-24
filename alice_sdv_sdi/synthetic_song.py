"""Song-scoped catalog and synthetic trials. No operational handoff."""
from dataclasses import dataclass, field

from . import orchestrator as song
from .engines import Run, decide_sdi, decide_sdv
from .synthetic_dual import BranchInput, evaluate_dual
from .synthetic_dual_host import TrustedBranchInput, start_dual_synthetic_host
from .synthetic_host import HostSettings
from .synthetic_trust_boundary import TrustTrial, _graph_json


@dataclass(frozen=True, slots=True)
class SongBranch:
    review: TrustedBranchInput
    planning: song.BranchInput = song.BranchInput()


@dataclass(frozen=True, slots=True)
class SongResult:
    catalog: song.Catalog
    sdv: "BranchResult | None"
    sdi: "BranchResult | None"
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


@dataclass(frozen=True, slots=True)
class BranchResult:
    decision: song.Decision | None
    synthetic: TrustTrial
    candidate_ids: tuple[str, ...] = ()
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


def _matches(candidate, recipe, source, record):
    if candidate.recipe_id != recipe or len(candidate.stems) != 1:
        return False
    stem, = candidate.stems
    origin = candidate.origin
    config = source.configuration
    mode = None if origin.add_opt2 is None else str(origin.add_opt2)
    return (
        stem.role is source.role and stem.slot == source.slot
        and stem.semantics_ref == record["declaration"]["semantics_ref"]
        and stem.artifact.source_id == source.artifact.id
        and stem.artifact.read.sha256 == source.artifact.sha256
        and (origin.pass_id, origin.provider, origin.model, origin.family.value,
             origin.checkpoint, origin.version, origin.config_sha256, mode)
        == (source.pass_id, config.provider, source.model_id, config.family,
            config.checkpoint, config.version, config.effective_config_sha256, config.mode)
    )


def _link(decision, inputs):
    """Join existing leaves only. H8.2 checks the plan/graph and array binding."""
    graph, run = inputs.graph, decision.run
    if (graph.engine, graph.song_id, graph.run_id, graph.mix.id, graph.mix.sha256,
        graph.frame_count, graph.sample_rate) != (
            decision.engine.value, run.song_id, run.run_id, run.mix.source_id,
            run.mix.read.sha256, run.mix.read.completed_frames, run.mix.read.sample_rate):
        raise ValueError("different song scope")
    review = inputs.report["branches"][decision.engine.value]
    plan, = (p for p in (review["base_plan"], *review["review_plans"])
             if p is not None and p["sha256"] == inputs.plan_sha256)
    base, = graph.base
    leaves = [(graph.base_recipe, base, plan["base"])]
    if graph.weights is not None:
        aux, = graph.weights.auxiliaries
        record, = plan["auxiliaries"]
        leaves.append(("direct", aux.source, record))
    ids = []
    for recipe, source, record in leaves:
        item, = (a for a in decision.assessments if _matches(a.candidate, recipe, source, record))
        if item.state != "SYNTHETIC_ADMISSIBLE":
            raise ValueError("missing individual fixture evidence")
        ids.append(item.candidate.id)
    return tuple(ids)


def start_song_host(settings: HostSettings):
    """Install H8.6 once. Its explicit preflight can call S06, so only preview there."""
    preview = start_dual_synthetic_host(settings)

    def branch(catalog, slot, decide, request):
        if request is None:
            return None
        decision = None

        def blocked(reason):
            return BranchResult(decision, TrustTrial("BLOCKED", reason))

        try:
            if type(request) is not SongBranch or type(request.planning) is not song.BranchInput:
                return blocked("INVALID_BRANCH_REQUEST")
            planning = request.planning
            candidates = tuple(a.candidate for a in getattr(catalog, slot))
            decision = decide(catalog.run, candidates, policy=planning.policy,
                              synthetic_evidence=planning.synthetic_evidence, mata=planning.mata)
            inputs = request.review
            if type(inputs) is not TrustedBranchInput or inputs.report["song_id"] != decision.run.song_id:
                return blocked("REPORT_SCOPE_MISMATCH")
            if inputs.evidence is not None or inputs.approval is not None:
                return blocked("RECEIPTS_OUTSIDE_SYNTHETIC_SCOPE")
            if inputs.plan_sha256 is None:
                result = preview(**{slot: TrustedBranchInput(inputs.report)})
                return BranchResult(decision, getattr(result, slot))

            try:
                from .consensus_graph import Graph
                from . import operational_provisioning  # noqa: F401
            except ImportError:
                return blocked("ORIGINAL_CONTRACTS_UNAVAILABLE")
            if type(inputs.graph) is not Graph:
                return blocked("ORIGINAL_GRAPH_REQUIRED")
            ids = _link(decision, inputs)
            prepared = BranchInput(inputs.report, inputs.plan_sha256, _graph_json(inputs.graph),
                                   inputs.mix, inputs.stems, inputs.fixture_evidence)
            trial = getattr(evaluate_dual(**{slot: prepared}), slot)
            return BranchResult(decision, TrustTrial("BLOCKED", "NO_INVENTORY_NO_PREFLIGHT", trial), ids)
        except (TypeError, ValueError, LookupError, AttributeError, OverflowError):
            return blocked("INVALID_OR_UNVERIFIED_SONG_BINDING")

    def evaluate(run: Run, model_runs, stems, *, derivations=(),
                 sdv: SongBranch | None = None, sdi: SongBranch | None = None):
        catalog = song.build_catalog(run, model_runs, stems, derivations=derivations)
        return SongResult(catalog, branch(catalog, "sdv", decide_sdv, sdv),
                          branch(catalog, "sdi", decide_sdi, sdi))

    return evaluate
