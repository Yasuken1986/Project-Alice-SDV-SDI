"""Evaluate up to two independent H8.2 trials in one synthetic call."""
from dataclasses import dataclass, field

from .synthetic_contract_adapter import Trial, evaluate_trial


@dataclass(frozen=True, slots=True)
class BranchInput:
    """The selected plan is carried by the H2 report and referenced by its SHA."""

    report: dict
    plan_sha256: str | None = None
    graph: dict | None = None
    mix: object | None = None
    stems: dict | None = None
    evidence: dict | None = None


@dataclass(frozen=True, slots=True)
class DualTrial:
    """None denotes a branch that was not requested, not an abstention."""

    sdv: Trial | None
    sdi: Trial | None
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


def _evaluate(branch: str, inputs: BranchInput | None) -> Trial | None:
    if inputs is None:
        return None
    if type(inputs) is not BranchInput:
        return Trial(branch, "BLOCKED", "expected independent BranchInput")
    return evaluate_trial(inputs.report, branch=branch, plan_sha256=inputs.plan_sha256,
                          graph=inputs.graph, mix=inputs.mix, stems=inputs.stems,
                          evidence=inputs.evidence)


def evaluate_dual(*, sdv: BranchInput | None = None, sdi: BranchInput | None = None) -> DualTrial:
    """Return separate branch trials; never promote a recommendation or call the host."""
    return DualTrial(sdv=_evaluate("SDV", sdv), sdi=_evaluate("SDI", sdi))
