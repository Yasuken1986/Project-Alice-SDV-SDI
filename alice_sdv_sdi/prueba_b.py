"""Prepare Prueba B evidence from existing local stems; never render or select a WAV."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import re
import stat
import sys

from mata.streaming import Status
from . import engines as motor
from .audio_integrity import MAX_INPUT_BYTES
from .termux_cli import _unique

_FAMILIES = {
    "bs-roformer-124": motor.Family.BS_ROFORMER,
    "mel-band-roformer": motor.Family.MEL_BAND,
    "bs-polarformer": motor.Family.BS_POLARFORMER,
    "subroformer": motor.Family.SUBROFORMER,
}
_ROLES = {
    motor.Engine.SDV: ("instrumental", motor.Role.INSTRUMENTAL),
    motor.Engine.SDI: ("vocals", motor.Role.VOCAL),
}
_BASELINES = {motor.Engine.SDV: ("rr-b", "rr-a-minus-d"),
              motor.Engine.SDI: ("k-e", "k-c-plus-d")}
_PASS_FIELDS = ("pass_id", "provider", "model", "checkpoint", "version", "config_sha256")
_PROVENANCE_FIELDS = (*_PASS_FIELDS, "model_id")
_IDENTITY_FIELDS = ("provider", "model", "model_id", "slot", "semantics_ref")
_AUDIO_SUBTYPES = {"PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"}
_REPORT_SCHEMA = "alice-prueba-b-preflight-v1"


def _fields(value, required, optional, label):
    if (type(value) is not dict or not set(required) <= value.keys()
            or value.keys() - set(required) - set(optional)):
        raise ValueError(f"{label}: required keys {sorted(required)}; optional keys {sorted(optional)}")
    return value


def _text(value, label):
    if type(value) is not str or not value.strip():
        raise ValueError(f"{label}: expected a nonempty string")
    return value


def _drop_unknown_fields(record, fields):
    # Internally use a single representation for omitted and explicitly null fields.
    for field in fields:
        if field in record and record[field] is None:
            del record[field]


def _load(path):
    with path.open("rb") as stream:
        raw = stream.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("job JSON exceeds 65536 bytes")
    job = _fields(json.loads(raw, object_pairs_hook=_unique), ("song_id", "mix", "families"),
                  ("prueba_a",), "job")
    _text(job["song_id"], "song_id")
    _text(job["mix"], "mix")
    for slug, spec in _fields(job["families"], (), _FAMILIES, "families").items():
        _fields(spec, (), (*_PROVENANCE_FIELDS, "instrumental", "vocals"), slug)
        _drop_unknown_fields(spec, _PROVENANCE_FIELDS)
        for field in _PROVENANCE_FIELDS:
            if field in spec:
                _text(spec[field], f"{slug}.{field}")
        mvsep = spec.get("provider") == "MVSEP" and "model_id" in spec
        if mvsep and not re.fullmatch(r"mt_[0-9]+", spec["model_id"]):
            raise ValueError(f"{slug}.model_id: expected MVSEP mt_<digits>")
        if "model_id" in spec and spec.get("pass_id") == spec["model_id"]:
            raise ValueError(f"{slug}.pass_id: model_id is not a pass identifier")
        if "config_sha256" in spec and not re.fullmatch(r"[0-9a-f]{64}", spec["config_sha256"]):
            raise ValueError(f"{slug}.config_sha256: expected 64 lowercase hexadecimal digits")
        for key, _ in _ROLES.values():
            if key in spec:
                stem = _fields(spec[key], ("path",), ("slot", "semantics_ref"), f"{slug}.{key}")
                _drop_unknown_fields(stem, ("slot", "semantics_ref"))
                for field, value in stem.items():
                    _text(value, f"{slug}.{key}.{field}")
                if mvsep and "slot" in stem and stem["slot"] != key:
                    raise ValueError(f"{slug}.{key}.slot: expected {key}")
    references = _fields(job.get("prueba_a", {}), (),
                         (r for names in _BASELINES.values() for r in names), "prueba_a")
    for route, path in references.items():
        _text(path, f"prueba_a.{route}")
    return job


def _provenance(spec, stem):
    details = {field: spec.get(field) for field in _PROVENANCE_FIELDS}
    details.update(slot=stem.get("slot"), semantics_ref=stem.get("semantics_ref"))
    if all(details[field] is not None for field in _IDENTITY_FIELDS):
        status = "IDENTIFIED"
    elif any(value is not None for value in details.values()):
        status = "PARTIAL"
    else:
        status = "UNKNOWN"
    return {"status": status, **details}


def _reject_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def _load_abstaining_report(report_path):
    with report_path.open(encoding="utf-8") as stream:
        report = json.load(stream, object_pairs_hook=_unique, parse_constant=_reject_constant)
    if (type(report) is not dict or report.get("schema") != _REPORT_SCHEMA
            or report.get("status") != "REVIEW_REQUIRED"
            or report.get("audio_written") is not False):
        raise ValueError("expected an existing Prueba B report with no audio output")
    _text(report.get("song_id"), "report song_id")
    for key in ("samplewise_compatibility", "acoustic_alignment", "phase_fidelity"):
        if report.get(key) != "NOT_VERIFIED":
            raise ValueError(f"unexpected report state: {key}")
    for key in ("polarity", "scale"):  # Older v1 reports omit these fields.
        if key in report and report[key] != "NOT_VERIFIED":
            raise ValueError(f"unexpected report state: {key}")
    sources = report.get("sources")
    if type(sources) is not dict:
        raise ValueError("report sources must be an object")
    names = tuple(engine.value for engine in _ROLES)
    branches = _fields(report.get("branches"), names, (), "report branches")
    for name, branch in branches.items():
        if type(branch) is not dict or branch.get("decision") != "ABSTAIN":
            raise ValueError(f"{name}: expected an abstaining branch")
        _fields(branch.get("candidates"), _FAMILIES, (), f"{name} candidates")
    return report


def _check_json_paths(output, *inputs):
    if any(path.suffix.lower() != ".json" for path in (*inputs, output)):
        raise ValueError("inputs and output must be JSON paths")
    if any(output.resolve() == path.resolve() for path in inputs):
        raise ValueError("output must differ from the inputs")


def _write_json(output, data):
    payload = (json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    with output.open("xb") as stream:
        stream.write(payload)


def enrich(report_path: Path, job_path: Path, output: Path) -> None:
    """Rebind declared provenance in a report using JSON only."""
    _check_json_paths(output, report_path, job_path)
    job = _load(job_path)
    report = _load_abstaining_report(report_path)
    if report["song_id"] != job["song_id"]:
        raise ValueError("Prueba B report is not for the job's song")
    sources = report["sources"]
    for source_id, source in sources.items():
        if type(source) is not dict:
            raise ValueError(f"{source_id}: invalid report source")
        _text(source.get("path"), f"{source_id}.path")
        _text(source.get("status"), f"{source_id}.status")

    def match_path(source_id, declared_path):
        # Compare stored paths as strings; never resolve or stat a media path.
        if (source_id not in sources or os.path.abspath(job_path.parent / declared_path)
                != os.path.abspath(sources[source_id]["path"])):
            raise ValueError(f"{source_id}: job path does not match the report")

    match_path("mix", job["mix"])
    for route, path in job.get("prueba_a", {}).items():
        match_path(f"prueba-a:{route}", path)
    for engine, (stem_key, role) in _ROLES.items():
        candidates = report["branches"][engine.value]["candidates"]
        for slug, family in _FAMILIES.items():
            candidate = candidates[slug]
            if (type(candidate) is not dict or candidate.get("family") != family.value
                    or candidate.get("required_role") != role.value or candidate.get("recipe_id") != "direct"):
                raise ValueError(f"{engine.value}:{slug}: invalid candidate identity")
            _text(candidate.get("status"), f"{engine.value}:{slug}.status")
            spec = job["families"].get(slug, {})
            stem = spec.get(stem_key)
            if stem is None:
                if "source" in candidate or candidate["status"] != "MISSING_INPUT":
                    raise ValueError(f"{slug}:{stem_key}: job lacks the report's stem")
            else:
                source_id = f"{slug}:{stem_key}"
                if candidate.get("source") != source_id or candidate["status"] == "MISSING_INPUT":
                    raise ValueError(f"{source_id}: candidate source does not match the job")
                match_path(source_id, stem["path"])
            candidate["provenance"] = _provenance(spec, stem or {})
    _write_json(output, report)


def _level_evidence(sources, source_id, stage):
    """Extract individual level descriptors from a saved analysis."""
    source = sources.get(source_id)
    if type(source) is not dict or source.get("stage") != stage or source.get("status") != "OK":
        raise ValueError(f"{source_id}: saved MATA analysis is missing or not OK")
    read = source.get("m1")
    info = read.get("info") if type(read) is dict else None
    if type(info) is not dict or read.get("status") != Status.COMPLETE.value:
        raise ValueError(f"{source_id}: saved M1 read is not complete")
    path, digest, frames = source.get("path"), read.get("sha256"), info.get("frames")
    if (type(frames) is not int or frames <= 0 or info.get("sample_rate") != 44100
            or info.get("channels") != 2 or read.get("sample_rate") != 44100
            or any(type(read.get(key)) is not int or read[key] != frames
                   for key in ("expected_frames", "completed_frames"))):
        raise ValueError(f"{source_id}: invalid geometry or incomplete frame coverage")
    if not _nonempty(path) or type(digest) is not str or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"{source_id}: missing saved path or SHA-256")
    observations = source.get("observations")
    if type(observations) is not list or any(type(obs) is not dict for obs in observations):
        raise ValueError(f"{source_id}: saved observations are missing or malformed")
    levels = {"L": {}, "R": {}}
    for obs in observations:
        method, channel, region = obs.get("method"), obs.get("channel"), obs.get("region")
        if (method not in ("rms", "sample_peak") or channel not in ("L", "R")
                or type(region) is not dict or region.get("name") != "song"):
            continue
        value = obs.get("value")
        if (method in levels[channel] or obs.get("version") != "1" or obs.get("state") != "OK"
                or obs.get("unit") != "amplitude" or obs.get("source") != path or obs.get("sha256") != digest
                or type(region.get("start")) is not int or region["start"] != 0
                or type(region.get("end")) is not int or region["end"] != frames
                or type(obs.get("measured_frames")) is not int or obs["measured_frames"] != frames
                or type(value) not in (int, float) or not 0 <= value <= sys.float_info.max):
            raise ValueError(f"{source_id}: invalid or duplicate saved {method}/{channel} observation")
        levels[channel][method] = value
    if any(values.keys() != {"rms", "sample_peak"} for values in levels.values()):
        raise ValueError(f"{source_id}: full-song RMS and sample peak required for L and R")
    return {"source": source_id, "sha256": digest, "frames": frames, "sample_rate": 44100,
            "unit": "amplitude", "mata_observer_version": "1", "levels": levels}


def _nonempty(value):
    return type(value) is str and bool(value.strip())


def _reviewable_identity(provenance, slot):
    return (type(provenance) is dict and provenance.get("status") in ("PARTIAL", "IDENTIFIED")
            and all(_nonempty(provenance.get(field)) for field in ("provider", "model", "model_id"))
            and provenance.get("slot") == slot
            and (provenance["provider"] != "MVSEP"
                 or re.fullmatch(r"mt_[0-9]+", provenance["model_id"]) is not None))


def evaluate(report_path: Path, output: Path) -> None:
    """Create technical review data from saved MATA observations; no audio access."""
    _check_json_paths(output, report_path)
    report = _load_abstaining_report(report_path)
    result = {
        "schema": "alice-prueba-b-technical-review-v1", "song_id": report["song_id"],
        "input_report": str(report_path.resolve()), "mix": None, "branches": {},
        "generation_authorized": False, "audio_written": False,
        **{key: report[key] for key in ("samplewise_compatibility", "acoustic_alignment",
                                      "phase_fidelity", "polarity", "scale") if key in report},
    }
    try:
        result["mix"] = _level_evidence(report["sources"], "mix", "PRE")
    except ValueError as exc:
        result["mix_issue"] = str(exc)
    for engine, (slot, role) in _ROLES.items():
        original = report["branches"][engine.value]
        candidates = {}
        result["branches"][engine.value] = {"decision": original["decision"], "candidates": candidates}
        for slug, family in _FAMILIES.items():
            candidate = original["candidates"][slug]
            source_id = f"{slug}:{slot}"
            if (type(candidate) is not dict or candidate.get("family") != family.value
                    or candidate.get("required_role") != role.value or candidate.get("recipe_id") != "direct"):
                raise ValueError(f"{engine.value}:{slug}: invalid candidate identity")
            provenance = candidate.get("provenance")
            row = candidates[slug] = {"source": candidate.get("source"),
                                      "candidate_status": candidate.get("status"),
                                      "provenance": provenance, "eligibility": "BLOCKED"}
            if not _reviewable_identity(provenance, slot):
                row["issue"] = "Declared provider, model, model ID and matching stem role are required."
            elif candidate.get("source") != source_id or candidate.get("status") not in (
                    "MISSING_PROVENANCE", "UNACCREDITED"):
                row["issue"] = "Historical candidate status or source does not allow review."
            elif result["mix"] is None:
                row["issue"] = "Valid saved Mix observations are required."
            else:
                try:
                    evidence = _level_evidence(report["sources"], source_id, "POST_COMPLEMENT")
                    if evidence["frames"] != result["mix"]["frames"]:
                        raise ValueError(f"{source_id}: saved frame count differs from the Mix")
                except ValueError as exc:
                    row["issue"] = str(exc)
                else:
                    row.update(eligibility="ELIGIBLE_FOR_REVIEW", evidence=evidence)
    _write_json(output, result)


def prepare(path, config):
    from mata.observers import State, analyze

    job = _load(path)
    sources, identities = {}, {}

    def observe(source_id, path_text, *, stage, baseline=False):
        entry = sources[source_id] = {"path": path_text, "stage": stage}
        try:
            source_path = (path.parent / path_text).resolve(strict=True)
            st = source_path.stat()
            identity = (st.st_dev, st.st_ino)
            entry["path"] = str(source_path)
            if not stat.S_ISREG(st.st_mode) or not st.st_size:
                raise ValueError("expected a nonempty regular file")
            if not baseline and st.st_size > MAX_INPUT_BYTES:
                raise ValueError(f"input exceeds {MAX_INPUT_BYTES} bytes")
            if identity in identities:
                raise ValueError(f"file is already assigned to {identities[identity]}")
            identities[identity] = source_id
            analysis = analyze(source_path, config)
        except (OSError, ValueError) as exc:
            entry.update(status="ERROR", reason=str(exc))
            return None
        read = analysis.read
        entry.update(status=analysis.state.value, reason=analysis.reason,
                     affected_interval=analysis.affected_interval,
                     m1=asdict(read) if read else None,
                     progress=[asdict(progress) for progress in analysis.progress])
        if read is not None and read.status is Status.INTERRUPTED:
            raise KeyboardInterrupt
        if analysis.state is not State.OK or read is None or read.info is None:
            return None
        info = read.info
        if info.subtype not in _AUDIO_SUBTYPES or (info.sample_rate, info.channels) != (44_100, 2):
            entry.update(status="ERROR", reason="unsupported subtype or geometry; expected 44.1 kHz stereo")
            return None
        if mix is not None and info.frames != mix.read.info.frames:
            entry.update(status="ERROR", reason="frame count differs from Mix")
            return None
        if baseline and (info.container, info.subtype, info.bits) != ("WAV", "FLOAT", 32):
            entry.update(status="ERROR", reason="Prueba A reference must be WAV IEEE Float32")
            return None
        entry["observations"] = [asdict(o) for o in analysis.observations]
        return motor.Artifact(source_id, read)

    mix = None
    mix = observe("mix", job["mix"], stage="PRE")
    run = motor.Run("prueba-b-preflight", job["song_id"], mix) if mix else None
    report = {
        "schema": _REPORT_SCHEMA,
        "song_id": job["song_id"], "status": "REVIEW_REQUIRED", "sources": sources, "branches": {},
        "provenance": "USER_DECLARED", "samplewise_compatibility": "NOT_VERIFIED",
        "acoustic_alignment": "NOT_VERIFIED", "phase_fidelity": "NOT_VERIFIED",
        "polarity": "NOT_VERIFIED", "scale": "NOT_VERIFIED",
        "spectrum_config": asdict(config),
        "audio_written": False,
    }
    if mix is None:
        report["status"] = "MIX_INVALID"
        return report
    for engine, (stem_key, role) in _ROLES.items():
        names = _BASELINES[engine]
        branch = report["branches"][engine.value] = {
            "decision": "ABSTAIN",
            "reason": "No validated per-branch S02 rule or sample-wise accreditation.",
            "s01_reference": names[0], "prueba_a": {}, "candidates": {},
        }
        for name in names:
            ref = job.get("prueba_a", {}).get(name)
            if ref is not None:
                source_id = f"prueba-a:{name}"
                observe(source_id, ref, stage="POST_A", baseline=True)
                branch["prueba_a"][name] = source_id
        for slug, family in _FAMILIES.items():
            spec = job["families"].get(slug, {})
            stem = spec.get(stem_key)
            provenance = _provenance(spec, stem or {})
            result = branch["candidates"][slug] = {
                "family": family.value, "required_role": role.value, "recipe_id": "direct",
                "pass": {field: spec[field] for field in _PASS_FIELDS if field in spec},
                "provenance": provenance,
            }
            if stem is None:
                result.update(status="MISSING_INPUT", reason=f"Missing {stem_key} stem.")
                continue
            source_id = f"{slug}:{stem_key}"
            result.update(source=source_id, native_stem=stem.get("slot"),
                          semantics_ref=stem.get("semantics_ref"))
            audio = observe(source_id, stem["path"], stage="POST_COMPLEMENT")
            if audio is None:
                result.update(status="BLOCKED_MATA", reason=sources[source_id]["reason"])
                continue
            missing = [field for field in _PASS_FIELDS if field not in spec]
            missing.extend(f"{stem_key}.{field}" for field in ("slot", "semantics_ref") if field not in stem)
            if missing:
                if provenance["status"] == "IDENTIFIED":
                    result.update(status="UNACCREDITED", missing_fields=missing,
                                  reason="Model and role identified; execution provenance incomplete.")
                else:
                    result.update(status="MISSING_PROVENANCE", missing_fields=missing)
                continue
            origin = motor.ModelRun(run=run, family=family, **{field: spec[field] for field in _PASS_FIELDS})
            candidate = motor.Candidate(
                f"{engine.value}:{slug}", "direct", origin,
                (motor.Stem(stem["slot"], role, audio, origin, stem["semantics_ref"]),),
            )
            plan = motor.operations_for(engine, run, candidate)
            result.update(status=plan.state, reason=plan.reason, operations=[
                {"step": op.step, "frames": [op.start, op.end], "rate": op.sample_rate,
                 "channels": op.channels, "terms": [
                     {"source": term.operand.source_id, "sign": term.sign} for term in op.terms
                 ]} for op in plan.operations
            ])
    return report


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "adjudicate":
        parser = argparse.ArgumentParser(description="Apply a reviewed ordering to saved Prueba B evidence.")
        parser.add_argument("--dossier", required=True, type=Path)
        parser.add_argument("--review", required=True, type=Path)
        parser.add_argument("--compatibility", type=Path)
        parser.add_argument("--policy", type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args(argv[1:])
        try:
            from .prueba_b_adjudication import adjudicate
            adjudicate(args.dossier, args.review, args.output,
                       compatibility_path=args.compatibility, policy_path=args.policy)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0
    if argv and argv[0] == "base-mata":
        parser = argparse.ArgumentParser(description="Measure the six Prueba A stem WAVs; write JSON only.")
        parser.add_argument("--job", required=True, type=Path)
        parser.add_argument("--report", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args(argv[1:])
        try:
            from .prueba_b_dossier import analyze_base
            analyze_base(args.job, args.report, args.output)
        except (OSError, ValueError, RecursionError, ImportError) as exc:
            print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0
    if argv and argv[0] == "dossier":
        parser = argparse.ArgumentParser(description="Build a base + support dossier from saved JSON.")
        parser.add_argument("--report", required=True, type=Path)
        parser.add_argument("--base-check", type=Path)
        parser.add_argument("--base-job", type=Path)
        parser.add_argument("--base-mata", type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args(argv[1:])
        try:
            from .prueba_b_dossier import dossier
            dossier(args.report, args.output, base_check=args.base_check, base_job=args.base_job,
                    base_mata=args.base_mata)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0
    if argv and argv[0] == "compatibility":
        parser = argparse.ArgumentParser(description="Measure Mix/stem pairs read-only; write JSON only.")
        parser.add_argument("--report", required=True, type=Path)
        parser.add_argument("--review", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        parser.add_argument("--max-lag-frames", required=True, type=int)
        args = parser.parse_args(argv[1:])
        try:
            from .prueba_b_compatibility import compatibility
            compatibility(args.report, args.review, args.output, args.max_lag_frames)
        except (OSError, ValueError, RecursionError, ImportError) as exc:
            print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0
    if argv and argv[0] in ("enrich", "evaluate"):
        enriching = argv[0] == "enrich"
        parser = argparse.ArgumentParser(description="Use a saved Prueba B report without opening audio.")
        parser.add_argument("--report", required=True, type=Path)
        if enriching:
            parser.add_argument("--job", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args(argv[1:])
        try:
            if enriching:
                enrich(args.report, args.job, args.output)
            else:
                evaluate(args.report, args.output)
        except (OSError, ValueError, RecursionError) as exc:
            print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.epilog = "Use 'enrich' or 'evaluate' on a saved report without reading audio."
    parser.add_argument("--job", required=True, type=Path)
    parser.add_argument("--window-frames", type=int, default=2048)
    parser.add_argument("--hop-frames", type=int, default=1024)
    args = parser.parse_args(argv)
    try:
        from mata.observers import SpectrumConfig
        if not 1 <= args.hop_frames <= args.window_frames <= 16384:
            raise ValueError("require 1 <= hop <= window <= 16384 frames")
        report = prepare(args.job, SpectrumConfig(args.window_frames, args.hop_frames,
                                                  args.window_frames, "sine"))
        print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, RecursionError, ImportError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 1 if report["status"] == "MIX_INVALID" else 0


if __name__ == "__main__":
    sys.exit(main())
