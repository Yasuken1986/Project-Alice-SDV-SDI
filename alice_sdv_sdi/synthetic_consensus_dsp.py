"""In-memory arithmetic for explicitly configured synthetic Prueba B fixtures."""
from dataclasses import dataclass, field

import numpy as np


_BASES = {"SDV": ("rr_b", "mt_9", "instrumental"), "SDI": ("k_e", "mt_8", "vocals-full")}
_AUX_ROLES = {"SDV": "instrumental-full", "SDI": "vocals-full"}
_MODELS = ("mt_171", "mt_4", "mt_163", "mt_189", "mt_81")


@dataclass(frozen=True)
class SyntheticStem:
    artifact_id: str
    mix_fixture_id: str
    branch: str
    model_id: str
    role: str
    samples: np.ndarray = field(repr=False, compare=False)


@dataclass(frozen=True)
class Weights:
    """Base numerator and auxiliary numerators under one positive denominator."""
    base_numerator: int
    denominator: int
    auxiliaries: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class SyntheticResult:
    branch: str
    status: str
    reason: str | None
    alternatives: tuple[tuple[str, str], ...]
    method: str | None = None
    operand_ids: tuple[str, ...] = ()
    numerators: tuple[int, ...] = ()
    denominator: int | None = None
    estimate: np.ndarray | None = field(default=None, repr=False, compare=False)
    output: np.ndarray | None = field(default=None, repr=False, compare=False)
    base_only_output: np.ndarray | None = field(default=None, repr=False, compare=False)
    domain: str = field(default="SYNTHETIC", init=False)
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


def _stereo(samples):
    if (type(samples) is not np.ndarray or samples.ndim != 2
            or samples.shape[0] == 0 or samples.shape[1] != 2
            or samples.dtype.kind != "f" or samples.dtype.itemsize not in (4, 8)
            or not np.isfinite(samples).all()):
        raise ValueError("expected a finite FLOAT32/FLOAT64 array shaped (frames, 2) in L/R order")
    return samples.astype(np.float64, copy=False)


def _canonical_weights(weights):
    if (type(weights) is not Weights or type(weights.denominator) is not int
            or weights.denominator <= 0 or type(weights.base_numerator) is not int
            or weights.base_numerator <= 0 or type(weights.auxiliaries) is not tuple):
        raise ValueError("invalid common denominator, base numerator or auxiliary terms")
    terms = {}
    for term in weights.auxiliaries:
        if (type(term) is not tuple or len(term) != 2 or type(term[0]) is not str
                or term[0] not in _MODELS or term[0] in terms
                or type(term[1]) is not int or term[1] < 0):
            raise ValueError("invalid or duplicate auxiliary weight")
        terms[term[0]] = term[1]
    if weights.base_numerator + sum(terms.values()) != weights.denominator:
        raise ValueError("numerators must sum exactly to the denominator")
    active = {model: num for model, num in terms.items() if num}
    for num in (weights.base_numerator, *active.values()):
        if num / weights.denominator == 0.0:
            raise ValueError("positive coefficient underflows FLOAT64")
    return active


def evaluate_synthetic(mix, *, mix_fixture_id, branch, base, auxiliaries=(), configuration=None):
    """Run one caller-selected trial. None abstains; 'BASE_ONLY' requests the base.

    Labels identify test fixtures, not authentic artifacts, semantic evidence or approval.
    """
    if (branch not in _BASES or type(mix_fixture_id) is not str or not mix_fixture_id.strip()
            or type(auxiliaries) is not tuple):
        raise ValueError("invalid synthetic trial scope")
    mix = _stereo(mix)
    base_id, base_model, base_role = _BASES[branch]
    artifacts = {mix_fixture_id}
    available = {}

    def bind(stem, role):
        if (type(stem) is not SyntheticStem or stem.branch != branch
                or stem.mix_fixture_id != mix_fixture_id or type(stem.artifact_id) is not str
                or not stem.artifact_id.strip() or stem.artifact_id in artifacts):
            raise ValueError("stem has invalid, duplicate or cross-branch identity")
        if type(stem.role) is not str or stem.role != role:
            raise ValueError(f"{branch}: stem must explicitly declare role {role}")
        values = _stereo(stem.samples)
        if values.shape != mix.shape:
            raise ValueError("stem and Mix frame counts differ")
        artifacts.add(stem.artifact_id)
        return values

    if base is not None:
        if not isinstance(base, SyntheticStem) or (base.artifact_id, base.model_id) != (base_id, base_model):
            raise ValueError("wrong reference base for this branch")
        base_values = bind(base, base_role)
    for stem in auxiliaries:
        if (type(stem) is not SyntheticStem or stem.model_id not in _MODELS[:-1]
                or stem.model_id in available):
            raise ValueError("unknown, unavailable or duplicate auxiliary")
        available[stem.model_id] = (stem.artifact_id, bind(stem, _AUX_ROLES[branch]))

    alternatives = (("BASE_ONLY", "AVAILABLE" if base is not None else "NOT_AVAILABLE"),) + tuple(
        (model, ("NOT_AVAILABLE" if model not in available else "BASE_REQUIRED" if base is None
                 else "REQUIRES_EXPLICIT_WEIGHTS")) for model in _MODELS
    )
    if configuration is None:
        return SyntheticResult(branch, "ABSTAIN", "no explicit synthetic configuration", alternatives)
    if type(configuration) is str and configuration == "BASE_ONLY":
        active = {}
    else:
        active = _canonical_weights(configuration)
    if base is None or active.keys() - available.keys():
        missing = sorted(active.keys() - available.keys())
        reason = "reference base unavailable" if base is None else "requested auxiliary unavailable: " + ", ".join(missing)
        return SyntheticResult(branch, "ABSTAIN", reason, alternatives)
    ordered = sorted(active, key=lambda model: available[model][0])
    operands = (base_id, *(available[model][0] for model in ordered))
    numerators = (configuration.base_numerator, *(active[model] for model in ordered)) if active else (1,)
    denominator = configuration.denominator if active else 1
    with np.errstate(over="raise", invalid="raise"):
        if ordered:
            estimate = numerators[0] / denominator * base_values
            for model, num in zip(ordered, numerators[1:], strict=True):
                estimate += (num / denominator) * available[model][1]
        else:
            estimate = base_values.copy()
        output = mix - estimate
        baseline = mix - base_values if ordered else None
    return SyntheticResult(branch, "SYNTHETIC_CALCULATED", None, alternatives,
                           "ANCHORED_LINEAR_EXPERIMENT_V1" if ordered else "BASE_ONLY",
                           operands, numerators, denominator, estimate, output, baseline)
