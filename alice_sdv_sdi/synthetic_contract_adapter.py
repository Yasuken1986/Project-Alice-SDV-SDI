"""Read H2 and H3 JSON records for one explicit, in-memory DSP trial."""
from dataclasses import dataclass, field
import hashlib
import json
import re

import numpy as np

from .synthetic_consensus_dsp import SyntheticResult, SyntheticStem, Weights, evaluate_synthetic


_PLAN_FLAGS = ("sha256", "s06", "execution_authorized", "generation_authorized")
_BRANCHES = {
    "SDV": ("rr_b", "rr-b", "mt_9", "MVSEP Reverb Removal", "B", "instrum",
            "instrumental_estimate", "INSTRUMENTAL_ESTIMATE"),
    "SDI": ("k_e", "k-e", "mt_8", "MVSEP Karaoke", "E", "vocals-full",
            "full_vocal_estimate", "FULL_VOCAL_ESTIMATE"),
}
_FAMILIES = {"mt_171": "BS-Roformer", "mt_163": "BS PolarFormer",
             "mt_4": "Mel-Band RoFormer", "mt_189": "SubRoformer"}


@dataclass(frozen=True)
class Trial:
    branch: str
    status: str
    reason: str
    review_decision: str | None = None
    alternatives: tuple[str, ...] = ()
    plan_sha256: str | None = None
    graph_sha256: str | None = None
    operands: tuple[dict, ...] = ()
    result: SyntheticResult | None = field(default=None, repr=False)
    provisioning_status: str = field(default="HOST_NOT_CONNECTED", init=False)
    execution_status: str = field(default="NOT_AUTHORIZED", init=False)
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


class _MissingEvidence(ValueError):
    pass


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _evidence(condition, reason):
    if not condition:
        raise _MissingEvidence(reason)


def _text(value):
    return type(value) is str and bool(value.strip())


def _digest(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _sha(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def fixture_sha256(samples):
    """Hash the synthetic FLOAT64 little-endian L/R frames, not an audio container."""
    _require(type(samples) is np.ndarray and samples.ndim == 2 and samples.shape[0] > 0
             and samples.shape[1] == 2 and samples.dtype.kind == "f"
             and samples.dtype.itemsize in (4, 8) and np.isfinite(samples).all(),
             "expected finite stereo FLOAT32/FLOAT64 fixture")
    return hashlib.sha256(samples.astype("<f8", copy=False).tobytes(order="C")).hexdigest()


def _artifact(value):
    _require(type(value) is dict and set(value) == {"id", "sha256", "immutable_ref"}
             and _text(value["id"]) and _text(value["immutable_ref"]), "invalid artifact identity")
    _evidence(_digest(value["sha256"]), "missing valid artifact SHA-256")
    return value


def _source(branch, spec, record, source, mix, frames, *, base):
    _, _, base_model, base_family, base_slot, native_slot, graph_role, scope = spec
    artifact = _artifact(source["artifact"])
    config = source["configuration"]
    provenance, declaration = record["provenance"], record["declaration"]
    _evidence(type(provenance) is dict and provenance.get("status") == "DECLARED"
              and type(declaration) is dict and _text(declaration.get("semantics_ref")),
              "missing declared provenance or semantic evidence")
    model = source["model_id"]
    expected_family = base_family if base else _FAMILIES.get(model)
    plan_family = "Reverb Removal" if base and branch == "SDV" else expected_family
    expected_role = ("vocal" if base else "vocals") if branch == "SDI" else "instrumental"
    native = config["native_stem"]
    _require(expected_family is not None and config["family"] == expected_family
             and config["model"] == model and source["role"] == graph_role
             and (model == base_model and source["slot"] == base_slot and native == native_slot
                  if base else source["slot"] == native == expected_role),
             "graph source model, family, role or slot does not belong to the branch")
    _require(source["provider_input"] == mix and source["channels"] == ["L", "R"]
             and _sha(source["interval"]) == _sha([0, frames]), "source Mix or coverage differs from graph")
    _require((record["source_id"], record["sha256"], record["family"], record["role"])
             == (artifact["id"], artifact["sha256"], plan_family, expected_role)
             and (declaration.get("model_id"), declaration.get("sha256"), declaration.get("mix_sha256"),
                  declaration.get("semantic_scope")) == (model, artifact["sha256"], mix["sha256"], scope)
             and record["slot"] in (None, native) and (not base or record["slot"] == native),
             "plan operand contradicts graph identity, role or declared scope")
    exact = {"provider": config["provider"], "pass_id": source["pass_id"],
             "checkpoint": config["checkpoint"], "version": config["version"],
             "provenance_ref": source["provenance_ref"], "config_sha256": config["effective_config_sha256"]}
    _evidence(all(map(_text, (*exact.values(), config["path_revision"], native)))
              and _digest(exact["config_sha256"]) and all(_text(provenance.get(k)) for k in exact),
              "source provenance is incomplete")
    _require(all(provenance[k] == v for k, v in exact.items())
             and provenance.get("model_id") in (None, model)
             and provenance.get("slot") in (None, native)
             and (base or provenance.get("slot") == native)
             and provenance.get("semantics_ref") in (None, declaration["semantics_ref"]),
             "plan provenance contradicts the graph")
    return {"branch": branch, "artifact": dict(artifact), "model_id": model, "graph_role": graph_role,
            "semantic_scope": scope, "semantics_ref": declaration["semantics_ref"],
            "configuration": dict(config), "pass_id": source["pass_id"],
            "provenance_ref": source["provenance_ref"], "provenance_status": "DECLARED",
            "interval": (0, frames), "channels": ("L", "R")}


def _node(id_, kind, inputs, nums=(), den=None):
    return {"id": id_, "kind": kind, "inputs": list(inputs), "numerators": list(nums), "denominator": den}


def _bind(branch, song, plan, graph, selected):
    spec = _BRANCHES[branch]
    _, route, *_ = spec
    _require(type(graph) is dict and set(graph) == {
        "contract_version", "song_id", "run_id", "attempt_id", "engine", "mix",
        "frame_count", "sample_rate", "channels", "base_recipe", "base", "weights", "steps",
    }, "expected exact V2 graph fields")
    mix = _artifact(graph["mix"])
    frames = graph["frame_count"]
    _require(type(frames) is int and frames > 0 and type(graph["contract_version"]) is int
             and graph["contract_version"] == 2 and graph["sample_rate"] == 44100
             and graph["channels"] == ["L", "R"] and all(map(_text, (graph["run_id"], graph["attempt_id"])))
             and (graph["engine"], graph["song_id"], graph["base_recipe"]) == (branch, song, route),
             "invalid V2 graph scope")
    core = {key: value for key, value in plan.items() if key not in _PLAN_FLAGS}
    _require(plan["schema"] == "alice-assisted-plan-v1" and plan["sha256"] == _sha(core) == selected
             and all(plan[k] is False for k in _PLAN_FLAGS[2:])
             and (plan["branch"], plan["song_id"], plan["base_route"], plan["mix_sha256"])
             == (branch, song, route, mix["sha256"])
             and _sha(plan["scope"]) == _sha({"start_frame": 0, "end_frame": frames, "channels": ["L", "R"]}),
             "plan fingerprint or scope contradicts the graph")
    _require(type(graph["base"]) is list and len(graph["base"]) == 1
             and type(plan["auxiliaries"]) is list and len(plan["auxiliaries"]) <= 1,
             "only a direct base and at most one active auxiliary are represented by H2")
    operands = [_source(branch, spec, plan["base"], graph["base"][0], mix, frames, base=True)]
    weights, config = graph["weights"], plan["configuration"]
    dsp_config = "BASE_ONLY"
    nums, den = (1,), 1
    if weights is None:
        _require(not plan["auxiliaries"] and config == {"method": "BASE_ONLY", "parameters": {}}
                 and plan["reviewed_contrast"] is None, "base-only plan differs from its graph")
    else:
        terms = weights["auxiliaries"]
        _require(type(terms) is list and len(terms) == len(plan["auxiliaries"]) == 1,
                 "H2 cannot represent this graph's auxiliary membership")
        aux = _source(branch, spec, plan["auxiliaries"][0], terms[0]["source"], mix, frames, base=False)
        operands.append(aux)
        nums, den = (weights["base_numerator"], terms[0]["numerator"]), weights["denominator"]
        _require(all(type(n) is int and n > 0 for n in (*nums, den)) and sum(nums) == den,
                 "invalid active rational coefficients")
        _require(config["method"] == "ANCHORED_LINEAR_EXPERIMENT_V1"
                 and _sha(config["parameters"]) == _sha(dict(base_numerator=nums[0], auxiliary_numerator=nums[1],
                                                             denominator=den))
                 and type(config["fixed_conditions"]) is dict and bool(config["fixed_conditions"])
                 and type(plan["reviewed_contrast"]) is dict and bool(plan["reviewed_contrast"]),
                 "exact coefficients and reviewed conditions are required")
        dsp_config = Weights(nums[0], den, ((aux["model_id"], nums[1]),))
    originals = (mix, *(op["artifact"] for op in operands))
    _require(all(len(set(a[key] for a in originals)) == len(originals) for key in mix),
             "duplicate artifact identity, hash or immutable reference")
    ids = [a["id"] for a in originals[1:]]
    op = "PROPOSE_SINGLE_AUXILIARY_ESTIMATE" if weights else "BASE_ESTIMATE"
    _require(plan["steps"] == [{"operation": op, "operands": ids},
                                {"operation": "SUBTRACT_ESTIMATE_FROM_MIX", "operands": ["ORIGINAL_MIX", "ESTIMATE"]}],
             "plan changes the operation or operand order")
    leaves = ["source:" + id_ for id_ in ids]
    steps = [_node("mix", "ORIGINAL_MIX", [mix["id"]])]
    steps += [_node(leaf, "ORIGINAL_STEM", [id_]) for leaf, id_ in zip(leaves, ids, strict=True)]
    steps.append(_node("base", "BASE_RECIPE", leaves[:1], [1], 1))
    if weights:
        steps.append(_node("estimate", "WEIGHTED_ESTIMATE", ["base", leaves[1]], nums, den))
    steps.append(_node("subtract", "MIX_MINUS_ESTIMATE", ["mix", "estimate" if weights else "base"]))
    _require(_sha(graph["steps"]) == _sha(steps), "graph changes the operation, coefficients or operand order")
    return mix, frames, tuple(operands), dsp_config


def evaluate_trial(report, *, branch, plan_sha256=None, graph=None, mix=None, stems=None, evidence=None):
    """Never call H5/H6 or S06. Resolve only one explicitly requested synthetic operation."""
    context = {}
    try:
        _require(branch in _BRANCHES and report["schema"] == "alice-assisted-evaluation-v1"
                 and _text(report["song_id"])
                 and report["execution_authorized"] is report["generation_authorized"] is False,
                 "expected a nonauthorizing H2 evaluation report")
        review = report["branches"][branch]
        decision = review["decision"]
        _require(decision in ("SELECT_FOR_REVIEW", "PRESENT_ALTERNATIVES", "ABSTAIN"),
                 "unknown H2 review decision")
        base, proposed = review["base_plan"], review["review_plans"]
        _require(type(proposed) is list, "invalid H2 alternatives")
        base_items = [base] if base is not None else []
        items = base_items + (proposed if decision != "ABSTAIN" else [])
        choices = tuple(item["sha256"] for item in items)
        _require(all(map(_digest, choices)) and len(set(choices)) == len(choices),
                 "ambiguous or invalid plan fingerprints")
        context.update(review_decision=decision, alternatives=choices)
        if plan_sha256 is None:
            return Trial(branch, "PRESENT_ALTERNATIVES" if decision != "ABSTAIN" and proposed else "ABSTAIN",
                         "no explicit trial requested", **context)
        _require(plan_sha256 in choices and graph is not None and mix is not None and stems is not None,
                 "requested plan, graph or synthetic arrays unavailable")
        plan = items[choices.index(plan_sha256)]
        _require((plan is base and plan["auxiliaries"] == []) or (plan is not base and len(plan["auxiliaries"]) == 1),
                 "base and reviewed auxiliary plans must remain distinct")
        mix_id, frames, operands, config = _bind(branch, report["song_id"], plan, graph, plan_sha256)
        graph_sha = _sha(graph)
        context.update(plan_sha256=plan_sha256, graph_sha256=graph_sha, operands=operands)
        _evidence(type(evidence) is dict
                  and (evidence.get("domain"), evidence.get("plan_sha256"), evidence.get("graph_sha256"))
                  == ("SYNTHETIC", plan_sha256, graph_sha),
                  "no applicable synthetic evidence for this exact binding")
        refs = evidence.get("references")
        artifacts = (mix_id, *(op["artifact"] for op in operands))
        _evidence(type(refs) is dict and set(refs) == {a["id"] for a in artifacts}
                  and all(map(_text, refs.values())), "fixture evidence is missing for one or more operands or the Mix")
        _require(type(stems) is dict and set(stems) == {a["id"] for a in artifacts[1:]},
                 "synthetic arrays do not match exact operand membership")
        _require(fixture_sha256(mix) == mix_id["sha256"] and mix.shape[0] == frames,
                 "Mix fixture hash or frame count differs")
        bound = []
        for index, op in enumerate(operands):
            id_ = op["artifact"]["id"]
            stem = stems[id_]
            _require(type(stem) is SyntheticStem and
                     (stem.artifact_id, stem.mix_fixture_id, stem.branch, stem.model_id)
                     == (id_, mix_id["id"], branch, op["model_id"]),
                     "synthetic operand does not match its graph identity, model or branch")
            _require(fixture_sha256(stem.samples) == op["artifact"]["sha256"], "stem fixture hash differs")
            # H2/H3 use artifact IDs; H8.1 uses a local alias for the required base only.
            if index == 0:
                stem = SyntheticStem(_BRANCHES[branch][0], stem.mix_fixture_id, branch, stem.model_id,
                                     stem.role, stem.samples)
            bound.append(stem)
        result = evaluate_synthetic(mix, mix_fixture_id=mix_id["id"], branch=branch, base=bound[0],
                                    auxiliaries=tuple(bound[1:]), configuration=config)
        _require(result.status == "SYNTHETIC_CALCULATED", result.reason or "synthetic calculation unavailable")
        context["operands"] = tuple(op | {"fixture_evidence_ref": refs[op["artifact"]["id"]],
                                         "validation_status": "SYNTHETIC_ONLY"} for op in operands)
        return Trial(branch, "CALCULABLE", "synthetic arithmetic only", result=result, **context)
    except _MissingEvidence as exc:
        return Trial(branch, "ABSTAIN", str(exc), **context)
    except (AttributeError, FloatingPointError, KeyError, OverflowError, TypeError, ValueError) as exc:
        return Trial(branch, "BLOCKED", str(exc), **context)
