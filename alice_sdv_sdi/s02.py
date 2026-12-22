"""S02 Level 1: JSON-only candidate review, never execution."""
import argparse
from pathlib import Path

from . import compatibility_gate as gate
from . import prueba_b as b
from . import prueba_b_adjudication as saved

REVISION = "S02-level1-v1"
REPORT_SCHEMA = "S02-level1-report-v2"
# Alice §4; R4/R7 are recorded, but their regional actions are disabled in Level 1.
RULES = {
    "R1": ("high_vocal_reverb", "contrast vocal tail preservation", "low-priority reverb review"),
    "R2": ("residual_backing_vocals", "check preservation of deliberate backing vocals",
           "review selective reduction of vocal contamination"),
    "R3": ("extensive_disagreement", "listen before preferring any vocal candidate",
           "listen before preferring any instrumental candidate"),
    "R4": ("localized_disagreement", "regional action deferred", "regional action deferred"),
    "R5": ("base_transient_degradation", None, "contrast attacks with temporal observer"),
    "R6": ("structured_tonal_residual", "investigate lost vocal content",
           "investigate remaining vocal content"),
    "R7": ("major_density_changes", "whole-song only; regional routing deferred",
           "whole-song only; regional routing deferred"),
}
PRIORITIES = {
    "SDV": ("naturalness", "timbre", "breaths", "articulation", "expression",
            "original_reverb", "tails", "spatiality"),
    "SDI": ("vocal_contamination", "instrumental_body", "attacks", "transients", "tails", "stereo"),
}
INDICATORS = {
    "instrumental_density": (), "spectral_distribution": ("mean_periodogram", "band_power"),
    "vocal_complexity": (), "reverb_and_tails": (), "backing_and_double_voices": (),
    "mid_side": ("side_fraction", "balance"), "dynamics_and_arrangement": (),
    "spectral_confusers": (), "inter_model_disagreement": (), "regional_stability": (),
    "percussive_activity": (),
}


def _descriptors(mix, identity):
    """Point to M3 records; a descriptor does not imply a qualitative finding."""
    result = {}
    for label, methods in INDICATORS.items():
        indices = [i for i, row in enumerate(mix.get("observations", ()))
                   if row.get("method") in methods and row.get("state") == "OK"
                   and row.get("version") == "1" and row.get("value") is not None
                   and row.get("source") == mix["path"] and row.get("sha256") == identity["sha256"]
                   and row.get("region", {}).get("start") == 0
                   and row.get("region", {}).get("end") == identity["frames"]
                   and row.get("measured_frames") == identity["frames"]]
        result[label] = {"state": "DESCRIPTIVE" if indices else "MISSING",
                         "refs": [f"/mix/observations/{i}" for i in indices]}
    return result


def _review(item, allowed):
    b._fields(item, ("state", "refs"), (), "review finding")
    if (item["state"] not in allowed or type(item["refs"]) is not list or not item["refs"]
            or any(type(ref) is not str or not ref.strip() for ref in item["refs"])):
        raise ValueError("review finding needs a supported state and evidence references")
    return item


def _select(branch, candidates, review, mode):
    index = 1 if branch == "SDV" else 2
    if review is not None:
        b._fields(review, ("profile", "facts", "contrasts"), (), "branch review")
        _review(review["profile"], ("IN_SCOPE", "OUT_OF_SCOPE", "AMBIGUOUS"))
        b._fields(review["facts"], (), tuple(r[0] for r in RULES.values()), "reviewed facts")
        for fact in review["facts"].values():
            _review(fact, ("PRESENT", "ABSENT", "AMBIGUOUS"))
        b._fields(review["contrasts"], (), tuple(RULES), "reviewed contrasts")
    facts = review["facts"] if review else {}
    traces, preferred, rejected, issues = {}, set(), set(), []
    if review is not None and review["profile"]["state"] != "IN_SCOPE":
        issues.append("reviewed profile is ambiguous or out of scope")
    exclusions = {}
    for sid, row in sorted(candidates.items()):
        s06 = row.get("s06_summary", row.get("s06", {}))
        if s06.get("status") == gate.Status.INCOMPATIBLE:
            exclusions[sid] = "S06 found the operation incompatible"
        elif s06.get("state") == "B":
            exclusions[sid] = "S06 requires an intermediate transformation and recheck"
        elif not row["reviewable"]:
            exclusions[sid] = row.get("reason") or "candidate evidence is not reviewable"
    available = set(candidates) - exclusions.keys()
    if len(available) < 2:
        issues.append("fewer than two semantically valid reviewable candidates")
    rule_preferences = []
    outside = set()
    for rid, rule in RULES.items():
        fact = facts.get(rule[0], {"state": "MISSING", "refs": []})
        action = rule[index]
        trace = traces[rid] = {"indicator": rule[0], "finding": fact, "action": action,
                               "status": "NOT_APPLICABLE" if action is None else fact["state"]}
        contrast = review["contrasts"].get(rid) if review else None
        if contrast is not None:
            if action is None or rid in ("R4", "R7") or fact["state"] != "PRESENT":
                raise ValueError(f"{rid}: contrast requires an active whole-song rule")
            b._fields(contrast, (), tuple(candidates), f"{rid} candidates")
            favored = set()
            for sid, result in contrast.items():
                b._fields(result, ("state", "refs", "priority"), (), "review contrast")
                _review({k: result[k] for k in ("state", "refs")}, ("PREFERRED", "REJECTED", "UNCERTAIN", "OUT_OF_SCOPE"))
                if result["priority"] not in PRIORITIES[branch]:
                    raise ValueError("contrast priority does not belong to this branch")
                if sid not in available:
                    continue
                if result["state"] == "PREFERRED":
                    preferred.add(sid)
                    favored.add(sid)
                elif result["state"] == "REJECTED":
                    rejected.add(sid)
                elif result["state"] == "OUT_OF_SCOPE":
                    outside.add(sid)
                else:
                    issues.append(f"{rid}: uncertain contrast for {sid}")
            rule_preferences.append(favored)
            if not favored:
                issues.append(f"{rid}: no eligible candidate has a supported preference")
            trace["contrasts"] = contrast
        if action and fact["state"] == "AMBIGUOUS":
            issues.append(f"{rid}: ambiguous characterization")
        if action and fact["state"] == "PRESENT":
            if rid in ("R4", "R7"):
                trace["status"] = "RECORDED_LEVEL_2_DEFERRED"
            elif not contrast or not available <= contrast.keys():
                issues.append(f"{rid}: missing reviewed contrast for the eligible alternatives")
    if preferred & (rejected | outside) or (rule_preferences and all(rule_preferences)
                                            and not set.intersection(*rule_preferences)):
        issues.append("contradictory preferences; keep the disagreement for review")
    accepted = sorted(set.intersection(*rule_preferences) if rule_preferences else available)
    decision, basis, reasons = "ABSTAIN", None, issues
    if not issues:
        basis = "REVIEWED_CONTRASTS" if rule_preferences else "TECHNICAL_COMPARISON"
        if mode == "DCS" and len(accepted) == 1:
            decision = "SELECT_FOR_REVIEW"
            reasons = ["one candidate consistently supported by the reviewed branch contrasts"]
        else:
            decision = "PRESENT_ALTERNATIVES"
            if not rule_preferences:
                reasons = ["technically reviewable candidates; no reviewed preference"]
            elif len(accepted) > 1:
                reasons = ["reviewed alternatives; no exclusive recommendation"]
            else:
                reasons = ["DES presents a subset without selecting an individual"]
    return {"decision": decision, "basis": basis, "critical_listening_required": True,
            "selected": accepted[0] if decision == "SELECT_FOR_REVIEW" else None,
            "alternatives": accepted if decision == "PRESENT_ALTERNATIVES" else [],
            "subset": accepted if decision == "PRESENT_ALTERNATIVES" and mode == "DES" else [],
            "priorities": PRIORITIES[branch], "reasons": reasons, "rules": traces,
            "excluded_candidates": exclusions,
            "reviewed_profile": review["profile"] if review else None,
            "candidates": candidates}


def select_sdv(candidates, review=None, *, mode="DCS"):
    return _select("SDV", candidates, review, _mode(mode))


def select_sdi(candidates, review=None, *, mode="DCS"):
    return _select("SDI", candidates, review, _mode(mode))


def _mode(mode):
    if mode not in ("DCS", "DES"):
        raise ValueError("unsupported S02 mode")
    return mode


def _package(song, mode, inputs, indicators, candidates, profiles, *, mix=None):
    return {"schema": REPORT_SCHEMA, "profile_schema": REVISION, "song_id": song, "mode": mode,
            "mix": mix, "inputs": inputs,
            "indicators": indicators, "generation_authorized": False, "audio_written": False,
            "branches": {
                engine.value: {**selector(candidates[engine.value], profiles.get(engine.value), mode=mode),
                               "fallback": {"provider": provider, "routes": b._BASELINES[engine]}}
                for engine, selector, provider in (
                    (b.motor.Engine.SDV, select_sdv, "MVSEP Reverb Removal"),
                    (b.motor.Engine.SDI, select_sdi, "MVSEP Karaoke"))
            }}


def select_saved(dossier_path, review_path, *, compatibility_path=None, profile_path=None, mode="DCS"):
    dossier, review, diagnostic, refs, song, mix = saved.load_selection_inputs(
        dossier_path, review_path, compatibility_path)
    profiles = {}
    if profile_path is not None:
        document, ref = saved._input(profile_path)
        b._fields(document, ("schema", "song_id", "inputs", "review_ref", "branches"), (), "S02 profile")
        if (document["schema"], document["song_id"], document["inputs"]) != (
                REVISION, song, {k: item["sha256"] for k, item in refs.items()}):
            raise ValueError("profile does not identify these exact inputs")
        b._text(document["review_ref"], "review reference")
        profiles = b._fields(document["branches"], (), saved._BRANCHES, "S02 profile branches")
        refs["profile"] = {**ref, "review_ref": document["review_ref"]}
    branches = {}
    for engine, (slot, _) in b._ROLES.items():
        name = engine.value
        base = saved._reference(dossier, name, "B" if slot == "instrumental" else "E", mix)
        reviews = saved._branch(review, name, "review")
        checks = saved._branch(diagnostic, name, "compatibility") if diagnostic else {}
        rows = branches[name] = {}
        for slug, family in b._FAMILIES.items():
            row = saved._candidate(dossier, name, slot, slug, family.value, reviews[slug],
                                   checks.get(slug), base, mix, require_base_levels=False)
            if row["state"] == "REVIEWABLE":
                row["mix_comparison"] = {
                    "status": "DESCRIPTIVE_ONLY", "reference": "mix", "unit": "amplitude",
                    "candidate_minus_mix": {
                        ch: {metric: value - mix["levels"][ch][metric]
                             for metric, value in row["evidence"]["levels"][ch].items()}
                        for ch in ("L", "R")
                    },
                }
            # Saved partial compatibility is descriptive. No operation
            # clearance can be imported from this JSON route.
            rows[row["source"]] = {**row, "reviewable": row["state"] == "REVIEWABLE",
                                  "s06": {"state": "C", "reason": "no exact operation accreditation"}}
    return _package(song, _mode(mode), refs, _descriptors(dossier["mix"], mix), branches, profiles,
                    mix={**mix, "path": dossier["mix"]["path"], "channels": ["L", "R"]})


def _gate_view(status, *, transformation_required=False):
    # B is explicit, not a synonym for every REVIEW_REQUIRED finding.
    if status == gate.Status.ADMISSIBLE:
        return "A"
    if status == gate.Status.REVIEW_REQUIRED and transformation_required:
        return "B"
    return "C"


def select_synthetic(trials, profiles=None, *, mode="DCS"):
    """Run Stage 1 in memory. Its synthetic classification is never state A."""
    report = saved.diagnose_synthetic(trials)
    profiles = b._fields(profiles if profiles is not None else {}, (), saved._BRANCHES,
                         "synthetic profiles")
    branches = {}
    for branch, data in report["branches"].items():
        rows = branches[branch] = {}
        for sid, row in data["candidates"].items():
            gate_status = row["s06"]["status"]
            fixture_status = row.get("synthetic_s06", {}).get("status")
            rows[sid] = {**row, "reviewable": (
                "mata" in row and fixture_status != gate.Status.INCOMPATIBLE
                and gate_status != gate.Status.INCOMPATIBLE),
                "s06_summary": {"state": _gate_view(gate_status), "status": gate_status}}
    result = _package(report["song_id"], _mode(mode), {"run_id": report["run_id"]},
                      {}, branches, profiles)
    result["origin"] = "synthetic"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("dossier", "review", "output"):
        parser.add_argument("--" + arg, required=True, type=Path)
    for arg in ("compatibility", "profile"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--mode", choices=("DCS", "DES"), default="DCS")
    args = parser.parse_args()
    try:
        b._check_json_paths(args.output, *(p for p in
                            (args.dossier, args.review, args.compatibility, args.profile) if p is not None))
        report = select_saved(args.dossier, args.review, compatibility_path=args.compatibility,
                              profile_path=args.profile, mode=args.mode)
        b._write_json(args.output, report)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
