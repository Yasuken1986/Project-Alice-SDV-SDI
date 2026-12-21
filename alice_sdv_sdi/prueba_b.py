"""Prepare Prueba B evidence from existing local stems; never render or select a WAV."""
import argparse
from dataclasses import asdict
import json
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


def _fields(value, required, optional, label):
    if (type(value) is not dict or not set(required) <= value.keys()
            or value.keys() - set(required) - set(optional)):
        raise ValueError(f"{label}: required keys {sorted(required)}; optional keys {sorted(optional)}")
    return value


def _text(value, label):
    if type(value) is not str or not value.strip():
        raise ValueError(f"{label}: expected a nonempty string")
    return value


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
        for field in _PROVENANCE_FIELDS:
            if field in spec:
                _text(spec[field], f"{slug}.{field}")
        mvsep = spec.get("provider") == "MVSEP" and "model_id" in spec
        if mvsep and not re.fullmatch(r"mt_[0-9]+", spec["model_id"]):
            raise ValueError(f"{slug}.model_id: expected MVSEP mt_<digits>")
        if "model_id" in spec and spec.get("pass_id") == spec["model_id"]:
            raise ValueError(f"{slug}.pass_id: model_id is not a pass identifier")
        for key, _ in _ROLES.values():
            if key in spec:
                stem = _fields(spec[key], ("path",), ("slot", "semantics_ref"), f"{slug}.{key}")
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
        "schema": "alice-prueba-b-preflight-v1",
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
    parser = argparse.ArgumentParser(description=__doc__)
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
