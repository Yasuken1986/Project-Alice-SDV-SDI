"""Execute one exact branch into an in-process buffer, without a writer."""

from dataclasses import dataclass

from . import compatibility_gate as gate
from .branch_coordinator import Authorization, BranchCoordinator, BranchPolicy
from .numeric_executor import ExecutionReceipt, ImmutableBlockSource, _calculate_blocks, _graph, _Invalid
from .route_adapter import PreparedRoute, _exact


@dataclass(frozen=True)
class MemoryExecution:
    receipt: ExecutionReceipt
    pcm_f32le: bytes | None = None


class _Buffer:
    def __init__(self):
        self.data = bytearray()

    def begin(self):
        return self

    def write(self, start: int, frames: bytes) -> None:
        if start * 8 != len(self.data):
            raise ValueError("nonconsecutive output")
        self.data.extend(frames)

    def finish(self) -> None:
        pass

    def abort(self) -> None:
        self.data.clear()


def _render(route, artifacts, source, *, domain):
    buffer = _Buffer()
    receipt = _calculate_blocks(route.operation, artifacts, source, buffer, domain=domain,
                                float64_staging=False)
    return MemoryExecution(receipt, bytes(buffer.data) if receipt.status == f"{domain}_COMPLETE" else None)


def execute_in_memory(coordinator: BranchCoordinator, authorization: Authorization,
                      route: PreparedRoute, policy: BranchPolicy,
                      source: ImmutableBlockSource) -> MemoryExecution:
    """Use only a source supplied by trusted composition; never accept a verifier here."""

    def deny(reason):
        return MemoryExecution(ExecutionReceipt("ABSTENTION", reason, domain="IN_MEMORY"))

    if (type(coordinator) is not BranchCoordinator or type(authorization) is not Authorization
            or type(route) is not PreparedRoute or type(policy) is not BranchPolicy):
        return deny("exact route, policy and coordinator authorization required")

    try:
        # This validates metadata, without contacting the source.
        artifacts = _graph(route, domain="OPERATIONAL")
        fresh = coordinator.revalidate(authorization, route, policy)
        if (fresh.status is not gate.Status.ADMISSIBLE or type(fresh.authorization) is not Authorization
                or fresh.authorization.decision is not fresh.decision
                or not _exact(fresh.decision.operation, route.operation)
                or not _exact(fresh.authorization.policy, policy)):
            return deny("authorization unavailable or stale")
    except _Invalid as exc:
        return deny(str(exc))
    except (TypeError, ValueError, AttributeError, LookupError, RecursionError):
        return deny("invalid route or authorization")

    return _render(route, artifacts, source, domain="IN_MEMORY")
