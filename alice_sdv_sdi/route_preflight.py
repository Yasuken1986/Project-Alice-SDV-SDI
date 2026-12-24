"""Prepare one explicit V1 route and report the public, unconfigured gate decision."""

from dataclasses import dataclass, field
from typing import Mapping

from . import compatibility_gate as gate
from .engines import Candidate, Engine
from .m1_binding import Binding
from .route_adapter import HostRoute, PreparationDiagnostic, PreparedRoute, prepare


@dataclass(frozen=True)
class StructuralRoute:
    """An exact operation inspected by the public gate; no authorization."""

    operation: gate.Operation
    decision: gate.Decision
    prepared: PreparedRoute | None = field(default=None, kw_only=True, repr=False)
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)


def prepare_route(binding: Binding, branch: Engine, candidate: Candidate, attempt: str,
                  host_registry: Mapping[str, HostRoute]) -> StructuralRoute | PreparationDiagnostic:
    """Translate bound metadata only, then check the structure without a verifier."""
    prepared = prepare(binding, branch, candidate, attempt, host_registry)
    if isinstance(prepared, PreparationDiagnostic):
        return prepared

    decision = gate.evaluate(prepared.operation)
    # The V1 public gate emits per-step criteria only for structurally valid input.
    if not decision.criteria:
        return PreparationDiagnostic("invalid_gate_structure", "operation", decision.reason)
    if (decision.status is not gate.Status.ABSTENTION or decision.evidence
            or any(criterion.finding is not gate.Finding.UNRESOLVED for criterion in decision.criteria)):
        return PreparationDiagnostic("unexpected_gate_decision", "operation",
                                     "public gate must abstain without accredited evidence")
    return StructuralRoute(prepared.operation, decision, prepared=prepared)
