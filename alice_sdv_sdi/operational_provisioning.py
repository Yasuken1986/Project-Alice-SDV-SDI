"""H6 host API: pinned trust, authenticated preflight and separate byte integrity."""
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import os
from pathlib import Path
import stat
import time

from . import assisted_planner as inventory
from . import controlled_execution as control
from . import operational_preflight as h5


def _strings(values):
    if (type(values) is not list or not all(map(inventory._text, values))
            or len(set(values)) != len(values)):
        raise ValueError("expected distinct nonempty identifiers")
    return frozenset(values)


def _private(info, kind):
    if (not kind(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077):
        raise PermissionError("host-only ownership and permissions required")


def _key(directory, digest):
    if not inventory._digest(digest):
        raise ValueError("invalid key fingerprint")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(digest + ".key", flags, dir_fd=directory)
    try:
        info = os.fstat(fd)
        _private(info, stat.S_ISREG)
        if info.st_nlink != 1 or info.st_size != 32:
            raise ValueError("expected one private 32-byte key file")
        key = os.read(fd, 33)
        if len(key) != 32 or not hmac.compare_digest(hashlib.sha256(key).hexdigest(), digest):
            raise ValueError("key fingerprint mismatch")
        return key
    finally:
        os.close(fd)


def _issuer(directory, row):
    control._object(row, {"id", "issuer", "purpose", "branches", "valid_from", "valid_until",
                          "state", "key_sha256"}, "issuer")
    return h5.IssuerKey(row["id"], row["issuer"], row["purpose"], _strings(row["branches"]),
                        _key(directory, row["key_sha256"]), row["valid_from"], row["valid_until"],
                        row["state"])


@dataclass(frozen=True)
class ProvisionedHost:
    """Trusted host state, never deserialized from an operation request."""
    registry: h5.TrustRegistry = field(repr=False)
    snapshot_sha256: str
    admitted_evidence: frozenset[str]
    _manifests: tuple[h5.FileManifest, ...] = field(default=(), repr=False)

    def check(self, plan, graph, *, evidence=None, approval=None):
        # An independent host admission is necessary even for correctly MACed bytes.
        if evidence is not None and (
                type(evidence) is not control.SignedReceipt or type(evidence.body) is not bytes
                or hashlib.sha256(evidence.body).hexdigest() not in self.admitted_evidence):
            raise PermissionError("evidence not enrolled by the host")
        return h5.Preflight(self.registry, self._manifests).check(
            plan, graph, evidence=evidence, approval=approval)


def provision(public_json: bytes, *, pinned_sha256: str, secret_dir: Path,
              manifests: tuple[h5.FileManifest, ...] = ()) -> ProvisionedHost:
    """Install one current host snapshot. All arguments come from the trusted host."""
    if (type(public_json) is not bytes or not inventory._digest(pinned_sha256)
            or not hmac.compare_digest(hashlib.sha256(public_json).hexdigest(), pinned_sha256)):
        raise ValueError("untrusted snapshot")
    doc = json.loads(public_json.decode("utf-8"), object_pairs_hook=inventory._pairs,
                     parse_constant=inventory._float)
    control._object(doc, {"schema", "snapshot_id", "valid_until", "keys", "branches",
                          "revoked_receipts", "operational_evidence_sha256"}, "snapshot")
    if (doc["schema"] != "alice-operational-trust-v1"
            or type(doc["keys"]) is not list or not doc["keys"]
            or type(doc["branches"]) is not list or not doc["branches"]):
        raise ValueError("invalid operational snapshot")
    admitted = _strings(doc["operational_evidence_sha256"])
    if not all(map(inventory._digest, admitted)):
        raise ValueError("invalid evidence fingerprint")
    profiles = []
    for row in doc["branches"]:
        control._object(row, {"branch", "evidence_key_id", "approval_key_id", "users"}, "profile")
        profiles.append(h5.BranchTrust(row["branch"], row["evidence_key_id"],
                                       row["approval_key_id"], _strings(row["users"])))

    root = h5._absolute(str(secret_dir))
    if root.resolve(strict=True) != root or root.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("use a private directory outside the checkout without symlinks")
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _private(os.fstat(directory), stat.S_ISDIR)
        keys = tuple(_issuer(directory, row) for row in doc["keys"])
    finally:
        os.close(directory)
    registry = h5.TrustRegistry(doc["snapshot_id"], keys, tuple(profiles),
                                _strings(doc["revoked_receipts"]), doc["valid_until"])
    for profile in profiles:
        registry.resolve(profile.branch, int(time.time()))
    h5.Preflight(registry, manifests)  # Reject ambiguous inventories at installation.
    return ProvisionedHost(registry, pinned_sha256, admitted, manifests)


def verify_content(plan, graph, manifest: h5.FileManifest, descriptors: dict[str, int]) -> control.Binding:
    """Future consumer contract: hash borrowed, immutable descriptors; no open/seek/close or grant."""
    binding = control.bind(plan, graph)
    h5._files(manifest, graph, int(time.time()))
    if type(descriptors) is not dict or descriptors.keys() != {item.artifact.id for item in manifest.files}:
        raise ValueError("descriptors must cover exactly the graph inputs")
    descriptors = descriptors.copy()

    def check_descriptor(entry):
        fd = descriptors[entry.artifact.id]
        if type(fd) is not int or h5.FileIdentity.from_stat(os.fstat(fd)) != entry.identity:
            raise ValueError("descriptor is not the declared file")
        return fd

    for item in manifest.files:
        fd = check_descriptor(item)
        digest = hashlib.sha256()
        offset = 0
        while offset < item.identity.size:
            chunk = os.pread(fd, min(1024 * 1024, item.identity.size - offset), offset)
            if not chunk:
                raise ValueError("incomplete content")
            digest.update(chunk)
            offset += len(chunk)
        if not hmac.compare_digest(digest.hexdigest(), item.artifact.sha256):
            raise ValueError(f"{item.artifact.id}: content digest mismatch")
    for item in manifest.files:
        check_descriptor(item)
    h5._files(manifest, graph, int(time.time()))
    return binding
