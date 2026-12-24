"""Compose the synthetic trial and the original H5/H6 host without a file inventory."""
from dataclasses import asdict, dataclass, field
from importlib import import_module
import json

from .synthetic_contract_adapter import Trial, evaluate_trial


@dataclass(frozen=True)
class TrustTrial:
    status: str
    reason: str
    trial: Trial | None = None
    preflight: object | None = None
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)


class SyntheticTrustBoundary:
    """Construct in trusted host startup; requests cannot choose its trust or inventory."""

    def __init__(self, *, snapshot, pinned_sha256, secret_dir):
        self._host = None
        try:
            operational_provisioning = import_module(".operational_provisioning", __package__)
        except ImportError:
            self._block = "ORIGINAL_CONTRACTS_UNAVAILABLE"
            return
        try:
            # No declared files: H5 cannot inspect inputs and can never allow handoff.
            self._host = operational_provisioning.provision(
                snapshot, pinned_sha256=pinned_sha256, secret_dir=secret_dir, manifests=())
        except (OSError, TypeError, ValueError, LookupError):
            self._block = "TRUST_PROVISIONING_REJECTED"

    def check(self, report, *, branch, plan_sha256, graph, mix, stems, fixture_evidence,
              evidence=None, approval=None):
        """Use separate fixture evidence and H6 receipts; never derive one from the other."""
        if self._host is None:
            return TrustTrial("BLOCKED", self._block)
        from . import consensus_graph, controlled_execution

        if type(graph) is not consensus_graph.Graph:
            return TrustTrial("BLOCKED", "ORIGINAL_GRAPH_REQUIRED")
        trial = evaluate_trial(report, branch=branch, plan_sha256=plan_sha256, graph=_graph_json(graph),
                               mix=mix, stems=stems, evidence=fixture_evidence)
        if trial.status != "CALCULABLE":
            return TrustTrial("BLOCKED", "SYNTHETIC_BINDING_NOT_CALCULABLE", trial)
        if ((evidence is not None and type(evidence) is not controlled_execution.SignedReceipt)
                or (approval is not None and type(approval) is not controlled_execution.SignedReceipt)):
            return TrustTrial("BLOCKED", "ORIGINAL_RECEIPTS_REQUIRED", trial)

        # The adapter has already resolved a unique plan on this branch. H4 still binds
        # that original plan to the typed graph and validates all receipts independently.
        review = report["branches"][branch]
        plans = [review["base_plan"], *review["review_plans"]]
        plan = next(p for p in plans if p is not None and p["sha256"] == plan_sha256)
        try:
            checked = self._host.check(plan, graph, evidence=evidence, approval=approval)
        except (PermissionError, TypeError, ValueError):
            return TrustTrial("BLOCKED", "HOST_REJECTED_RECEIPTS", trial)
        if (checked.binding is None or checked.binding.plan_sha256 != trial.plan_sha256
                or checked.binding.graph_sha256 != trial.graph_sha256 or checked.branch != branch
                or checked.status != "BLOCKED" or checked.file_status != "UNKNOWN"
                or checked.content_verified_now or checked.execution_authorized or checked.generation_authorized):
            return TrustTrial("BLOCKED", "ORIGINAL_PREFLIGHT_CONTRACT_MISMATCH", trial)
        # The native report contains evidence and approval verification results, not grants.
        return TrustTrial("BLOCKED", "SYNTHETIC_ONLY_NO_FILE_INVENTORY", trial, checked)


def _graph_json(graph):
    # Graph dataclasses contain tuples and string enums; H8.2 consumes JSON values.
    return json.loads(json.dumps(asdict(graph), allow_nan=False))
