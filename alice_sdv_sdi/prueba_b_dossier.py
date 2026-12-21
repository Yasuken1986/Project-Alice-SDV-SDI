"""Assemble a full Prueba B dossier from saved JSON; never open media."""
from dataclasses import asdict
import json
import os
import re

from . import prueba_b as b
from .termux_cli import _ROUTE_INPUTS


# IDs already used by the local Prueba A CLI. Letters are scoped to a family.
BASE = {
    "SDV": ("Reverb Removal", {
        "A": ("rr_a", "restored", "composite"),
        "B": ("rr_b", "instrum", "instrumental"),
        "D": ("rr_d", "noreverb", "vocal"),
    }, ("M = A + C", "A = B + D", "E = C + D", "SDV-1 = M - B",
        "SDV-2 = M - A + D", "SDI-1 = M - E", "SDI-2 = M - C - D")),
    "SDI": ("MVSEP Karaoke", {
        "E": ("k_e", "vocals-full", "vocal"),
        "C": ("k_c", "vocals-back", "vocal"),
        "D": ("k_d", "vocals-lead", "vocal"),
    }, ("M = A + D", "A = B + C", "E = C + D", "SDV-1 = M - B",
        "SDV-2 = M - A + C", "SDI-1 = M - E", "SDI-2 = M - C - D")),
}
MODELS = dict(zip(b._FAMILIES, ("mt_171", "mt_4", "mt_163", "mt_189"), strict=True))


def _json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=b._unique, parse_constant=b._reject_constant)


def _saved_identity(path, sha, label):
    b._text(path, f"{label} path")
    if type(sha) is not str or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError(f"{label}: invalid saved SHA-256")


def _base_inputs(check_path, job_path, mix):
    if check_path is None and job_path is None:
        return {}, {}, "MISSING"
    expected = {"mix"} | {sid for _, stems, _ in BASE.values() for sid, _, _ in stems.values()}
    paths = {} if job_path is None else b._fields(_json(job_path), ("mix",), expected - {"mix"}, "base job")
    for key, value in paths.items():
        b._text(value, key)
    if check_path is None:
        same_mix = os.path.abspath(job_path.parent / paths["mix"]) == os.path.abspath(mix["path"])
        return ({k: {"path": os.path.abspath(job_path.parent / v)} for k, v in paths.items()}
                if same_mix else {}), {}, "PATH_ONLY" if same_mix else "MIX_MISMATCH"

    report = _json(check_path)
    if type(report) is not dict or report.get("status") != "LOCAL_CHECKS_PASSED":
        raise ValueError("expected a saved Prueba A local check report")
    inputs = b._fields(report.get("inputs"), ("mix",), expected - {"mix"}, "base check inputs")
    for key, record in inputs.items():
        if type(record) is not dict:
            raise ValueError(f"{key}: invalid base check input")
        _saved_identity(record.get("path"), record.get("sha256"), key)
    if inputs["mix"]["sha256"] != mix["m1"]["sha256"]:
        return {}, {}, "MIX_MISMATCH"
    if any(inputs[k]["path"] != os.path.abspath(job_path.parent / value)
           for k, value in paths.items() if k in inputs):
        raise ValueError("base job path differs from the saved check")
    # Local calculation run IDs are not separation pass IDs.
    runs = {}
    routes = report.get("routes", {})
    if type(routes) is not dict:
        raise ValueError("invalid base check routes")
    for route, slots in _ROUTE_INPUTS.items():
        run = routes.get(route)
        if isinstance(run, dict) and b._nonempty(run.get("run_id")):
            for sid in slots.values():
                runs.setdefault(sid, {})[route] = run["run_id"]
    return inputs, runs, "SAVED_MIX_HASH_MATCH"


def _base_levels(sid, analysis):
    entry = {"path": analysis.get("source"), "status": analysis.get("state"),
             "stage": "POST_BASE", "m1": analysis.get("read"),
             "observations": analysis.get("observations")}
    return b._level_evidence({sid: entry}, sid, "POST_BASE")


def analyze_base(job, report_path, output):
    """Measure the six base WAVs with the saved Prueba B spectral settings."""
    from mata.observers import Band, SpectrumConfig, State, analyze

    b._check_json_paths(output, job, report_path)
    if os.path.lexists(output):
        raise FileExistsError(output)
    ids = tuple(sid for _, stems, _ in BASE.values() for sid, _, _ in stems.values())
    paths = b._fields(_json(job), ids, ("mix",), "base job")
    report = b._load_abstaining_report(report_path)
    mix = b._level_evidence(report["sources"], "mix", "PRE")
    spec = b._fields(report.get("spectrum_config"),
                     ("window_frames", "hop_frames", "fft_frames", "window"), ("bands",),
                     "saved spectrum_config")
    bands = spec.get("bands", [])
    if not isinstance(bands, list):
        raise ValueError("spectrum_config.bands must be an array")
    try:
        config = SpectrumConfig(**{**spec, "bands": tuple(Band(**row) for row in bands)})
    except (TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f"invalid saved spectrum_config: {exc}") from exc
    resolved = {sid: (job.parent / b._text(paths[sid], sid)).resolve() for sid in ids}
    results = {}
    for sid, path in resolved.items():
        result = analyze(path, config)
        if not result.complete:
            raise ValueError(f"{sid}: {path}: {result.reason or result.state.value}")
        if result.source != str(path) or result.read is None or result.read.info is None:
            raise ValueError(f"{sid}: {path}: missing or mismatched source metadata")
        if result.read.info.container != "WAV":
            raise ValueError(f"{sid}: {path}: expected a WAV source")
        for obs in result.observations:
            if obs.state in (State.ERROR, State.PARTIAL):
                raise ValueError(f"{sid}: {path}: {obs.method}/{obs.channel}: "
                                 f"{obs.reason or obs.state.value}")
        saved = asdict(result)
        saved["observations"] = list(saved["observations"])
        if _base_levels(sid, saved)["frames"] != mix["frames"]:
            raise ValueError(f"{sid}: {path}: frame count differs from the saved Mix")
        results[sid] = saved
    b._write_json(output, results)


def dossier(report_path, output, *, base_check=None, base_job=None, base_mata=None):
    inputs = [path for path in (report_path, base_check, base_job, base_mata) if path is not None]
    b._check_json_paths(output, *inputs)
    report = b._load_abstaining_report(report_path)
    b._level_evidence(report["sources"], "mix", "PRE")
    mix = report["sources"]["mix"]
    base, runs, binding = _base_inputs(base_check, base_job, mix)
    if base_mata is not None and binding != "SAVED_MIX_HASH_MATCH":
        raise ValueError("base MATA observations require a saved base check bound to this Mix")
    mata = {} if base_mata is None else b._fields(
        _json(base_mata), (), {sid for _, stems, _ in BASE.values() for sid, _, _ in stems.values()},
        "base MATA analyses")
    result = {
        "schema": "alice-prueba-b-dossier-v1", "song_id": report["song_id"],
        "mix": mix, "base_mix_binding": binding, "base": {}, "support": {},
        "decisions": {"SDV": "ABSTAIN", "SDI": "ABSTAIN"},
        "audio_written": False, "generation_authorized": False,
        "saved_prueba_a_outputs": {sid: row for sid, row in report["sources"].items()
                                   if sid.startswith("prueba-a:")},
    }
    for engine, (family, stems, equations) in BASE.items():
        records = {}
        for letter, (sid, slot, role) in stems.items():
            saved = base.get(sid)
            geometry = ("NOT_AVAILABLE" if not saved or not saved.get("sha256") else
                        "SAVED_MATCH" if all(saved.get(k) == mix["m1"]["info"].get(k)
                                             for k in ("frames", "channels", "sample_rate")) else
                        "SAVED_MISMATCH")
            analysis = mata.get(sid)
            levels = None
            if sid in mata:
                if geometry != "SAVED_MATCH" or not isinstance(analysis, dict):
                    raise ValueError(f"{sid}: base MATA analysis lacks a matching base input")
                levels = _base_levels(sid, analysis)
                if (analysis["source"], levels["sha256"], levels["frames"]) != (
                        saved["path"], saved["sha256"], saved["frames"]):
                    raise ValueError(f"{sid}: base MATA does not match the saved check")
            records[letter] = {
                "source_id": sid, "group": "BASE", "family": family, "destination": engine,
                "slot": slot, "role": role, "mix_ref": "mix", "input": saved,
                "provenance": {"provider": "MVSEP", "model": None, "pass_id": None,
                               "status": "ROLE_DECLARED" if saved else "UNKNOWN"},
                "saved_prueba_a_runs": runs.get(sid, {}),
                "saved_mata": analysis,
                "evaluation": {"geometry": geometry, "mata_levels": levels,
                               "acoustic_compatibility": "NOT_VERIFIED"},
            }
        result["base"][engine] = {
            "family": family, "stems": records,
            "relations": [{"equation": eq, "status": "EXPLORATORY_NOT_EVALUATED",
                           "unregistered_symbols": sorted(set(re.findall(r"\b[A-E]\b", eq)) - records.keys())}
                          for eq in equations],
        }
    for slug, family in b._FAMILIES.items():
        roles = result["support"][slug] = {}
        for engine, (slot, role) in b._ROLES.items():
            candidate = report["branches"][engine.value]["candidates"][slug]
            sid = f"{slug}:{slot}"
            if (type(candidate) is not dict or candidate.get("family") != family.value
                    or candidate.get("required_role") != role.value
                    or candidate.get("source") not in (None, sid)):
                raise ValueError(f"{sid}: invalid saved candidate identity")
            source = report["sources"].get(sid) if candidate.get("source") == sid else None
            provenance = candidate.get("provenance")
            if provenance is not None and (type(provenance) is not dict
                    or provenance.get("slot") not in (None, slot)
                    or (provenance.get("provider") == "MVSEP"
                        and provenance.get("model_id") not in (None, MODELS[slug]))):
                raise ValueError(f"{sid}: inconsistent declared provenance")
            try:
                levels = b._level_evidence({sid: source}, sid, "POST_COMPLEMENT")
                if levels["frames"] != mix["m1"]["info"]["frames"]:
                    raise ValueError(f"{sid}: saved frame count differs from Mix")
            except ValueError as exc:
                levels, issue = None, str(exc)
            else:
                issue = None
            refs = ["B"] if slot == "instrumental" else ["E", "C", "D"]
            comparisons = {}
            for ref in refs:
                baseline = result["base"][engine.value]["stems"][ref]["evaluation"]["mata_levels"]
                comparisons[ref] = {
                    "status": "DESCRIPTIVE_ONLY" if levels and baseline else "NOT_AVAILABLE",
                    "base_levels": baseline["levels"] if baseline else None,
                    "support_levels": levels["levels"] if levels else None,
                }
            roles[slot] = {
                "source_id": sid, "group": "SUPPORT", "family": family.value,
                "model": (provenance or {}).get("model"), "catalog_model_id": MODELS[slug],
                "destination": engine.value, "role": slot, "mix_ref": "mix",
                "historical_status": candidate.get("status"), "provenance": provenance,
                "evidence": source, "levels": levels, "issue": issue,
                "comparison": {
                    "base_family": engine.value, "reference_levels": comparisons,
                    "status": "INSUFFICIENT_EVIDENCE",
                    "indicators": dict.fromkeys(("additional_information", "redundancy", "contradictions", "losses")),
                    "reason": "No paired base/stem measurements with established semantic equivalence.",
                },
            }
    result["coverage"] = {
        "base_registered": sum(row["input"] is not None for group in result["base"].values()
                               for row in group["stems"].values()),
        "base_with_saved_levels": sum(sid in mata for sid in base),
        "support_with_saved_levels": sum(row["levels"] is not None for group in result["support"].values()
                                        for row in group.values()),
        "expected_stems": 14,
    }
    b._write_json(output, result)
