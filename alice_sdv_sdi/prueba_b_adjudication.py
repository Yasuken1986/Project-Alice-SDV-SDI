"""Reconcile saved evidence and apply a reviewed ordering, without authorizing audio."""
import hashlib
import json
import math
from pathlib import Path

from . import compatibility_gate as gate
from . import prueba_b as b
from .prueba_b_dossier import BASE, _base_levels

_FLAGS = dict.fromkeys(("samplewise_compatibility", "acoustic_alignment",
                        "phase_fidelity", "polarity", "scale"), "NOT_VERIFIED")
_BRANCHES = tuple(engine.value for engine in b._ROLES)


def _input(path):
    raw = path.read_bytes()
    value = json.loads(raw, object_pairs_hook=b._unique, parse_constant=b._reject_constant)
    if type(value) is not dict:
        raise ValueError(f"{path}: expected a JSON object")
    return value, {"path": str(path.resolve()), "sha256": hashlib.sha256(raw).hexdigest()}


def _envelope(report, schema, song, label):
    if (report.get("schema") != schema or report.get("song_id") != song
            or report.get("generation_authorized") is not False
            or report.get("audio_written") is not False):
        raise ValueError(f"{label}: unexpected schema, song or authorization state")


def _branch(report, engine, label):
    branches = b._fields(report.get("branches"), _BRANCHES, (), f"{label} branches")
    branch = branches[engine]
    if type(branch) is not dict or branch.get("decision") != "ABSTAIN":
        raise ValueError(f"{label}:{engine}: expected an abstaining branch")
    return b._fields(branch.get("candidates"), b._FAMILIES, (), f"{label}:{engine} candidates")


def _reference(dossier, engine, letter, mix):
    family, stems, _ = BASE[engine]
    sid, slot, role = stems[letter]
    row = dossier["base"][engine]["stems"][letter]
    if (row.get("source_id"), row.get("family"), row.get("slot"), row.get("role"),
            row.get("destination"), row.get("group")) != (sid, family, slot, role, engine, "BASE"):
        raise ValueError(f"{sid}: base identity mismatch")
    saved, analysis = row.get("input"), row.get("saved_mata")
    if dossier.get("base_mix_binding") != "SAVED_MIX_HASH_MATCH" or saved is None or analysis is None:
        return {"source": sid, "slot": slot, "levels": None,
                "reason": "missing base analysis bound to the saved Mix"}
    levels = _base_levels(sid, analysis)
    if (analysis["source"] != saved.get("path") or levels["sha256"] != saved.get("sha256")
            or levels["frames"] != saved.get("frames") or levels["frames"] != mix["frames"]
            or saved.get("sample_rate") != mix["sample_rate"] or saved.get("channels") != 2
            or row["evaluation"]["mata_levels"] != levels):
        raise ValueError(f"{sid}: saved base evidence mismatch")
    return {"source": sid, "slot": slot, "path": analysis["source"], "evidence": levels,
            "levels": levels["levels"]}


def _diagnostic(row, sid, family, slot, provenance, levels, source):
    if row is None:
        return "missing compatibility diagnostic"
    if (row.get("source") != sid or row.get("role") != slot or row.get("family") != family
            or row.get("provenance") != provenance
            or row.get("eligibility") != "ELIGIBLE_FOR_REVIEW"
            or row.get("evidence") != levels or row.get("format") != source["m1"]["info"]
            or any(row.get(k) != v for k, v in _FLAGS.items())):
        return "compatibility diagnostic does not match this candidate and evidence"
    if row.get("status") != "COMPATIBILITY_PARTIAL":
        return f"diagnostic status: {row.get('status')}"
    channels = row.get("channels")
    if type(channels) is not dict or channels.keys() != {"L", "R"}:
        return "diagnostic lacks L/R coverage"
    for name, channel in channels.items():
        if (type(channel) is not dict or channel.get("status") != "COMPATIBILITY_PARTIAL"
                or type(channel.get("frames")) is not int or channel["frames"] != levels["frames"]
                or type(channel.get("peak_lag_frames")) is not int or channel.get("peak_at_limit") is not False
                or any(channel.get(k) != v for k, v in _FLAGS.items())
                or any(type(channel.get(k)) not in (int, float) or not math.isfinite(channel[k])
                       for k in ("zero_lag_correlation", "peak_correlation", "stem_to_mix_rms"))):
            return f"diagnostic lacks consistent full-song evidence for {name}"
    return None


def _candidate(dossier, engine, slot, slug, family, reviewed, diagnostic, reference, mix, *,
               require_base_levels=True):
    row = dossier["support"][slug][slot]
    sid = f"{slug}:{slot}"
    if (row.get("source_id"), row.get("family"), row.get("role"), row.get("destination"),
            row.get("group"), row.get("mix_ref")) != (sid, family, slot, engine, "SUPPORT", "mix"):
        raise ValueError(f"{sid}: dossier candidate identity mismatch")
    source, provenance = row.get("evidence"), row.get("provenance")
    result = {"source": sid, "family": family, "role": slot, "provenance": provenance,
              "eligibility": reviewed.get("eligibility"), "diagnostic": diagnostic,
              "state": "BLOCKED", "comparison": None}
    try:
        levels = b._level_evidence({sid: source}, sid, "POST_COMPLEMENT")
        result.update(path=source["path"], evidence=levels)
        base_levels = reference.get("levels")
        if base_levels:
            result["comparison"] = {
                "status": "DESCRIPTIVE_ONLY", "base": reference["source"], "unit": "amplitude",
                "support_minus_base": {
                    ch: {metric: value - base_levels[ch][metric]
                         for metric, value in levels["levels"][ch].items()}
                    for ch in ("L", "R")
                },
            }
        if (not b._reviewable_identity(provenance, slot)
                or reviewed.get("eligibility") != "ELIGIBLE_FOR_REVIEW"
                or reviewed.get("source") != sid or reviewed.get("provenance") != provenance
                or reviewed.get("candidate_status") != row.get("historical_status")
                or row.get("historical_status") not in ("MISSING_PROVENANCE", "UNACCREDITED")
                or row.get("levels") != levels or reviewed.get("evidence") != levels
                or levels["frames"] != mix["frames"]):
            raise ValueError("eligibility, provenance or saved MATA evidence do not agree")
        issue = _diagnostic(diagnostic, sid, family, slot, provenance, levels, source)
        if issue:
            raise ValueError(issue)
        if require_base_levels and not base_levels:
            raise ValueError(reference["reason"])
    except ValueError as exc:
        return dict(result, reason=str(exc))
    return dict(result, state="REVIEWABLE", reason="linked descriptive evidence; operation not accredited")


def _policy(path, song, sources):
    if path is None:
        return {}, None
    policy, ref = _input(path)
    b._fields(policy, ("schema", "song_id", "inputs", "branches"), (), "policy")
    if (policy["schema"] != "alice-prueba-b-review-policy-v1" or policy["song_id"] != song
            or policy["inputs"] != {key: value["sha256"] for key, value in sources.items()}):
        raise ValueError("policy does not bind to this song and the exact evidence JSON files")
    return b._fields(policy["branches"], (), _BRANCHES, "policy branches"), ref


def _decision(entry, candidates, role):
    decision = {"decision": "ABSTAIN", "selected": None, "rule": "S01_REFERENCE_ONLY"}
    if entry is None:
        return dict(decision, reason="no reviewed policy supplied for this branch")
    b._fields(entry, ("revision", "review_ref", "reason", "scope", "tiers"), (), "branch policy")
    for field in ("revision", "review_ref", "reason"):
        b._text(entry[field], f"policy.{field}")
    if entry["scope"] != role:
        raise ValueError("policy scope does not match the required stem scope")
    tiers = entry["tiers"]
    if (type(tiers) is not list or not tiers or any(type(tier) is not list or not tier for tier in tiers)):
        raise ValueError("policy tiers must be a nonempty array of nonempty arrays")
    seen = set()
    for tier in tiers:
        for sid in tier:
            if type(sid) is not str or sid not in candidates or sid in seen:
                raise ValueError("policy contains a duplicate or a candidate outside the branch")
            seen.add(sid)
    decision.update(policy=entry, rule="S02_REVIEWED_ORDER")
    for index, tier in enumerate(tiers, 1):
        available = [sid for sid in tier if candidates[sid]["state"] == "REVIEWABLE"]
        if len(available) > 1:
            return dict(decision, reason="multiple reviewable candidates in the same policy tier",
                        tied=sorted(available), tier=index)
        if available:
            return dict(decision, decision="SELECTED_FOR_REVIEW", selected=available[0],
                        reason=entry["reason"], tier=index)
    return dict(decision, reason="no reviewable candidate in the policy")


def load_selection_inputs(dossier_path: Path, review_path: Path, compatibility_path: Path | None):
    """Load and reconcile the saved JSON inputs shared by the review selectors."""
    dossier, dossier_ref = _input(dossier_path)
    review, review_ref = _input(review_path)
    sources = {"dossier": dossier_ref, "review": review_ref}
    diagnostic = None
    song = b._text(dossier.get("song_id"), "dossier.song_id")
    _envelope(dossier, "alice-prueba-b-dossier-v1", song, "dossier")
    _envelope(review, "alice-prueba-b-technical-review-v1", song, "review")
    mix = b._level_evidence({"mix": dossier.get("mix")}, "mix", "PRE")
    if (dossier.get("decisions") != dict.fromkeys(_BRANCHES, "ABSTAIN") or review.get("mix") != mix
            or any(review.get(k, v) != v for k, v in _FLAGS.items())):
        raise ValueError("review and dossier do not describe the same abstaining Mix")
    if compatibility_path is not None:
        diagnostic, sources["compatibility"] = _input(compatibility_path)
        _envelope(diagnostic, "alice-prueba-b-compatibility-v1", song, "compatibility")
        if (diagnostic.get("input_review") != review_ref["path"] or diagnostic.get("mix") != mix
                or diagnostic.get("mix_format") != dossier["mix"]["m1"]["info"]
                or any(diagnostic.get(k) != v for k, v in _FLAGS.items())):
            raise ValueError("compatibility does not refer to this review and Mix")
    return dossier, review, diagnostic, sources, song, mix


def adjudicate(dossier_path: Path, review_path: Path, output: Path, *,
               compatibility_path: Path | None = None, policy_path: Path | None = None) -> None:
    b._check_json_paths(output, *(p for p in (dossier_path, review_path, compatibility_path, policy_path)
                                  if p is not None))
    dossier, review, diagnostic, sources, song, mix = load_selection_inputs(
        dossier_path, review_path, compatibility_path)
    policies, policy_ref = _policy(policy_path, song, sources)
    branches = {}
    for engine, (slot, role) in b._ROLES.items():
        branch = engine.value
        letter = "B" if slot == "instrumental" else "E"
        reference = _reference(dossier, branch, letter, mix)
        reviewed = _branch(review, branch, "review")
        checked = _branch(diagnostic, branch, "compatibility") if diagnostic is not None else {}
        candidates = {}
        for slug, family in b._FAMILIES.items():
            sid = f"{slug}:{slot}"
            candidates[sid] = _candidate(dossier, branch, slot, slug, family.value,
                                         reviewed[slug], checked.get(slug), reference, mix)
        try:
            decision = _decision(policies.get(branch), candidates, role.value)
        except ValueError as exc:
            decision = {"decision": "ABSTAIN", "selected": None, "rule": "S01_REFERENCE_ONLY",
                        "reason": f"invalid branch policy: {exc}"}
        branches[branch] = dict(decision, s01={"route": b._BASELINES[engine][0], **reference},
                                s06="NOT_ACCREDITED",
                                operational_status=gate.Status.ABSTENTION.value,
                                candidates=candidates)
    b._write_json(output, {"schema": "alice-prueba-b-adjudication-v1", "song_id": song, "mix": mix,
                           "inputs": sources, "policy_input": policy_ref, "branches": branches,
                           "generation_authorized": False, "audio_written": False, **_FLAGS})


def diagnose_synthetic(trials):
    """Stage 1: candidate diagnostics only. No policy input, selection or execution."""
    from dataclasses import asdict
    from mata.streaming import ReadFailure
    from .mata_evidence import assess

    branches = {name: {"decision": "ABSTAIN", "selected": None, "candidates": {}}
                for name in _BRANCHES}
    run = None
    for trial in trials:
        op = trial.operation
        identity = (op.song_id, op.run_id, op.mix)
        if run is None:
            run = identity
        if identity != run or op.engine not in branches:
            raise ValueError("mixed song, run, Mix or unknown branch")
        candidates = branches[op.engine]["candidates"]
        if op.candidate_id in candidates:
            raise ValueError("duplicate branch candidate")
        row = candidates[op.candidate_id] = {"decision": "ABSTAIN", "operation": asdict(op)}
        try:
            report, scope, records = assess(trial)
        except (ValueError, ReadFailure, ArithmeticError, OSError) as exc:
            row.update(reason=str(exc), evidence=[], s06=asdict(gate.evaluate(op)))
            continue
        reason = ("component differs from synthetic reference" if any(
            not c["exact_samples"] for c in scope["channels"].values())
            else "no operational accreditation")
        # The gate must inspect and exclude these records by domain. Never
        # expose verifier choice or accept precomputed records from the caller.
        fixture_criteria = gate._criteria(op, records)
        row["synthetic_s06"] = {
            "status": gate._classify(fixture_criteria),
            "criteria": [asdict(item) for item in fixture_criteria],
            "scope": "known synthetic component only; never operational",
        }
        decision = gate._evaluate_with_verifier(op, verifier=lambda request, evidence=records: evidence)
        row.update(reason=reason, mata=report, verification=scope, s06=asdict(decision),
                   evidence=[asdict(r) for r in records],
                   trace={r.property.value: r.id for r in records})
    if run is None:
        raise ValueError("empty run")
    return {"schema": "prueba-b-synthetic-mata-v1", "song_id": run[0], "run_id": run[1],
            "branches": branches, "generation_authorized": False, "audio_written": False}
