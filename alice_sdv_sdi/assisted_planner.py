"""Hito 1: inventory saved Prueba B evidence without opening its artifacts."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re


CATALOG_VERSION = "alice-assisted-catalog-v1"
CATALOG = {
    "mt_163": ("bs-polarformer", "BS PolarFormer"),
    "mt_171": ("bs-roformer-124", "BS-Roformer"),
    "mt_81": ("bs-roformer-2025-07", "BS-Roformer"),
    "mt_4": ("mel-band-roformer", "Mel-Band RoFormer"),
    "mt_189": ("subroformer", "SubRoformer"),
}
# Family, model, direct base slot, legacy role and explicit semantic scope.
BRANCHES = {
    "SDV": ("Reverb Removal", "mt_9", "B", "instrumental", "INSTRUMENTAL_ESTIMATE", "rr-b"),
    "SDI": ("MVSEP Karaoke", "mt_8", "E", "vocals", "FULL_VOCAL_ESTIMATE", "k-e"),
}
BASE_SLOTS = {
    "SDV": {"A": ("restored", "composite"), "B": ("instrum", "instrumental"),
            "D": ("noreverb", "vocal")},
    "SDI": {"E": ("vocals-full", "vocal"), "C": ("vocals-back", "vocal"),
            "D": ("vocals-lead", "vocal")},
}


def _obj(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected JSON object")
    return value


def _optional(value, label):
    return {} if value is None else _obj(value, label)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def _read(path, schema):
    # Only explicitly supplied JSON documents are read; embedded paths are data.
    path = Path(path)
    target = path.resolve()
    if path.suffix != ".json" or target.suffix != ".json" or not target.is_file():
        raise ValueError(f"{path}: expected a regular .json file")
    raw = target.read_bytes()
    data = _obj(json.loads(raw, object_pairs_hook=_pairs, parse_float=_float,
                           parse_constant=_float), str(path))
    if data.get("schema") != schema:
        raise ValueError(f"{path}: expected schema {schema}")
    return data, {"sha256": hashlib.sha256(raw).hexdigest(), "schema": schema}


def _ptr(*parts):
    return "/" + "/".join(key.replace("~", "~0").replace("/", "~1") for key in parts)


def _ref(reports, name, *parts):
    return {"report": name, **reports[name], "pointer": _ptr(*parts)}


def _hash_issues(sha, *records):
    return ["ARTIFACT_HASH_CONFLICT"] if _digest(sha) and any(
        _digest(other) and other != sha for other in (record.get("sha256") for record in records)
    ) else []


def _check_field(value, expected, field, problems, missing):
    if value is None:
        missing.add(f"{field}_MISSING")
    elif value != expected:
        problems.add(f"{field}_MISMATCH")


def _artifact(row, kind):
    if kind == "base":
        source = _optional(row.get("input"), "base.input")
        saved = _optional(row.get("saved_mata"), "base.saved_mata")
        return source, _optional(saved.get("read"), "saved_mata.read"), saved
    saved = _optional(row.get("evidence"), "support.evidence")
    read = _optional(saved.get("m1"), "support.evidence.m1")
    return read, read, saved


def _observations(saved):
    observations = saved.get("observations", [])
    if not isinstance(observations, list):
        raise ValueError("expected observation list")
    return [_obj(obs, "observation") for obs in observations]


def plan(dossier_path, *, review_path=None, declarations_path=None):
    """Return two read-only branch inventories, never an execution permission."""
    dossier, dossier_ref = _read(dossier_path, "alice-prueba-b-dossier-v1")
    reports = {"dossier": dossier_ref}
    song = dossier.get("song_id")
    mix = _obj(dossier.get("mix"), "mix")
    mix_read = _obj(mix.get("m1"), "mix.m1")
    mix_sha = mix_read.get("sha256")
    if (not _text(song) or not _digest(mix_sha) or mix.get("stage") != "PRE"
            or _hash_issues(mix_sha, *_observations(mix))):
        raise ValueError("invalid or contradictory original Mix identity")
    review = {}
    if review_path is not None:
        review, reports["review"] = _read(review_path, "alice-prueba-b-technical-review-v1")
        if (review.get("song_id") != song
                or _obj(review.get("mix"), "review.mix").get("sha256") != mix_sha):
            raise ValueError("review refers to a different song or Mix hash")
    declarations = {}
    if declarations_path is not None:
        declared, reports["declarations"] = _read(declarations_path, "alice-assisted-declarations-v1")
        if declared.get("song_id") != song or declared.get("mix_sha256") != mix_sha:
            raise ValueError("declarations refer to a different song or Mix hash")
        declarations = _obj(declared.get("artifacts"), "declarations.artifacts")

    base = _obj(dossier.get("base"), "base")
    support = _obj(dossier.get("support"), "support")
    review_branches = _optional(review.get("branches"), "review.branches")
    decisions = _optional(dossier.get("decisions"), "dossier.decisions")
    entries = []
    for branch in BRANCHES:
        group = _optional(base.get(branch), f"base.{branch}")
        for key, row in _optional(group.get("stems"), "base.stems").items():
            entries.append((branch, "base", key, group.get("family"),
                            _obj(row, "base stem"), ("base", branch, "stems", key)))
    for slug, group in support.items():
        for key, row in _obj(group, "support family").items():
            row = _obj(row, "support stem")
            # Canonical buckets are tied to role; a conflicting destination may not move a stem.
            branch = {"instrumental": "SDV", "vocals": "SDI"}.get(key)
            entries.append((branch, "support", key, slug, row, ("support", slug, key)))

    ids = Counter(row["source_id"] for _, _, _, _, row, _ in entries if _text(row.get("source_id")))
    hashes = Counter(source["sha256"] for _, kind, _, _, row, _ in entries
                     if _digest((source := _artifact(row, kind)[0]).get("sha256")))
    if declarations.keys() - ids.keys():
        raise ValueError("declaration refers to an unknown source_id")
    result = {}
    for branch, (family, model, direct, role, scope, route) in BRANCHES.items():
        prior = _optional(review_branches.get(branch), "review branch")
        result[branch] = {
            "state": "BLOCKED", "generation_authorized": False,
            "saved_decision": decisions.get(branch), "saved_review_decision": prior.get("decision"),
            "base": {"required_family": family, "required_model_id": model,
                     "individual_route": route, "state": "UNKNOWN", "artifacts": {}},
            "auxiliaries": [],
            "catalog_availability": dict.fromkeys(CATALOG, "UNKNOWN"),
        }

    unmapped = []
    for branch, kind, key, group, row, pointer in entries:
        sid = row.get("source_id")
        ref = _ref(reports, "dossier", *pointer)
        if branch is None:
            unmapped.append({"source_id": sid, "state": "EXCLUDED", "reason": "ROLE_MISMATCH",
                             "reference": ref})
            continue
        family, model, direct, role, scope, _ = BRANCHES[branch]
        source, read, saved = _artifact(row, kind)
        sha = source.get("sha256")
        levels = _optional(row.get("levels"), "dossier levels")
        provenance = _optional(row.get("provenance"), "provenance")
        decl = declarations.get(sid) if _text(sid) else None
        problems = set(_hash_issues(sha, read, levels, *_observations(saved)))
        missing = set()
        if not _text(sid) or not _digest(sha):
            missing.add("ARTIFACT_IDENTITY_MISSING")
        if ((_text(sid) and (ids[sid] > 1 or sid == "mix"))
                or (_digest(sha) and (hashes[sha] > 1 or sha == mix_sha))):
            problems.add("DUPLICATE_ARTIFACT_IDENTITY")
        if row.get("mix_ref") not in (None, "mix") or any(
            item.get("mix_sha256") not in (None, mix_sha) for item in (row, provenance, saved)
        ):
            problems.add("MIX_HASH_CONFLICT")
        if row.get("mix_ref") is None:
            missing.add("MIX_REFERENCE_MISSING")
        _check_field(row.get("destination"), branch, "BRANCH", problems, missing)
        _check_field(row.get("group"), kind.upper(), "GROUP", problems, missing)

        reviewing = None
        if kind == "base":
            expected = BASE_SLOTS[branch].get(key)
            for declared_family in (row.get("family"), group):
                _check_field(declared_family, family, "BASE_FAMILY", problems, missing)
            if expected is None:
                problems.add("SLOT_MISMATCH")
            else:
                _check_field(row.get("slot"), expected[0], "SLOT", problems, missing)
                _check_field(row.get("role"), expected[1], "ROLE", problems, missing)
            expected_model = model
        else:
            expected_model = row.get("catalog_model_id")
            registered = CATALOG.get(expected_model) if _text(expected_model) else None
            if expected_model is None:
                missing.add("CATALOG_MODEL_ID_MISSING")
            elif registered is None or registered[0] != group:
                problems.add("AUXILIARY_CATALOG_MISMATCH")
            else:
                result[branch]["catalog_availability"][expected_model] = "RECORDED"
                _check_field(row.get("family"), registered[1], "AUXILIARY_FAMILY", problems, missing)
            _check_field(row.get("role"), role, "ROLE", problems, missing)
            if provenance.get("slot") not in (None, role):
                problems.add("ROLE_MISMATCH")
            prior = _optional(review_branches.get(branch), "review branch")
            reviewing = _optional(prior.get("candidates"), "review candidates").get(group)
            if reviewing is not None:
                reviewing = _obj(reviewing, "review candidate")
                evidence = _optional(reviewing.get("evidence"), "review candidate evidence")
                problems.update(_hash_issues(sha, evidence))
                if (reviewing.get("source") != sid or reviewing.get("provenance") != row.get("provenance")
                        or reviewing.get("candidate_status") != row.get("historical_status")
                        or reviewing.get("evidence") != row.get("levels")):
                    problems.add("REVIEW_RECORD_CONFLICT")
                if reviewing.get("eligibility") != "ELIGIBLE_FOR_REVIEW":
                    missing.add("REVIEW_ELIGIBILITY_NOT_ESTABLISHED")
            elif review:
                missing.add("REVIEW_RECORD_MISSING")
        if provenance.get("model_id") not in (None, expected_model):
            problems.add("MODEL_ID_CONFLICT")
        refs = [ref]
        if reviewing is not None:
            refs.append(_ref(reports, "review", "branches", branch, "candidates", group))
        if decl is not None:
            refs.append(_ref(reports, "declarations", "artifacts", sid))
            decl = _obj(decl, "artifact declaration")
            if _hash_issues(sha, decl) or decl.get("mix_sha256") != mix_sha:
                problems.add("DECLARATION_HASH_CONFLICT")
            if not _digest(decl.get("sha256")):
                missing.add("DECLARATION_ARTIFACT_IDENTITY_MISSING")
            if decl.get("model_id") != expected_model:
                problems.add("MODEL_ID_CONFLICT")
            if kind != "base" or key == direct:
                _check_field(decl.get("semantic_scope"), scope, "SEMANTIC_SCOPE", problems, missing)
            if not _text(decl.get("semantics_ref")):
                missing.add("SEMANTICS_REFERENCE_MISSING")
        elif kind != "base" or key == direct:
            missing.add("EXPLICIT_ARTIFACT_DECLARATION_MISSING")

        state = "EXCLUDED" if problems else "UNKNOWN" if missing else "DOCUMENTED"
        record = {
            "source_id": sid, "sha256": sha, "state": state,
            "issues": sorted(problems | missing), "references": refs,
            "family": row.get("family"), "role": row.get("role"), "slot": row.get("slot"),
            "catalog_model_id": row.get("catalog_model_id"), "provenance": row.get("provenance"),
            "declaration": decl, "historical_status": row.get("historical_status"),
            "saved_measurement_state": saved.get("state", saved.get("status")),
            "saved_read_state": read.get("status"),
            "saved_comparison_state": _optional(row.get("comparison"), "comparison").get("status"),
            "saved_eligibility": reviewing.get("eligibility") if reviewing is not None else None,
        }
        if kind == "base":
            result[branch]["base"]["artifacts"][key] = record
            if key == direct:
                result[branch]["base"]["state"] = state
                if state == "DOCUMENTED":
                    result[branch]["state"] = "INVENTORIED"
        else:
            result[branch]["auxiliaries"].append(record)

    return {
        "schema": "alice-assisted-inventory-v1", "catalog_version": CATALOG_VERSION,
        "song_id": song, "generation_authorized": False, "audio_written": False,
        "inputs": reports, "mix": {"sha256": mix_sha, "status": mix.get("status"),
                                   "read_status": mix_read.get("status"),
                                   "completed_frames": mix_read.get("completed_frames"),
                                   "sample_rate": mix_read.get("sample_rate"),
                                   "reference": _ref(reports, "dossier", "mix")},
        "branches": result, "unmapped": unmapped,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dossier", required=True)
    parser.add_argument("--review")
    parser.add_argument("--declarations")
    args = parser.parse_args(argv)
    try:
        result = plan(args.dossier, review_path=args.review, declarations_path=args.declarations)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
