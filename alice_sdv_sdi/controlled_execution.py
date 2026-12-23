"""Hito 4 dry boundary: bind, verify and check approval. No renderer is installed."""
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import time

from . import assisted_evaluation as plans
from . import assisted_planner as inventory
from . import compatibility_gate as gate
from . import consensus_graph as consensus


@dataclass(frozen=True)
class SignedReceipt:
    """Wire values only. These do not confer trust."""
    body: bytes
    mac: bytes


@dataclass(frozen=True)
class HostTrust:
    """Installed out of band by the host, never constructed from request data."""
    evidence_issuer: str
    approval_issuer: str
    evidence_key: bytes = field(repr=False)
    approval_key: bytes = field(repr=False)
    user_ids: frozenset[str]
    revoked_ids: frozenset[str]
    revocation_valid_until: int

    def __post_init__(self):
        if (not inventory._text(self.evidence_issuer) or not inventory._text(self.approval_issuer)
                or self.evidence_issuer == self.approval_issuer
                or any(type(key) is not bytes or len(key) < 32
                       for key in (self.evidence_key, self.approval_key))
                or self.evidence_key == self.approval_key or type(self.revocation_valid_until) is not int
                or type(self.user_ids) is not frozenset or not self.user_ids
                or not all(map(inventory._text, self.user_ids))
                or type(self.revoked_ids) is not frozenset or not all(map(inventory._text, self.revoked_ids))):
            raise ValueError("invalid trusted host configuration")


@dataclass(frozen=True)
class Binding:
    plan_sha256: str
    graph_sha256: str


@dataclass(frozen=True)
class Readiness:
    binding: Binding
    verification: consensus.GraphDecision
    approval_status: str
    evidence_sha256: str | None
    approval_id: str | None
    reasons: tuple[str, ...]
    execution_authorized: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)
    execution_status: str = field(default="DISABLED", init=False)


def _object(value, keys, label):
    if type(value) is not dict or value.keys() != keys:
        raise ValueError(f"{label}: invalid fields")
    return value


def _bind_source(record, source, *, base):
    _object(record, {"source_id", "sha256", "family", "role", "slot", "provenance", "declaration"},
            "plan operand")
    decl = inventory._obj(record["declaration"], "operand declaration")
    provenance = inventory._obj(record["provenance"], "operand provenance")
    vocal = source.role is consensus.Role.VOCAL
    role = ("vocal" if base else "vocals") if vocal else "instrumental"
    family = source.configuration.family
    if base and family == "MVSEP Reverb Removal":
        family = "Reverb Removal"  # Historical dossier spelling.
    exact = {
        "provider": source.configuration.provider,
        "pass_id": source.pass_id,
        "checkpoint": source.configuration.checkpoint,
        "version": source.configuration.version,
        "config_sha256": source.configuration.effective_config_sha256,
    }
    if (record["source_id"] != source.artifact.id or record["sha256"] != source.artifact.sha256
            or record["family"] != family or record["role"] != role
            or decl.get("model_id") != source.model_id or decl.get("sha256") != source.artifact.sha256
            or decl.get("mix_sha256") != source.provider_input.sha256
            or decl.get("semantic_scope") != ("FULL_VOCAL_ESTIMATE" if vocal else "INSTRUMENTAL_ESTIMATE")
            or not inventory._text(decl.get("semantics_ref"))
            or not all(inventory._text(value) and provenance.get(key) == value
                       for key, value in exact.items())
            or provenance.get("model_id") not in (None, source.model_id)
            or provenance.get("provenance_ref") not in (None, source.provenance_ref)
            or record["slot"] not in (None, source.configuration.native_stem)
            or provenance.get("slot") not in (None, source.configuration.native_stem)
            or (record["slot"] if base else provenance.get("slot")) != source.configuration.native_stem
            or provenance.get("semantics_ref") not in (None, decl["semantics_ref"])
            or (not base and source.slot != source.configuration.native_stem)):
        raise ValueError("plan operand does not match the graph identity, role or provenance")


def bind(plan: dict, graph: consensus.Graph) -> Binding:
    """Bind H2's exact declared operation to H3. A digest alone is not approval."""
    graph = consensus._canonical(graph)
    issue = consensus._provenance_issue(graph)
    if issue:
        raise ValueError(issue)
    _object(plan, {"schema", "song_id", "branch", "mix_sha256", "base_route", "base", "auxiliaries",
                   "configuration", "scope", "reviewed_contrast", "steps", "sha256", "s06",
                   "execution_authorized", "generation_authorized"}, "plan")
    core = {key: value for key, value in plan.items()
            if key not in ("sha256", "s06", "execution_authorized", "generation_authorized")}
    if (plan["sha256"] != plans._sha(core) or plan["execution_authorized"] is not False
            or plan["generation_authorized"] is not False or plan["schema"] != "alice-assisted-plan-v1"
            or (plan["song_id"], plan["branch"], plan["mix_sha256"], plan["base_route"])
            != (graph.song_id, graph.engine, graph.mix.sha256, graph.base_recipe)
            or plans._sha(plan["scope"]) != plans._sha(
                {"start_frame": 0, "end_frame": graph.frame_count, "channels": list(graph.channels)})):
        raise ValueError("plan fingerprint, Mix, branch, scope or route does not match the graph")
    if len(graph.base) != 1:
        raise ValueError("H2 does not represent multiple base operands")
    _bind_source(plan["base"], graph.base[0], base=True)
    config = plan["configuration"]
    if type(plan["auxiliaries"]) is not list:
        raise ValueError("invalid plan auxiliary list")
    if graph.weights is None:
        if (plan["auxiliaries"] or config != {"method": "BASE_ONLY", "parameters": {}}
                or plan["reviewed_contrast"] is not None):
            raise ValueError("base-only plan must bind to a base-only graph")
        first = {"operation": "BASE_ESTIMATE", "operands": [graph.base[0].artifact.id]}
    else:
        if len(graph.weights.auxiliaries) != 1 or len(plan["auxiliaries"]) != 1:
            raise ValueError("H2 only represents plans with one auxiliary")
        term = graph.weights.auxiliaries[0]
        _bind_source(plan["auxiliaries"][0], term.source, base=False)
        _object(config, {"method", "parameters", "fixed_conditions"}, "consensus configuration")
        expected = {"base_numerator": graph.weights.base_numerator, "auxiliary_numerator": term.numerator,
                    "denominator": graph.weights.denominator}
        if (config["method"] != "ANCHORED_LINEAR_EXPERIMENT_V1"
                or plans._sha(config["parameters"]) != plans._sha(expected)
                or not isinstance(config["fixed_conditions"], dict) or not config["fixed_conditions"]
                or not isinstance(plan["reviewed_contrast"], dict)):
            raise ValueError("exact reviewed coefficients and conditions are required")
        first = {"operation": "PROPOSE_SINGLE_AUXILIARY_ESTIMATE",
                 "operands": [graph.base[0].artifact.id, term.source.artifact.id]}
    if plan["steps"] != [first, {"operation": "SUBTRACT_ESTIMATE_FROM_MIX",
                                 "operands": ["ORIGINAL_MIX", "ESTIMATE"]}]:
        raise ValueError("plan step or operand order does not match the graph")
    return Binding(plan["sha256"], graph.sha256)


_HEADER = {"schema", "issuer", "id", "issued_at", "expires_at", "plan_sha256", "graph_sha256"}
EVIDENCE_SCHEMA = "alice-operational-evidence-v1"
APPROVAL_SCHEMA = "alice-user-operation-approval-v1"


def _receipt(receipt, trust, now, *, evidence):
    if receipt is None:
        raise ValueError("receipt missing")
    if type(receipt) is not SignedReceipt or type(receipt.body) is not bytes or type(receipt.mac) is not bytes:
        raise ValueError("invalid receipt format")
    if now >= trust.revocation_valid_until:
        raise ValueError("revocation snapshot expired")
    key = trust.evidence_key if evidence else trust.approval_key
    issuer = trust.evidence_issuer if evidence else trust.approval_issuer
    schema = EVIDENCE_SCHEMA if evidence else APPROVAL_SCHEMA
    fields = {"domain", "records"} if evidence else {"actor", "action", "evidence_sha256"}
    expected = hmac.digest(key, receipt.body, "sha256")
    if not hmac.compare_digest(expected, receipt.mac):
        raise ValueError("receipt authentication failed")
    payload = _object(json.loads(receipt.body, object_pairs_hook=inventory._pairs,
                                 parse_float=inventory._float, parse_constant=inventory._float),
                      _HEADER | fields, "receipt")
    if payload["schema"] != schema or payload["issuer"] != issuer or not inventory._text(payload["id"]):
        raise ValueError("invalid receipt issuer, purpose or identity")
    if payload["id"] in trust.revoked_ids:
        raise ValueError("receipt revoked")
    start, end = payload["issued_at"], payload["expires_at"]
    if type(start) is not int or type(end) is not int or not start <= now < end:
        raise ValueError("receipt outside its validity interval")
    return payload


def _check_scope(payload, binding):
    if (payload["plan_sha256"], payload["graph_sha256"]) != (binding.plan_sha256, binding.graph_sha256):
        raise ValueError("receipt belongs to a different plan or graph")


def _verified_records(payload, graph):
    if payload["domain"] != "operational":
        raise ValueError("evidence is not operational")
    raw = payload["records"]
    if type(raw) is not list:
        raise ValueError("invalid evidence records")
    keys = {"id", "step_id", "property", "finding", "method_revision", "record_ref", "reason",
            "interval", "channels", "limitations", "review", "path_evidence_id"}
    records = []
    for row in raw:
        _object(row, keys, "evidence record")
        if any(type(row[field]) is not list for field in ("interval", "channels", "limitations")):
            raise ValueError("invalid evidence coverage or limitations")
        review = row["review"]
        if review is not None:
            _object(review, {"action", "evidence_source"}, "review action")
            review = gate.ReviewAction(**review)
        record = gate.VerifiedEvidence(
            id=row["id"], operation=graph, step_id=row["step_id"], property=gate.Property(row["property"]),
            finding=gate.Finding(row["finding"]), authority=payload["issuer"], method_revision=row["method_revision"],
            record_ref=row["record_ref"], reason=row["reason"], interval=tuple(row["interval"]),
            channels=tuple(row["channels"]), domain=gate.EvidenceDomain.OPERATIONAL,
            limitations=tuple(row["limitations"]), review=review, path_evidence_id=row["path_evidence_id"],
        )
        issue = gate._check_record(graph, record)
        if issue:
            raise ValueError(issue)
        records.append(record)
    return tuple(records)


class Controller:
    """Host-owned validation and approval boundary; intentionally no execution hook."""

    def __init__(self, trust: HostTrust | None = None):
        if trust is not None and type(trust) is not HostTrust:
            raise ValueError("trusted host configuration required")
        self._trust = trust

    def check(self, plan, graph, *, evidence=None, approval=None) -> Readiness:
        binding = bind(plan, graph)
        now = int(time.time())
        if self._trust is None:
            return Readiness(binding, consensus.evaluate(graph), "NO_TRUST_PROVISIONED",
                             None, None, ("operational trust is not configured",))
        reasons = []
        evidence_sha = None
        verification = consensus.evaluate(graph)
        try:
            evidence_payload = _receipt(evidence, self._trust, now, evidence=True)
            _check_scope(evidence_payload, binding)
            records = _verified_records(evidence_payload, graph)
            evidence_sha = hashlib.sha256(evidence.body).hexdigest()
            # This callback is created here, after authentication, never accepted as input.
            verification = consensus._evaluate_with_verifier(graph, verifier=lambda _: records)
        except (TypeError, ValueError, OverflowError) as exc:
            reasons.append(f"evidence: {exc}")

        approval_status, approval_id = "MISSING" if approval is None else "REJECTED", None
        try:
            grant = _receipt(approval, self._trust, now, evidence=False)
            _check_scope(grant, binding)
            if (grant["action"] != "AUTHORIZE_EXACT_OPERATION" or not inventory._text(grant["actor"])
                    or grant["actor"] not in self._trust.user_ids):
                raise ValueError("explicit approval from an authorized user is required")
            if evidence_sha is None or grant["evidence_sha256"] != evidence_sha:
                raise ValueError("approval does not bind the verified evidence bundle")
            approval_id = grant["id"]
            approval_status = ("APPROVED_FOR_EXACT_SCOPE" if verification.status is gate.Status.ADMISSIBLE
                               else "BLOCKED_BY_S06")
        except (TypeError, ValueError, OverflowError) as exc:
            reasons.append(f"approval: {exc}")
        if verification.status is not gate.Status.ADMISSIBLE:
            reasons.append(verification.evidence_decision.reason)
        return Readiness(binding, verification, approval_status, evidence_sha, approval_id, tuple(reasons))

    def execute(self, plan, graph, *, evidence=None, approval=None):
        """Reserved boundary. Revalidates, then always stops: no audio executor."""
        readiness = self.check(plan, graph, evidence=evidence, approval=approval)
        if readiness.approval_status != "APPROVED_FOR_EXACT_SCOPE":
            raise PermissionError("operation has no valid current approval and S06 accreditation")
        raise PermissionError("execution is disabled; no audio executor is installed")
