"""Host-only composition for signed, operation-scoped evidence. No execution port."""
from dataclasses import dataclass, fields
import hashlib
import json
import os
import stat
import time
from typing import ContextManager, BinaryIO, Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from . import compatibility_gate as gate
from .branch_coordinator import Authorization, BranchCoordinator, BranchOutcome, BranchPolicy
from .route_adapter import PreparedRoute, _exact


@dataclass(frozen=True)
class Claim:
    issuer: str
    valid_from: int
    expires: int
    evidence: gate.VerifiedEvidence


@dataclass(frozen=True)
class SignedClaim:
    claim: Claim
    signature: bytes


@dataclass(frozen=True)
class Grant:
    issuer: str
    public_key: bytes
    authority: str
    domain: gate.EvidenceDomain
    property: gate.Property
    method_revision: str


class HostRegistry(Protocol):
    """Trusted dependencies, provisioned independently of requests."""

    def policy(self, operation: gate.Operation) -> BranchPolicy: ...
    def grants(self) -> tuple[Grant, ...]: ...
    def records(self, operation: gate.Operation) -> tuple[SignedClaim, ...]: ...
    def active(self, record: SignedClaim) -> bool: ...
    def artifact(self, source_id: str) -> tuple[str, bytes]: ...


class FileHostRegistry(HostRegistry, Protocol):
    """Optional host port for a fresh, seekable, read-only regular file."""

    def open_artifact(self, source_id: str) -> ContextManager[tuple[str, BinaryIO]]: ...


MAX_INPUT_BYTES = 100_000_000
IO_CHUNK = 256 * 1024


def _verify_file(registry, artifact, snapshot=None):
    """Hash the bytes of one opened file; optionally pin those exact bytes on disk."""
    with registry.open_artifact(artifact.id) as (ref, stream):
        try:
            import fcntl

            descriptor = stream.fileno()
            flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
            read_only = (flags & os.O_ACCMODE) == os.O_RDONLY
        except (ImportError, AttributeError, OSError, TypeError, ValueError) as exc:
            raise ValueError('cannot determine artifact descriptor access mode') from exc
        if not read_only:
            raise ValueError('artifact descriptor must be read-only')
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_INPUT_BYTES:
            raise ValueError('expected nonempty input file within 100 MB')
        if not _exact(ref, artifact.immutable_ref):
            raise ValueError('artifact reference mismatch')
        stream.seek(0)
        digest = hashlib.sha256()
        remaining = info.st_size
        while remaining:
            chunk = stream.read(min(remaining, IO_CHUNK))
            if not chunk:
                raise ValueError('truncated input artifact')
            remaining -= len(chunk)
            digest.update(chunk)
            if snapshot is not None and snapshot.write(chunk) != len(chunk):
                raise OSError('short input snapshot write')
        if stream.read(1) or digest.hexdigest() != artifact.sha256:
            raise ValueError('artifact length or hash mismatch')
        return info.st_size


def _encode(value):
    # Closed, tagged schema: JSON alone would conflate enum/string or list/tuple.
    kind = type(value)
    if kind in (str, int, type(None)):
        return value
    if kind is tuple:
        return ['tuple', *map(_encode, value)]
    if kind in (gate.Property, gate.EvidenceDomain, gate.Finding):
        return [kind.__name__, value.value]
    if kind in (Claim, gate.VerifiedEvidence, gate.Operation, gate.Configuration,
                gate.Step, gate.Operand, gate.Artifact, gate.ReviewAction):
        return [kind.__name__, {f.name: _encode(getattr(value, f.name)) for f in fields(value)}]
    raise ValueError('unsupported signed field')


def signing_bytes(claim: Claim) -> bytes:
    """V1 signing format, shared with issuers. No signing keys in this module."""
    payload = json.dumps(_encode(claim), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return b'Alice.SDV-SDI.evidence.v1\x00' + payload.encode('utf-8')


def _verify_artifacts(registry, op):
    if not _exact(op.mix, op.provider_input):
        raise ValueError('provider input differs from Mix')
    sources = {op.mix}
    for step in op.steps:
        if step.materialized is not None:
            sources.add(step.materialized)
        sources.update(term.source for term in step.operands if type(term.source) is gate.Artifact)
    if len({a.immutable_ref for a in sources}) != len(sources):
        raise ValueError('ambiguous immutable references')
    for artifact in sources:
        if hasattr(registry, "open_artifact"):
            _verify_file(registry, artifact)
            continue
        ref, content = registry.artifact(artifact.id)
        if (type(content) is not bytes or not content or not _exact(ref, artifact.immutable_ref)
                or hashlib.sha256(content).hexdigest() != artifact.sha256):
            raise ValueError('artifact mismatch')


class _AccreditationService:
    def __init__(self, registry: HostRegistry):
        self.registry = registry

    def current_evidence(self, operation: gate.Operation) -> tuple[gate.VerifiedEvidence, ...]:
        registry = self.registry
        records = registry.records(operation)
        grants = registry.grants()
        if type(records) is not tuple or type(grants) is not tuple:
            raise ValueError('incomplete registry snapshot')
        _verify_artifacts(registry, operation)
        verified = []
        for record in records:
            if type(record) is not SignedClaim or type(record.claim) is not Claim:
                raise ValueError('unsigned evidence')
            claim = record.claim
            item = claim.evidence
            if (type(claim.issuer) is not str or not claim.issuer.strip()
                    or type(claim.valid_from) is not int or type(claim.expires) is not int
                    or type(record.signature) is not bytes or gate._check_record(operation, item)
                    or not _exact(item.operation, operation)):
                raise ValueError('invalid claim or scope')
            matches = [grant for grant in grants if _exact(
                (grant.issuer, grant.authority, grant.domain, grant.property, grant.method_revision),
                (claim.issuer, item.authority, item.domain, item.property, item.method_revision))]
            if len(matches) != 1 or type(matches[0].public_key) is not bytes:
                raise ValueError('missing or ambiguous authority')
            key = matches[0].public_key
            if any(g.public_key == key and g.issuer != claim.issuer for g in grants):
                raise ValueError('key shared across issuers')
            Ed25519PublicKey.from_public_bytes(key).verify(record.signature, signing_bytes(claim))
            if registry.active(record) is not True:
                raise ValueError('revoked or unknown claim')
            verified.append(item)

        now = time.time_ns() // 1_000_000_000
        if any(not r.claim.valid_from <= now < r.claim.expires for r in records):
            raise ValueError('claim outside validity interval')
        # Never expose a partially verified batch to the gate.
        return tuple(verified)


class TrustedHost:
    """Construct once in the host, never from a request or manifest."""

    def __init__(self, registry: HostRegistry):
        self._registry = registry
        self._coordinator = BranchCoordinator(service=_AccreditationService(registry))

    def authorize(self, route: PreparedRoute) -> BranchOutcome:
        return self._check(route, None, initial=True)

    def revalidate(self, authorization: Authorization, route: PreparedRoute) -> BranchOutcome:
        return self._check(route, authorization, initial=False)

    def _check(self, route, authorization, *, initial):
        try:
            policy = self._registry.policy(route.operation)
            if initial:
                return self._coordinator.authorize(route, policy)
            return self._coordinator.revalidate(authorization, route, policy)
        except Exception:
            return BranchOutcome(gate.Status.ABSTENTION, 'host policy or scope unavailable')
