"""Bridge structural preflight to branch coordination without accreditation."""

from . import compatibility_gate as gate
from .branch_coordinator import BranchCoordinator, BranchOutcome, BranchPolicy
from .route_adapter import PreparationDiagnostic, PreparedRoute, _exact
from .route_preflight import StructuralRoute


def coordinate_route(
    preflight: StructuralRoute | PreparationDiagnostic,
    policy: BranchPolicy,
) -> BranchOutcome | PreparationDiagnostic:
    """Keep preparation diagnostics and return the coordinator's native outcome."""
    if type(preflight) is PreparationDiagnostic:
        return preflight
    try:
        linked = (
            type(preflight) is StructuralRoute
            and type(preflight.prepared) is PreparedRoute
            and type(preflight.decision) is gate.Decision
            and _exact(preflight.operation, preflight.prepared.operation)
            and _exact(preflight.operation, preflight.decision.operation)
        )
    except (AttributeError, TypeError, ValueError, RecursionError):
        linked = False
    if not linked:
        return PreparationDiagnostic("unbound_preflight", "operation",
                                     "preflight does not retain the exact prepared operation")

    # The preflight decision supplies no evidence. The coordinator checks the
    # independent reviewed policy and evaluates the operation with no service.
    return BranchCoordinator().authorize(preflight.prepared, policy)
