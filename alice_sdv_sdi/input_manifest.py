"""Validate an explicit manifest and build a catalog without accessing audio."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Any

from mata.streaming import AudioInfo, Result, Status

from .engines import Artifact, Family, ModelRun, RECIPES, Role, Run, Stem
from .orchestrator import Catalog, DerivationReference, build_catalog


@dataclass(frozen=True, order=True)
class Diagnostic:
    kind: str
    record_id: str
    pass_id: str
    message: str


@dataclass(frozen=True, order=True)
class SourceReference:
    source_id: str
    location: str
    m1_reference: str
    sha256: str | None


@dataclass(frozen=True)
class Ingestion:
    catalog: Catalog | None
    accepted: tuple[str, ...]
    rejected: tuple[Diagnostic, ...]
    sources: tuple[SourceReference, ...]
    configurations: tuple[tuple[str, str], ...]


class _Invalid(ValueError):
    pass


def _object(value: Any, keys: set[str], name: str) -> dict:
    if type(value) is not dict or set(value) != keys:
        raise _Invalid(f"{name}: expected exactly fields {', '.join(sorted(keys))}")
    return value


def _text(value: Any, name: str) -> str:
    if type(value) is not str or not value.strip():
        raise _Invalid(f"{name}: expected nonempty string")
    return value


def _sha(value: Any, name: str) -> str:
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise _Invalid(f"{name}: expected lowercase SHA-256")
    return value


def _integer(value: Any, name: str, *, nullable: bool = False) -> int | None:
    if nullable and value is None:
        return None
    if type(value) is not int or value < 0:
        raise _Invalid(f"{name}: expected nonnegative integer" + (" or null" if nullable else ""))
    return value


def _configuration(value: Any) -> str:
    def valid(item: Any) -> bool:
        if item is None or type(item) in (bool, int, str):
            return True
        if type(item) is float:
            return math.isfinite(item)
        if type(item) is list:
            return all(valid(x) for x in item)
        if type(item) is dict:
            return all(type(k) is str and valid(v) for k, v in item.items())
        return False

    if type(value) is not dict or not valid(value):
        raise _Invalid("configuration: expected finite JSON object with string keys")
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


_INFO = {"container", "subtype", "bits", "sample_rate", "channels", "frames",
         "size_bytes", "storage_bits", "numeric_type"}
_RESULT = {"status", "expected_frames", "completed_frames", "completed_blocks",
           "affected_block", "affected_start", "affected_end", "reason", "sample_rate",
           "sha256", "info"}
_ARTIFACT = {"source_id", "location", "sha256", "m1_reference", "m1"}


def _artifact(value: Any) -> tuple[Artifact, SourceReference]:
    a = _object(value, _ARTIFACT, "artifact")
    sid = _text(a["source_id"], "source_id")
    location = _text(a["location"], "location")
    ref = _text(a["m1_reference"], "m1_reference")
    m = _object(a["m1"], _RESULT, "m1")
    try:
        status = Status(_text(m["status"], "m1.status"))
    except ValueError as exc:
        raise _Invalid("m1.status: unknown MATA status") from exc
    complete = status is Status.COMPLETE
    declared_hash = (_sha(a["sha256"], "artifact.sha256")
                     if complete or a["sha256"] is not None else None)
    observed_hash = (_sha(m["sha256"], "m1.sha256")
                     if complete or m["sha256"] is not None else None)
    if observed_hash is not None and observed_hash != declared_hash:
        raise _Invalid("artifact.sha256 differs from m1.sha256")
    fields = {}
    for key in ("expected_frames", "affected_block", "affected_start", "affected_end", "sample_rate"):
        fields[key] = _integer(m[key], "m1." + key, nullable=True)
    for key in ("completed_frames", "completed_blocks"):
        fields[key] = _integer(m[key], "m1." + key)
    if m["reason"] is not None:
        _text(m["reason"], "m1.reason")
    audio_info = None
    if complete or m["info"] is not None:
        info = _object(m["info"], _INFO, "m1.info")
        iv = {k: _integer(info[k], "m1.info." + k)
              for k in ("bits", "sample_rate", "channels", "frames", "size_bytes", "storage_bits")}
        for key in ("container", "subtype", "numeric_type"):
            iv[key] = _text(info[key], "m1.info." + key)
        if not all(iv[k] > 0 for k in ("bits", "sample_rate", "channels", "frames", "storage_bits")):
            raise _Invalid("m1.info: geometry and bit depths must be positive")
        if fields["sample_rate"] != iv["sample_rate"]:
            raise _Invalid("m1.sample_rate conflicts with m1.info.sample_rate")
        if fields["completed_frames"] > iv["frames"]:
            raise _Invalid("m1.completed_frames exceeds m1.info.frames")
        audio_info = AudioInfo(**iv)
    if complete and (
        fields["expected_frames"] != iv["frames"]
        or fields["completed_frames"] != iv["frames"]
        or fields["completed_blocks"] < 1
        or any(fields[k] is not None for k in ("affected_block", "affected_start", "affected_end"))
        or m["reason"] is not None
    ):
        raise _Invalid("m1: complete status conflicts with coverage or failure details")
    read = Result(status=status, reason=m["reason"], sha256=observed_hash, info=audio_info, **fields)
    return Artifact(sid, read), SourceReference(sid, location, ref, declared_hash)


def _safe_id(value: Any, key: str) -> str:
    return value.get(key, "?") if type(value) is dict and type(value.get(key)) is str else "?"


def ingest(manifest: Any) -> Ingestion:
    """Atomically validate declared M1 records, then invoke the existing catalog builder.

    Source references and M1 data are supplied declarations, not independently verified.
    Any diagnostic rejects the whole manifest; no partial catalog is returned.
    """
    errors: list[Diagnostic] = []
    valid: list[str] = []
    sources: list[SourceReference] = []
    configurations: list[tuple[str, str]] = []

    def fail(kind: str, rid: str, pid: str, exc: Exception | str) -> None:
        errors.append(Diagnostic(kind, rid, pid, str(exc)))

    try:
        data = _object(manifest, {"schema_version", "song_id", "run_id", "mix", "passes",
                                  "stems", "derivations"}, "manifest")
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise _Invalid("schema_version: only integer 1 is supported")
        song_id, run_id = _text(data["song_id"], "song_id"), _text(data["run_id"], "run_id")
        for key in ("passes", "stems", "derivations"):
            if type(data[key]) is not list:
                raise _Invalid(f"{key}: expected array")
        mix, mix_source = _artifact(data["mix"])
    except _Invalid as exc:
        return Ingestion(None, (), (Diagnostic("manifest", "?", "", str(exc)),), (), ())
    run = Run(run_id, song_id, mix)
    sources.append(mix_source)
    valid.append("mix:" + mix.source_id)

    def duplicate_ids(items: list, key: str) -> set[str]:
        counts = Counter(item[key] for item in items if type(item) is dict
                         and type(item.get(key)) is str and item[key].strip())
        return {name for name, count in counts.items() if count > 1}

    duplicate_passes = duplicate_ids(data["passes"], "pass_id")
    duplicate_stems = duplicate_ids(data["stems"], "stem_id")
    passes: dict[str, ModelRun] = {}
    for p in data["passes"]:
        pid = _safe_id(p, "pass_id")
        try:
            p = _object(p, {"pass_id", "mix_source_id", "provider", "family", "model", "checkpoint",
                            "version", "configuration", "configuration_sha256", "add_opt2"}, "pass")
            pid = _text(p["pass_id"], "pass_id")
            if pid in duplicate_passes:
                raise _Invalid("duplicate pass_id")
            if p["mix_source_id"] != mix.source_id or type(p["mix_source_id"]) is not str:
                raise _Invalid("mix_source_id does not identify the original Mix")
            try:
                family = Family(_text(p["family"], "family"))
            except ValueError as exc:
                raise _Invalid("unknown family") from exc
            config = _configuration(p["configuration"])
            chash = _sha(p["configuration_sha256"], "configuration_sha256")
            if hashlib.sha256(config.encode("ascii")).hexdigest() != chash:
                raise _Invalid("configuration_sha256 does not match canonical configuration")
            opt = p["add_opt2"]
            if opt is not None and (type(opt) is not int or opt not in (0, 1)):
                raise _Invalid("add_opt2 must be integer 0 or 1 or null")
            if family is Family.KARAOKE and opt is None:
                raise _Invalid("Karaoke requires add_opt2")
            model = ModelRun(pid, run, family, _text(p["provider"], "provider"),
                             _text(p["model"], "model"), _text(p["checkpoint"], "checkpoint"),
                             _text(p["version"], "version"), chash, opt)
            passes[pid] = model
            configurations.append((pid, config))
            valid.append("pass:" + pid)
        except _Invalid as exc:
            fail("pass", pid, pid, exc)

    stems: dict[str, Stem] = {}
    stem_sources: dict[str, SourceReference] = {}
    for entry in data["stems"]:
        sid, pid = _safe_id(entry, "stem_id"), _safe_id(entry, "pass_id")
        try:
            entry = _object(entry, {"stem_id", "pass_id", "origin_pass_id", "slot", "role", "semantics_ref", "artifact"}, "stem")
            sid, pid = _text(entry["stem_id"], "stem_id"), _text(entry["pass_id"], "pass_id")
            if sid in duplicate_stems:
                raise _Invalid("duplicate stem_id")
            if pid not in passes:
                raise _Invalid("pass_id is missing, invalid or duplicated")
            if _text(entry["origin_pass_id"], "origin_pass_id") != pid:
                raise _Invalid("origin_pass_id conflicts with pass_id")
            try:
                role = Role(_text(entry["role"], "role"))
            except ValueError as exc:
                raise _Invalid("unknown role") from exc
            artifact, source = _artifact(entry["artifact"])
            stem = Stem(_text(entry["slot"], "slot"), role, artifact, passes[pid],
                        _text(entry["semantics_ref"], "semantics_ref"))
            stems[sid], stem_sources[sid] = stem, source
            valid.append("stem:" + sid)
        except _Invalid as exc:
            fail("stem", sid, pid, exc)

    all_sources = [mix_source] + list(stem_sources.values())
    counts = Counter(source.source_id for source in all_sources)
    for source_id in sorted(k for k, n in counts.items() if n > 1):
        fail("artifact", source_id, "", "duplicate source_id across Mix or stems")

    pair_counts = Counter((stem.origin.pass_id, stem.slot) for stem in stems.values())
    for pid, slot in sorted(key for key, n in pair_counts.items() if n > 1):
        fail("stem", slot, pid, "duplicate slot within pass")

    refs: list[DerivationReference] = []
    duplicate_derivations = duplicate_ids(data["derivations"], "derivation_id")
    recipe_counts = Counter((d["pass_id"], d["recipe_id"]) for d in data["derivations"]
                            if type(d) is dict and type(d.get("pass_id")) is str
                            and type(d.get("recipe_id")) is str)
    for entry in data["derivations"]:
        did, pid = _safe_id(entry, "derivation_id"), _safe_id(entry, "pass_id")
        try:
            entry = _object(entry, {"derivation_id", "pass_id", "recipe_id", "stem_ids", "semantics_ref"}, "derivation")
            did, pid = _text(entry["derivation_id"], "derivation_id"), _text(entry["pass_id"], "pass_id")
            recipe_id = _text(entry["recipe_id"], "recipe_id")
            if did in duplicate_derivations or recipe_counts[pid, recipe_id] > 1:
                raise _Invalid("duplicate derivation_id or pass/recipe")
            if pid not in passes:
                raise _Invalid("pass_id is missing, invalid or duplicated")
            if type(entry["stem_ids"]) is not list or not all(type(x) is str and x.strip() for x in entry["stem_ids"]):
                raise _Invalid("stem_ids must be an array of nonempty strings")
            ids = entry["stem_ids"]
            if len(ids) != len(set(ids)):
                raise _Invalid("duplicate stem_id in derivation")
            if any(sid not in stems for sid in ids):
                raise _Invalid("stem_id is missing, invalid or duplicated")
            operands = tuple(stems[sid] for sid in ids)
            if any(stem.origin.pass_id != pid for stem in operands):
                raise _Invalid("derivation stems must originate from the declared pass")
            recipe = next((r for r in RECIPES if r.id == recipe_id and r.family is passes[pid].family), None)
            if recipe is None or len(recipe.terms) <= 1:
                raise _Invalid("recipe_id is not an existing derived recipe for this family")
            required = {(slot, role) for slot, _, role in recipe.terms if role is not None}
            if {(stem.slot, stem.role) for stem in operands} != required or len(operands) != len(required):
                raise _Invalid("stems do not match the recipe's required slots and roles")
            refs.append(DerivationReference(passes[pid], recipe_id, operands,
                                            _text(entry["semantics_ref"], "semantics_ref")))
            valid.append("derivation:" + did)
        except _Invalid as exc:
            fail("derivation", did, pid, exc)

    if errors:
        return Ingestion(None, (), tuple(sorted(errors)), (), ())
    sources.extend(stem_sources.values())
    catalog = build_catalog(run, passes.values(), stems.values(), derivations=refs)
    return Ingestion(catalog, tuple(sorted(valid)), (), tuple(sorted(sources)), tuple(sorted(configurations)))
