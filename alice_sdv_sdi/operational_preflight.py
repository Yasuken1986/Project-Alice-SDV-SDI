"""Hito 5: host-provisioned trust and metadata-only preflight. No executor."""
from dataclasses import dataclass, field
import os
from pathlib import Path
import stat
import time

from . import assisted_planner as inventory
from . import compatibility_gate as gate
from . import consensus_graph as consensus
from . import controlled_execution as control


@dataclass(frozen=True)
class IssuerKey:
    id: str
    issuer: str
    purpose: str
    branches: frozenset[str]
    key: bytes = field(repr=False)
    valid_from: int
    valid_until: int
    state: str

    def __post_init__(self):
        if (not all(map(inventory._text, (self.id, self.issuer)))
                or self.purpose not in ("EVIDENCE", "APPROVAL")
                or self.state not in ("ACTIVE", "RETIRED", "REVOKED")
                or type(self.key) is not bytes or len(self.key) < 32
                or type(self.branches) is not frozenset or not self.branches
                or not self.branches <= {"SDV", "SDI"}
                or type(self.valid_from) is not int or type(self.valid_until) is not int
                or not self.valid_from < self.valid_until):
            raise ValueError("invalid issuer key registration")

    def audit(self):
        return {"id": self.id, "issuer": self.issuer, "purpose": self.purpose,
                "branches": sorted(self.branches), "state": self.state,
                "valid_from": self.valid_from, "valid_until": self.valid_until}


@dataclass(frozen=True)
class BranchTrust:
    branch: str
    evidence_key_id: str
    approval_key_id: str
    users: frozenset[str]

    def __post_init__(self):
        if (self.branch not in ("SDV", "SDI")
                or not all(map(inventory._text, (self.evidence_key_id, self.approval_key_id)))
                or self.evidence_key_id == self.approval_key_id
                or type(self.users) is not frozenset or not self.users
                or not all(map(inventory._text, self.users))):
            raise ValueError("invalid branch trust profile")


@dataclass(frozen=True)
class TrustRegistry:
    """Only the trusted host can provision key material and the revocation snapshot."""
    snapshot_id: str
    keys: tuple[IssuerKey, ...]
    branches: tuple[BranchTrust, ...]
    revoked_receipts: frozenset[str]
    valid_until: int

    def __post_init__(self):
        if (not inventory._text(self.snapshot_id) or type(self.valid_until) is not int
                or type(self.keys) is not tuple or not all(type(k) is IssuerKey for k in self.keys)
                or type(self.branches) is not tuple or not all(type(b) is BranchTrust for b in self.branches)
                or type(self.revoked_receipts) is not frozenset
                or not all(map(inventory._text, self.revoked_receipts))):
            raise ValueError("invalid trust snapshot")
        if (len({k.id for k in self.keys}) != len(self.keys)
                or len({k.key for k in self.keys}) != len(self.keys)
                or len({b.branch for b in self.branches}) != len(self.branches)):
            raise ValueError("duplicate keys, key material or branch profiles")

    def audit(self, branch):
        profile = next((item for item in self.branches if item.branch == branch), None)
        if profile is None:
            return ()
        ids = (profile.evidence_key_id, profile.approval_key_id)
        return tuple(key.audit() for key in self.keys if key.id in ids)

    def resolve(self, branch, now):
        if now >= self.valid_until:
            raise ValueError("trust or revocation snapshot expired")
        profile = next((item for item in self.branches if item.branch == branch), None)
        if profile is None:
            raise LookupError("no explicit trust profile for this branch")
        keys = {key.id: key for key in self.keys}
        try:
            evidence, approval = keys[profile.evidence_key_id], keys[profile.approval_key_id]
        except KeyError:
            raise LookupError("configured issuer key is not registered") from None
        for key, purpose in ((evidence, "EVIDENCE"), (approval, "APPROVAL")):
            if (key.purpose != purpose or branch not in key.branches or key.state != "ACTIVE"
                    or not key.valid_from <= now < key.valid_until):
                raise ValueError(f"{purpose} key is inactive, outside its validity or outside branch scope")
        trust = control.HostTrust(evidence.issuer, approval.issuer, evidence.key, approval.key,
                                  profile.users, self.revoked_receipts, self.valid_until)
        return trust, evidence, approval


@dataclass(frozen=True)
class FileIdentity:
    dev: int
    inode: int
    size: int
    mtime_ns: int
    ctime_ns: int

    @classmethod
    def from_stat(cls, result):
        return cls(result.st_dev, result.st_ino, result.st_size, result.st_mtime_ns, result.st_ctime_ns)


@dataclass(frozen=True)
class DeclaredFile:
    artifact: gate.Artifact
    path: str
    identity: FileIdentity


@dataclass(frozen=True)
class FileManifest:
    """A trusted host inventory, never a list of paths supplied by the request."""
    id: str
    graph_sha256: str
    root: str
    files: tuple[DeclaredFile, ...]
    valid_until: int


@dataclass(frozen=True)
class PreflightReport:
    status: str
    binding: control.Binding | None
    branch: str | None
    trust_snapshot_id: str | None
    issuer_keys: tuple[dict, ...]
    file_manifest_id: str | None
    file_status: str
    evidence_status: str
    s06_status: str | None
    approval_status: str
    evidence_sha256: str | None
    approval_id: str | None
    reasons: tuple[str, ...]
    content_verified_now: bool = field(default=False, init=False)
    generation_authorized: bool = field(default=False, init=False)
    execution_authorized: bool = field(default=False, init=False)


def _absolute(value):
    if type(value) is not str:
        raise ValueError("file paths must be canonical absolute strings")
    path = Path(value)
    if not path.is_absolute() or path.anchor != "/" or str(path) != value or ".." in path.parts:
        raise ValueError("file paths must be canonical absolute strings")
    return path


def _metadata(path):
    # stat only. Do not follow a declared symlink or read any artifact bytes.
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(os.lstat(parent).st_mode):
            raise ValueError("file path traverses a symlink or non-directory")
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("declared source is not a regular file")
    return FileIdentity.from_stat(info)


def _files(manifest, graph, now):
    if type(manifest) is not FileManifest or not inventory._text(manifest.id):
        raise ValueError("invalid host file inventory")
    if type(manifest.valid_until) is not int or now >= manifest.valid_until:
        raise ValueError("host file inventory expired")
    if manifest.graph_sha256 != graph.sha256:
        raise ValueError("file inventory belongs to another graph")
    root = _absolute(manifest.root)
    if root == Path("/"):
        raise ValueError("file inventory needs a restricted host root")
    expected = [graph.mix, *(item.artifact for item in graph.base)]
    if graph.weights is not None:
        expected.extend(term.source.artifact for term in graph.weights.auxiliaries)
    if (type(manifest.files) is not tuple or len(manifest.files) != len(expected)
            or any(type(item) is not DeclaredFile or type(item.artifact) is not gate.Artifact
                   or type(item.identity) is not FileIdentity for item in manifest.files)):
        raise ValueError("file inventory does not cover exactly the graph inputs")
    records = {item.artifact.id: item for item in manifest.files}
    if len(records) != len(expected) or any(records.get(item.id) is None
                                           or records[item.id].artifact != item for item in expected):
        raise ValueError("declared file identity does not match the graph")
    inodes = set()
    for artifact in expected:
        entry = records[artifact.id]
        path = _absolute(entry.path)
        if path == root or not path.is_relative_to(root):
            raise ValueError("declared file is outside its host root")
        current = _metadata(path)
        if current.size <= 0 or current != entry.identity:
            raise ValueError(f"{artifact.id}: declared file metadata changed or file is empty")
        inode = (current.dev, current.inode)
        if inode in inodes:
            raise ValueError("different graph inputs refer to the same filesystem object")
        inodes.add(inode)


def _receipt_status(receipt, trust, key, now, *, evidence):
    """Reject envelopes that outlive their registered key, then let H4 check S06 and approval."""
    if receipt is None:
        return None
    data = control._receipt(receipt, trust, now, evidence=evidence)
    if not key.valid_from <= data["issued_at"] < data["expires_at"] <= key.valid_until:
        raise ValueError("receipt validity is outside the registered key interval")
    return data["expires_at"]


class Preflight:
    """Programmatic host API. No path, key or verifier is configurable by a request."""

    def __init__(self, registry: TrustRegistry | None = None, manifests: tuple[FileManifest, ...] = ()):
        if (registry is not None and type(registry) is not TrustRegistry
                or type(manifests) is not tuple or any(type(item) is not FileManifest
                                                      or not inventory._digest(item.graph_sha256)
                                                      for item in manifests)
                or len({item.graph_sha256 for item in manifests}) != len(manifests)):
            raise ValueError("invalid or ambiguous host preflight configuration")
        self._registry = registry
        self._manifests = {item.graph_sha256: item for item in manifests}

    def check(self, plan, graph, *, evidence=None, approval=None):
        now = int(time.time())
        reasons = []
        registry = self._registry
        branch = graph.engine if type(graph) is consensus.Graph else None
        binding = None
        manifest = None
        keys = ()
        files = evidence_status = "UNKNOWN"
        approval_status = "NOT_CHECKED"
        s06_status = evidence_sha = approval_id = None
        try:
            binding = control.bind(plan, graph)
            manifest = self._manifests.get(binding.graph_sha256)
        except (TypeError, ValueError, AttributeError, OverflowError) as exc:
            reasons.append(f"binding: {exc}")

        if binding is not None:
            if manifest is None:
                reasons.append("files: no trusted file inventory for the exact graph")
            else:
                try:
                    _files(manifest, graph, now)
                    files = "METADATA_MATCH"
                except (OSError, ValueError, TypeError) as exc:
                    files = "REJECTED"
                    reasons.append(f"files: {exc}")

            if registry is None:
                reasons.append("trust: no host trust snapshot")
            else:
                keys = registry.audit(branch)
                try:
                    trust, evidence_key, approval_key = registry.resolve(branch, now)
                except (LookupError, ValueError) as exc:
                    reasons.append(f"trust: {exc}")
                else:
                    ends = [registry.valid_until, evidence_key.valid_until, approval_key.valid_until]
                    for label, receipt, key in (("evidence", evidence, evidence_key),
                                                ("approval", approval, approval_key)):
                        try:
                            end = _receipt_status(receipt, trust, key, now, evidence=label == "evidence")
                            if end is not None:
                                ends.append(end)
                        except (ValueError, TypeError, OverflowError) as exc:
                            reasons.append(f"{label}: {exc}")
                            if label == "evidence":
                                evidence_status, evidence = "INVALID", None
                            else:
                                approval_status, approval = "REJECTED", None
                    result = control.Controller(trust).check(plan, graph, evidence=evidence, approval=approval)
                    reasons.extend(result.reasons)
                    verification = result.verification.evidence_decision
                    s06_status = verification.status.value
                    evidence_sha, approval_id = result.evidence_sha256, result.approval_id
                    if evidence_status != "INVALID" and evidence is not None:
                        if evidence_sha is None:
                            evidence_status = "INVALID"
                        elif verification.status is gate.Status.INCOMPATIBLE or verification.conflicts:
                            evidence_status = "CONTRADICTORY"
                        elif verification.status is gate.Status.ADMISSIBLE:
                            evidence_status = "VALID"
                        else:
                            evidence_status = "INCOMPLETE"
                    if approval_status != "REJECTED":
                        approval_status = result.approval_status
                    if files == "METADATA_MATCH":
                        ends.append(manifest.valid_until)
                    if int(time.time()) >= min(ends):
                        reasons.append("preflight metadata or trust expired during validation")

        ready = (not reasons and files == "METADATA_MATCH" and evidence_status == "VALID"
                 and approval_status == "APPROVED_FOR_EXACT_SCOPE")
        return PreflightReport(
            "READY_FOR_HANDOFF" if ready else "BLOCKED", binding, branch,
            registry.snapshot_id if registry else None, keys, manifest.id if manifest else None,
            files, evidence_status, s06_status, approval_status, evidence_sha, approval_id,
            tuple(dict.fromkeys(reasons)),
        )
