"""Read-only adapter for a private registry snapshot maintained by the host."""
from contextlib import contextmanager
from dataclasses import fields
import json
import os
from pathlib import Path
import re
import stat
import time

from . import compatibility_gate as gate
from .branch_coordinator import BranchPolicy
from .engines import Engine
from .route_adapter import _exact
from .trusted_host import Claim, Grant, SignedClaim

_TYPES = {cls.__name__: cls for cls in (
    Claim, gate.VerifiedEvidence, gate.Operation, gate.Configuration, gate.Step,
    gate.Operand, gate.Artifact, gate.ReviewAction,
)}
_ENUMS = {cls.__name__: cls for cls in (gate.Property, gate.EvidenceDomain, gate.Finding)}
_MAX_JSON = 2_000_000


def object_fields(value, names, context):
    if type(value) is not dict or value.keys() != set(names.split()):
        raise ValueError(f"{context}: expected exactly {names}")
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path, *, private=False):
    flags = os.O_RDONLY | os.O_NONBLOCK
    if private:
        flags |= os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"not a regular file: {path}")
        if private and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError(f"registry file must be private to the Termux user: {path}")
        data = stream.read(_MAX_JSON + 1)
    if len(data) > _MAX_JSON:
        raise ValueError(f"JSON file exceeds {_MAX_JSON} bytes: {path}")
    return data


def parse_json(data):
    return json.loads(data, object_pairs_hook=_unique)


def decode(value, depth=0):
    """Inverse of signing_bytes' tagged JSON payload; never load executable objects."""
    if depth > 32:
        raise ValueError("tagged payload is too deeply nested")
    if type(value) in (str, int, type(None)):
        return value
    if type(value) is not list or not value or type(value[0]) is not str:
        raise ValueError("invalid tagged payload")
    tag, *members = value
    if tag == "tuple":
        return tuple(decode(item, depth + 1) for item in members)
    if len(members) != 1:
        raise ValueError(f"invalid tagged payload: {tag}")
    body = members[0]
    if tag in _ENUMS and type(body) is str:
        return _ENUMS[tag](body)
    if tag not in _TYPES or type(body) is not dict:
        raise ValueError(f"unknown or invalid tag: {tag}")
    cls = _TYPES[tag]
    object_fields(body, " ".join(f.name for f in fields(cls)), tag)
    return cls(**{name: decode(item, depth + 1) for name, item in body.items()})


def _hex(value, size, label):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{" + str(2 * size) + "}", value):
        raise ValueError(f"{label}: expected {size} bytes as lowercase hex")
    return bytes.fromhex(value)


def _array(value, name):
    if type(value) is not list:
        raise ValueError(f"{name}: expected array")
    return value


class FileRegistry:
    """Single-process snapshot reader. Only the trusted custodian may replace the file."""

    def __init__(self, path: Path, routes, sources):
        self.path = path.absolute()
        directory = self.path.parent.resolve(strict=True).stat()
        if directory.st_uid != os.getuid() or directory.st_mode & 0o077:
            raise ValueError("registry directory must be private to the Termux user")
        self._routes = {route.operation.attempt_id: route for route in routes}
        self._sources = sources
        self.problem = None

    @contextmanager
    def open_artifact(self, source_id):
        ref, path = self._sources[source_id]
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
            yield ref, stream

    def policy(self, operation):
        self.problem = None
        try:
            route = self._routes[operation.attempt_id]
            if not _exact(route.operation, operation):
                raise ValueError("operation differs from the prepared operation")
            raw = read_json(self.path, private=True)
            data = object_fields(parse_json(raw),
                                 "schema_version valid_from expires grants policies claims revoked_signatures",
                                 "host registry")
            start, end = data["valid_from"], data["expires"]
            if (type(data["schema_version"]) is not int or data["schema_version"] != 1
                    or type(start) is not int or type(end) is not int
                    or not start <= time.time_ns() // 1_000_000_000 < end):
                raise ValueError("registry schema or snapshot validity interval is invalid")
            policies = []
            for item in _array(data["policies"], "policies"):
                p = object_fields(item, "operation branch revision reason allow_alternative", "policy")
                if _exact(decode(p["operation"]), operation):
                    policies.append(p)
            if len(policies) != 1:
                raise ValueError(f"{operation.attempt_id}: missing or ambiguous exact host policy")
            p = policies[0]
            grants = []
            for item in _array(data["grants"], "grants"):
                g = object_fields(item, "issuer public_key authority domain property method_revision", "grant")
                for name in ("issuer", "authority", "method_revision"):
                    if type(g[name]) is not str or not g[name].strip():
                        raise ValueError(f"grant: missing {name}")
                if g["domain"] != gate.EvidenceDomain.OPERATIONAL.value:
                    raise ValueError("grant: only the operational domain is accepted")
                grants.append(Grant(g["issuer"], _hex(g["public_key"], 32, "public_key"),
                                    g["authority"], gate.EvidenceDomain(g["domain"]),
                                    gate.Property(g["property"]), g["method_revision"]))
            records = []
            for item in _array(data["claims"], "claims"):
                item = object_fields(item, "claim signature", "signed claim")
                claim = decode(item["claim"])
                if (type(claim) is not Claim or type(claim.evidence) is not gate.VerifiedEvidence
                        or type(claim.evidence.operation) is not gate.Operation
                        or claim.evidence.domain is not gate.EvidenceDomain.OPERATIONAL):
                    raise ValueError("claim must contain operational evidence for a typed operation")
                sig = _hex(item["signature"], 64, "signature")
                if _exact(claim.evidence.operation, operation):
                    records.append(SignedClaim(claim, sig))
            if not grants or not records:
                raise ValueError(f"{operation.attempt_id}: missing operational grants or exact signed claims")
            self._snapshot, self._expires, self._operation = raw, end, operation
            self._grants, self._records = tuple(grants), tuple(records)
            self._revoked = frozenset(_hex(s, 64, "revoked_signature")
                                      for s in _array(data["revoked_signatures"], "revoked_signatures"))
            return BranchPolicy(Engine(p["branch"]), route, p["revision"], p["reason"], p["allow_alternative"])
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.problem = str(exc)
            raise

    def grants(self):
        return self._grants

    def records(self, operation):
        if not _exact(operation, self._operation):
            raise ValueError("registry snapshot belongs to a different operation")
        return self._records

    def active(self, record):
        if record.signature in self._revoked:
            self.problem = f"{record.claim.evidence.id}: revoked claim"
            return False
        try:
            current = (read_json(self.path, private=True) == self._snapshot
                       and time.time_ns() // 1_000_000_000 < self._expires)
        except (OSError, ValueError):
            current = False
        if not current:
            self.problem = "registry snapshot changed, expired or became unavailable"
        return current and record in self._records
