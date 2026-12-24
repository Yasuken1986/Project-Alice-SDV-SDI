"""Compose independent synthetic reviews and trusted operation checks."""
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .synthetic_dual import BranchInput, evaluate_dual
from .synthetic_host import HostSettings, start_synthetic_host
from .synthetic_trust_boundary import TrustTrial

if TYPE_CHECKING:
    from .consensus_graph import Graph
    from .controlled_execution import SignedReceipt


@dataclass(frozen=True, slots=True)
class TrustedBranchInput:
    report: dict
    plan_sha256: str | None = None
    graph: "Graph | None" = None
    mix: object | None = None
    stems: dict | None = None
    fixture_evidence: dict | None = None
    evidence: "SignedReceipt | None" = None
    approval: "SignedReceipt | None" = None


@dataclass(frozen=True, slots=True)
class DualTrustTrial:
    """None means the branch was omitted; diagnostic and trust states stay separate."""

    sdv: TrustTrial | None
    sdi: TrustTrial | None
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


def _preview(inputs):
    if type(inputs) is TrustedBranchInput and inputs.plan_sha256 is None:
        return BranchInput(inputs.report)
    return None


def start_dual_synthetic_host(settings: HostSettings):
    """Install trust once from deployment settings and return the dual handler."""
    check = start_synthetic_host(settings)

    def branch_result(branch, inputs, preview):
        if inputs is None:
            return None
        if type(inputs) is not TrustedBranchInput:
            return TrustTrial("BLOCKED", "INVALID_BRANCH_INPUT")
        if preview is not None:
            return TrustTrial("BLOCKED", "NO_EXPLICIT_PLAN", trial=preview)
        return check(inputs.report, branch=branch, plan_sha256=inputs.plan_sha256,
                     graph=inputs.graph, mix=inputs.mix, stems=inputs.stems,
                     fixture_evidence=inputs.fixture_evidence,
                     evidence=inputs.evidence, approval=inputs.approval)

    def evaluate(*, sdv: TrustedBranchInput | None = None, sdi: TrustedBranchInput | None = None):
        # H8.3 already evaluates an explicit trial during its check. H8.5 is
        # used only for previews, so no trial is recalculated or trusted by proxy.
        previews = evaluate_dual(sdv=_preview(sdv), sdi=_preview(sdi))
        return DualTrustTrial(sdv=branch_result("SDV", sdv, previews.sdv),
                              sdi=branch_result("SDI", sdi, previews.sdi))

    return evaluate
