"""Coordinate one reviewed route and the host's accreditation for that route."""

from dataclasses import dataclass, field
from typing import Iterable, Protocol

from . import compatibility_gate as gate
from .engines import Engine
from .route_adapter import PreparedRoute, _exact, _RECIPES, _RECIPE_REVISION


class HostAccreditationService(Protocol):
    """Trusted host port; return only authentic, current, non-revoked evidence."""

    def current_evidence(self, operation: gate.Operation) -> Iterable[gate.VerifiedEvidence]:
        ...


@dataclass(frozen=True)
class BranchPolicy:
    """A policy revision from the host's approved policy registry."""

    branch: Engine
    route: PreparedRoute
    revision: str
    reason: str
    allow_alternative: bool = False


@dataclass(frozen=True)
class Authorization:
    """Internal receipt scoped to one coordinator, exact plan and policy."""

    policy: BranchPolicy
    decision: gate.Decision
    _issuer: object = field(repr=False, compare=False)


@dataclass(frozen=True)
class BranchOutcome:
    status: gate.Status
    reason: str
    decision: gate.Decision | None = None
    authorization: Authorization | None = None


def _text(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _policy_error(route: PreparedRoute, policy: BranchPolicy) -> str | None:
    if type(route) is not PreparedRoute or type(policy) is not BranchPolicy:
        return "expected a prepared route and a branch policy"
    if type(policy.branch) is not Engine or route.operation.engine != policy.branch.value:
        return "policy and operation must belong to the same branch"
    if not _text(policy.revision) or not _text(policy.reason) or type(policy.allow_alternative) is not bool:
        return "policy requires a revision, a selection reason and an explicit alternative flag"
    if not _exact(route, policy.route):
        return "prepared route differs from the exact reviewed plan or attempt"

    plan, op = route.plan, route.operation
    recipe, candidate = plan.recipe, plan.candidate
    origin = candidate.origin
    if (recipe is None or recipe.engine is not policy.branch or recipe.id not in _RECIPES[policy.branch]
            or not _exact(
                (op.candidate_id, op.recipe_revision, op.provider_pass_id, op.run_id, op.song_id),
                (candidate.id, _RECIPE_REVISION + candidate.recipe_id, origin.pass_id,
                 origin.run.run_id, origin.run.song_id))
            or recipe.id != candidate.recipe_id):
        return "operation provenance does not match the plan for this branch"
    if not _exact(
        (op.configuration.family, op.configuration.provider, op.configuration.model,
         op.configuration.checkpoint, op.configuration.version, op.configuration.effective_config_sha256,
         op.configuration.mode),
        (origin.family.value, origin.provider, origin.model, origin.checkpoint, origin.version,
         origin.config_sha256, str(origin.add_opt2) if origin.add_opt2 is not None else None),
    ):
        return "operation configuration differs from catalog provenance"
    if not recipe.primary and not policy.allow_alternative:
        return "alternative route requires explicit policy authorization"
    return None


class BranchCoordinator:
    """Install the service at trusted host composition, never per request."""

    def __init__(self, *, service: HostAccreditationService | None = None):
        self._service = service
        self._issuer = object()

    def _evidence(self, operation: gate.Operation) -> tuple[gate.VerifiedEvidence, ...]:
        records = tuple(self._service.current_evidence(operation))
        # Preserve gate diagnostics for other scopes, but never permit records
        # that only match through Python's cross-type equality.
        if any(type(record) is gate.VerifiedEvidence and record.operation == operation
               and not _exact(record.operation, operation) for record in records):
            raise ValueError("ambiguous operation scope in host evidence")
        return records

    def authorize(self, prepared_route: PreparedRoute, branch_policy: BranchPolicy) -> BranchOutcome:
        try:
            problem = _policy_error(prepared_route, branch_policy)
        except (AttributeError, TypeError, ValueError, RecursionError):
            problem = "invalid prepared route or policy"
        if problem:
            return BranchOutcome(gate.Status.ABSTENTION, problem)
        decision = gate._evaluate_with_verifier(
            prepared_route.operation, verifier=self._evidence if self._service is not None else None,
        )
        authorization = (Authorization(branch_policy, decision, self._issuer)
                         if decision.status is gate.Status.ADMISSIBLE else None)
        return BranchOutcome(decision.status, decision.reason, decision, authorization)

    def revalidate(self, authorization: Authorization, prepared_route: PreparedRoute,
                   branch_policy: BranchPolicy) -> BranchOutcome:
        """Reject receipts outside their scope and ask for live evidence again."""
        if (type(authorization) is not Authorization or authorization._issuer is not self._issuer
                or authorization.decision.status is not gate.Status.ADMISSIBLE
                or not _exact(branch_policy, authorization.policy)
                or not _exact(prepared_route, authorization.policy.route)
                or not _exact(prepared_route.operation, authorization.decision.operation)):
            return BranchOutcome(gate.Status.ABSTENTION, "authorization does not match this coordinator and scope")
        return self.authorize(prepared_route, branch_policy)
