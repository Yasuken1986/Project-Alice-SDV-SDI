"""S06 V2 consensus metadata and a scalar arithmetic reference. No audio I/O."""
from dataclasses import asdict, dataclass, field
import hashlib
import json
import math

from . import compatibility_gate as gate
from .assisted_planner import CATALOG
from .engines import RECIPES, Role


@dataclass(frozen=True)
class Source:
    artifact: gate.Artifact
    model_id: str
    role: Role
    slot: str
    configuration: gate.Configuration
    provider_input: gate.Artifact | None
    pass_id: str | None
    provenance_ref: str | None
    interval: tuple[int, int]
    channels: tuple[str, str] = ("L", "R")


@dataclass(frozen=True)
class WeightedSource:
    source: Source
    numerator: int


@dataclass(frozen=True)
class Weights:
    base_numerator: int
    denominator: int
    auxiliaries: tuple[WeightedSource, ...]


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    inputs: tuple[str, ...]
    numerators: tuple[int, ...] = ()
    denominator: int | None = None


@dataclass(frozen=True)
class Graph:
    song_id: str
    run_id: str
    attempt_id: str
    engine: str
    mix: gate.Artifact
    frame_count: int
    sample_rate: int
    channels: tuple[str, str]
    base_recipe: str
    base: tuple[Source, ...]
    weights: Weights | None
    steps: tuple[Node, ...]
    contract_version: int = 2

    @property
    def sha256(self) -> str:
        raw = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(raw.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class GraphDecision:
    graph_sha256: str | None
    evidence_decision: gate.Decision
    generation_authorized: bool = field(default=False, init=False)
    execution_authorized: bool = field(default=False, init=False)

    @property
    def status(self) -> gate.Status:
        return self.evidence_decision.status

    @property
    def subtraction_status(self) -> gate.Status:
        # A local positive finding on the final node cannot bypass its dependencies.
        return self.status


_BASES = {"SDV": ("mt_9", "rr-b", "rr-a-minus-d", Role.INSTRUMENTAL),
          "SDI": ("mt_8", "k-e", "k-c-plus-d", Role.VOCAL)}
_RECIPES = {recipe.id: recipe for recipe in RECIPES}


def _float_weight(numerator, denominator):
    value = numerator / denominator
    if not math.isfinite(value) or (numerator > 0 and value == 0.0):
        raise ValueError("coefficient is not representable as a positive finite FLOAT64")
    return value


def _weights(weights):
    if weights is None:
        return None
    if (type(weights) is not Weights or type(weights.denominator) is not int
            or weights.denominator <= 0 or type(weights.base_numerator) is not int
            or weights.base_numerator <= 0 or type(weights.auxiliaries) is not tuple):
        raise ValueError("invalid denominator, base weight or auxiliary structure")
    for term in weights.auxiliaries:
        if type(term) is not WeightedSource or type(term.numerator) is not int or term.numerator < 0:
            raise ValueError("auxiliary numerator must be a nonnegative integer")
    active = tuple(term for term in weights.auxiliaries if term.numerator)
    nums = (weights.base_numerator,) + tuple(term.numerator for term in active)
    if sum(nums) != weights.denominator:
        raise ValueError("sum of numerators must equal the denominator")
    for num in nums:
        _float_weight(num, weights.denominator)
    return Weights(weights.base_numerator, weights.denominator, active) if active else None


def _source(source, frames):
    if (type(source) is not Source or type(source.artifact) is not gate.Artifact
            or not gate._artifact(source.artifact) or type(source.configuration) is not gate.Configuration
            or not gate._text(source.slot)
            or type(source.interval) is not tuple or any(type(i) is not int for i in source.interval)
            or source.interval != (0, frames) or source.channels != ("L", "R")):
        raise ValueError("invalid source identity, configuration or full L/R scope")
    if source.configuration.model != source.model_id:
        raise ValueError("configuration model must match the source model ID")


def _leaf(source):
    return "source:" + source.artifact.id


def build(*, song_id, run_id, attempt_id, engine, mix, frame_count, base_recipe, base,
          weights=None) -> Graph:
    """Normalize zero terms and fix the order of an exact V2 graph."""
    if (not all(map(gate._text, (song_id, run_id, attempt_id, engine, base_recipe)))
            or engine not in _BASES or type(mix) is not gate.Artifact or not gate._artifact(mix)
            or type(frame_count) is not int or frame_count <= 0 or type(base) is not tuple):
        raise ValueError("invalid graph identity or frame count")
    model, direct, derived, role = _BASES[engine]
    if base_recipe not in (direct, derived):
        raise ValueError("base recipe belongs to a different branch or is unsupported")
    recipe = _RECIPES[base_recipe]
    if len(recipe.terms) != len(base):
        raise ValueError("wrong number of base operands")
    for source, (slot, _, expected_role) in zip(base, recipe.terms):
        _source(source, frame_count)
        if (source.model_id != model or source.role is not expected_role
                or source.slot != slot or source.configuration.family != recipe.family.value):
            raise ValueError("base operand does not match branch, recipe, family or role")
    weights = _weights(weights)
    aux = ()
    if weights is not None:
        for term in weights.auxiliaries:
            source = term.source
            _source(source, frame_count)
            family = CATALOG.get(source.model_id) if gate._text(source.model_id) else None
            if family is None or source.configuration.family != family[1] or source.role is not role:
                raise ValueError("auxiliary is outside the catalog or has an incompatible role")
        aux = tuple(sorted(weights.auxiliaries, key=lambda term: term.source.artifact.id))
        weights = Weights(weights.base_numerator, weights.denominator, aux)
    sources = base + tuple(term.source for term in aux)
    originals = (mix,) + tuple(source.artifact for source in sources)
    for attr in ("id", "sha256", "immutable_ref"):
        if len({getattr(artifact, attr) for artifact in originals}) != len(originals):
            raise ValueError("duplicate operands are not permitted")
    steps = [Node("mix", "ORIGINAL_MIX", (mix.id,))]
    steps.extend(Node(_leaf(source), "ORIGINAL_STEM", (source.artifact.id,)) for source in sources)
    steps.append(Node("base", "BASE_RECIPE", tuple(map(_leaf, base)),
                      tuple(sign for _, sign, _ in recipe.terms), 1))
    estimate = "base"
    if weights is not None:
        steps.append(Node("estimate", "WEIGHTED_ESTIMATE",
                          ("base",) + tuple(_leaf(term.source) for term in aux),
                          (weights.base_numerator,) + tuple(term.numerator for term in aux),
                          weights.denominator))
        estimate = "estimate"
    steps.append(Node("subtract", "MIX_MINUS_ESTIMATE", ("mix", estimate)))
    return Graph(song_id, run_id, attempt_id, engine, mix, frame_count, 44100, ("L", "R"),
                 base_recipe, base, weights, tuple(steps))


def _rebuild(graph, weights):
    return build(song_id=graph.song_id, run_id=graph.run_id, attempt_id=graph.attempt_id,
                 engine=graph.engine, mix=graph.mix, frame_count=graph.frame_count,
                 base_recipe=graph.base_recipe, base=graph.base, weights=weights)


def _canonical(graph):
    if type(graph) is not Graph:
        raise ValueError("not a V2 graph")
    expected = _rebuild(graph, graph.weights)
    if graph != expected or graph.sha256 != expected.sha256:
        raise ValueError("not a canonical V2 graph")
    return expected


def base_alternative(graph: Graph) -> Graph:
    """The base alone is a different operation with its own evidence scope."""
    return _rebuild(_canonical(graph), None)


def _provenance_issue(graph):
    sources = graph.base + (() if graph.weights is None else tuple(
        term.source for term in graph.weights.auxiliaries))
    for source in sources:
        config = source.configuration
        if (not all(map(gate._text, (source.pass_id, source.provenance_ref, config.provider,
                                     config.model, config.version, config.checkpoint,
                                     config.path_revision, config.native_stem)))
                or not gate._digest(config.effective_config_sha256)):
            return "incomplete source provenance"
        if source.provider_input != graph.mix:
            return "provider input is not bound to the original Mix"
    # A and D (or C and D) must be from the same execution/configuration.
    if len(graph.base) > 1:
        left, right = graph.base
        a, b = asdict(left.configuration), asdict(right.configuration)
        a.pop("native_stem")
        b.pop("native_stem")
        if left.pass_id != right.pass_id or a != b:
            return "derived base does not identify a single pass and configuration"
    return None


def evaluate(graph: Graph) -> GraphDecision:
    """Evaluate V2 with no operational verifier installed by default."""
    return _evaluate_with_verifier(graph, verifier=None)


def _evaluate_with_verifier(graph: Graph, *, verifier) -> GraphDecision:
    """Internal host hook; never pass a callback or records from request data."""
    digest = None
    try:
        digest = _canonical(graph).sha256
        reason = _provenance_issue(graph)
    except (AttributeError, TypeError, ValueError, OverflowError) as exc:
        reason = f"invalid V2 graph: {exc}"
    if reason is not None:
        decision = gate.Decision(gate.Status.ABSTENTION, graph, (), (), (), reason)
    else:
        decision = gate._evaluate_validated(graph, verifier=verifier)
    return GraphDecision(digest, decision)


def _reference_frame(graph: Graph, scalars: dict[str, tuple[float, float]]) -> tuple[float, float]:
    """Reference arithmetic for synthetic fixtures, not a renderer or authorization."""
    values = {}
    for step in graph.steps:
        if step.kind in ("ORIGINAL_MIX", "ORIGINAL_STEM"):
            pair = scalars[step.inputs[0]]
            if (type(pair) is not tuple or len(pair) != 2
                    or any(type(x) is not float or not math.isfinite(x) for x in pair)):
                raise ValueError("expected finite L/R FLOAT64 scalars")
        elif step.kind == "MIX_MINUS_ESTIMATE":
            left, right = map(values.__getitem__, step.inputs)
            pair = (left[0] - right[0], left[1] - right[1])
        else:
            # Ordinary binary64 products and additions in graph order, never downmix.
            sums = [0.0, 0.0]
            for key, numerator in zip(step.inputs, step.numerators, strict=True):
                weight = (_float_weight(numerator, step.denominator)
                          if step.kind == "WEIGHTED_ESTIMATE" else float(numerator))
                for channel in (0, 1):
                    sums[channel] += weight * values[key][channel]
                    if not math.isfinite(sums[channel]):
                        raise OverflowError(f"{step.id}: non-finite intermediate")
            pair = tuple(sums)
        if not all(map(math.isfinite, pair)):
            raise OverflowError(f"{step.id}: non-finite result")
        values[step.id] = pair
    return values["subtract"]
