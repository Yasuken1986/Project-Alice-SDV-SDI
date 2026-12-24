"""In-memory arithmetic for explicitly configured synthetic Prueba B fixtures."""
from dataclasses import dataclass, field

import numpy as np


from .consensus_weights import BASES, GUIDE_ROLES, MODELS, Weights, active_weights


@dataclass(frozen=True)
class SyntheticStem:
    artifact_id: str
    mix_fixture_id: str
    branch: str
    model_id: str
    role: str
    samples: np.ndarray = field(repr=False, compare=False)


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


def evaluate_synthetic(mix, *, mix_fixture_id, branch, base, auxiliaries=(), configuration=None):
    """Run one caller-selected trial. None abstains; 'BASE_ONLY' requests the base.

    Labels identify test fixtures, not authentic artifacts, semantic evidence or approval.
    """
    if (branch not in BASES or type(mix_fixture_id) is not str or not mix_fixture_id.strip()
            or type(auxiliaries) is not tuple):
        raise ValueError("invalid synthetic trial scope")
    mix = _stereo(mix)
    base_id, base_model, base_role = BASES[branch]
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
        if (type(stem) is not SyntheticStem or stem.model_id not in MODELS[:-1]
                or stem.model_id in available):
            raise ValueError("unknown, unavailable or duplicate auxiliary")
        available[stem.model_id] = (stem.artifact_id, bind(stem, GUIDE_ROLES[branch]))

    alternatives = (("BASE_ONLY", "AVAILABLE" if base is not None else "NOT_AVAILABLE"),) + tuple(
        (model, ("NOT_AVAILABLE" if model not in available else "BASE_REQUIRED" if base is None
                 else "REQUIRES_EXPLICIT_WEIGHTS")) for model in MODELS
    )
    if configuration is None:
        return SyntheticResult(branch, "ABSTAIN", "no explicit synthetic configuration", alternatives)
    if type(configuration) is str and configuration == "BASE_ONLY":
        active = {}
    else:
        active = active_weights(configuration)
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
