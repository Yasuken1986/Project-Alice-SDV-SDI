"""Hito 2: review saved single-auxiliary contrasts and describe plans."""
import argparse
import hashlib
import json

from . import assisted_planner as inventory


CRITERIA = {
    "SDV": ("instrumental_leakage", "vocal_identity", "vocal_tails_and_space"),
    "SDI": ("vocal_contamination", "instrumental_body_and_attacks", "instrumental_tails_and_stereo"),
}
KINDS = ("MEASURED_FACT", "DOCUMENTED_FACT", "LISTENING_OBSERVATION", "HYPOTHESIS", "UNKNOWN")
CONTRAST_SCHEMA = "alice-assisted-contrasts-v1"
DOSSIER_SCHEMA = "alice-prueba-b-dossier-v1"


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def _resolve(document, pointer):
    for key in pointer.split("/")[1:]:
        document = document[key.replace("~1", "/").replace("~0", "~")]
    return document


def _source(dossier, record):
    return _resolve(dossier, record["references"][0]["pointer"])


def _coverage(read, frames):
    info = inventory._optional(read.get("info"), "read info")
    return (type(frames) is int and frames > 0 and read.get("status") == "complete"
            and read.get("expected_frames") == read.get("completed_frames") == info.get("frames") == frames
            and info.get("sample_rate") == 44100 and info.get("channels") == 2)


def _measurements(saved, sha, reference, stage):
    observations = inventory._observations(saved)
    return {
        "kind": "MEASURED_FACT", "stage": stage, "sha256": sha, "reference": reference,
        "status": saved.get("status", saved.get("state", "UNKNOWN")),
        "methods": sorted({obs["method"] for obs in observations
                           if inventory._digest(sha) and obs.get("sha256") == sha and obs.get("state") == "OK"
                           and inventory._text(obs.get("method"))}),
        "use": "DESCRIPTIVE_ONLY",
    }


def _operand(record):
    return {key: record[key] for key in ("source_id", "sha256", "family", "role",
                                         "slot", "provenance", "declaration")}


def _plan(song, branch, mix_sha, route, base, auxiliary, configuration, scope, reviewed=None):
    core = {
        "schema": "alice-assisted-plan-v1", "song_id": song, "branch": branch, "mix_sha256": mix_sha,
        "base_route": route, "base": _operand(base), "auxiliaries": [_operand(auxiliary)] if auxiliary else [],
        "configuration": configuration, "scope": scope, "reviewed_contrast": reviewed,
        "steps": [
            {"operation": "PROPOSE_SINGLE_AUXILIARY_ESTIMATE" if auxiliary else "BASE_ESTIMATE",
             "operands": [base["source_id"], auxiliary["source_id"]] if auxiliary else [base["source_id"]]},
            {"operation": "SUBTRACT_ESTIMATE_FROM_MIX", "operands": ["ORIGINAL_MIX", "ESTIMATE"]},
        ],
    }
    return {**core, "sha256": _sha(core),
            "s06": "UNREPRESENTABLE_OPERATION" if auxiliary else "NOT_VERIFIED",
            "generation_authorized": False, "execution_authorized": False}


def _items(value):
    if not isinstance(value, list):
        raise ValueError("criterion evidence must be a list")
    for item in value:
        item = inventory._obj(item, "criterion evidence")
        if item.get("kind") not in KINDS or not inventory._text(item.get("note")):
            raise ValueError("criterion evidence needs a valid kind and note")
        if item["kind"] != "UNKNOWN" and not inventory._text(item.get("ref")):
            raise ValueError("criterion evidence needs a reference")
    return value


def _criteria(branch, raw):
    raw = inventory._optional(raw, "reviewed criteria")
    if raw.keys() - set(CRITERIA[branch]):
        raise ValueError("criterion does not belong to this branch")
    result = {}
    for name in CRITERIA[branch]:
        entry = inventory._optional(raw.get(name), "criterion")
        favor = _items(entry.get("for", []))
        against = _items(entry.get("against", []))
        gaps = entry.get("gaps", [])
        if not isinstance(gaps, list) or not all(map(inventory._text, gaps)):
            raise ValueError("criterion gaps must be a list of descriptions")
        declared = entry.get("state", "UNKNOWN")
        if declared not in ("SUPPORTS_REVIEW", "RISK", "UNKNOWN"):
            raise ValueError("unknown criterion state")
        positive = any(item["kind"] == "LISTENING_OBSERVATION" for item in favor)
        negative = any(item["kind"] in ("MEASURED_FACT", "DOCUMENTED_FACT", "LISTENING_OBSERVATION")
                       for item in against)
        state = ("RISK" if negative or declared == "RISK"
                 else "SUPPORTS_REVIEW" if declared == "SUPPORTS_REVIEW" and positive and not gaps else "UNKNOWN")
        result[name] = {"state": state, "reviewed_state": declared, "for": favor, "against": against,
                        "gaps": gaps or (["reviewed listening contrast missing"] if state == "UNKNOWN" else [])}
    return result


def _evaluate_branch(branch, context, dossier, proposals, pre, s02_branch):
    family, _, slot, _, _, route = inventory.BRANCHES[branch]
    info = context["branches"][branch]
    song, mix_sha = context["song_id"], context["mix"]["sha256"]
    frames = context["mix"]["completed_frames"]
    scope = {"start_frame": 0, "end_frame": frames, "channels": ["L", "R"]}
    base = info["base"]["artifacts"].get(slot)
    base_plan = None
    base_post = None
    if base:
        base_row = _source(dossier, base)
        _, base_read, base_saved = inventory._artifact(base_row, "base")
        base_complete = base_read.get("sha256") == base["sha256"] and _coverage(base_read, frames)
        base_post = _measurements(base_saved, base["sha256"], base["references"][0], "POST_BASE")
        if base["state"] == "DOCUMENTED" and base_complete:
            base_plan = _plan(song, branch, mix_sha, route, base, None,
                              {"method": "BASE_ONLY", "parameters": {}}, scope)

    reasons = []
    if not base_plan:
        reasons.append("BASE_IDENTITY_OR_COVERAGE_INCOMPLETE")
    if not pre:
        reasons.append("MIX_PRE_COVERAGE_INCOMPLETE")
    assessments = {}
    supported = []
    for item in sorted(info["auxiliaries"], key=lambda row: row["references"][0]["pointer"]):
        sid = item["source_id"]
        pointer = item["references"][0]["pointer"]
        row = _source(dossier, item)
        _, read, saved = inventory._artifact(row, "support")
        proposed = proposals.get(sid) if inventory._text(sid) else None
        checks = list(item["issues"])
        if item["state"] != "DOCUMENTED":
            checks.append("AUXILIARY_IDENTITY_OR_SCOPE_UNVERIFIED")
        elif not _coverage(read, frames):
            checks.append("AUXILIARY_COVERAGE_INCOMPLETE")
        plan = None
        criteria = _criteria(branch, None)
        review_ref = None
        if proposed is None:
            checks.append("NO_REVIEWED_BASE_VS_SINGLE_AUXILIARY_CONTRAST")
        else:
            proposed = inventory._obj(proposed, "reviewed contrast")
            review_ref = {"report": "contrasts", "pointer": inventory._ptr("branches", branch, sid),
                          "record_sha256": _sha(proposed), "review_ref": proposed.get("review_ref")}
            if (not inventory._text(proposed.get("review_ref"))
                    or proposed.get("mix_sha256") != mix_sha
                    or proposed.get("base_sha256") != (base or {}).get("sha256")
                    or proposed.get("auxiliary_sha256") != item["sha256"]
                    or proposed.get("scope") != scope):
                checks.append("CONTRAST_SCOPE_OR_IDENTITY_MISMATCH")
            config = proposed.get("configuration")
            if (not isinstance(config, dict)
                    or set(config) != {"method", "parameters", "fixed_conditions"}
                    or config["method"] != "ANCHORED_LINEAR_EXPERIMENT_V1"
                    or not isinstance(config["parameters"], dict)
                    or not isinstance(config["fixed_conditions"], dict) or not config["fixed_conditions"]):
                checks.append("CONTRAST_CONFIGURATION_INCOMPLETE_OR_UNSUPPORTED")
            if not checks and base_plan and pre:
                criteria = _criteria(branch, proposed.get("criteria"))
                states = {entry["state"] for entry in criteria.values()}
                if "RISK" in states:
                    checks.append("MATERIAL_RISK_OR_CONTRADICTION")
                elif "UNKNOWN" in states:
                    checks.append("REVIEWED_CRITERIA_INCOMPLETE")
                else:
                    plan = _plan(song, branch, mix_sha, route, base, item, config, scope, review_ref)
                    supported.append(plan)
        if proposed is not None and checks:
            reasons.extend(checks)
        assessments[pointer] = {
            "source_id": sid, "artifact": item, "base_post": base_post,
            "auxiliary_post": _measurements(saved, item["sha256"], item["references"][0], "POST_COMPLEMENT"),
            "reviewed_contrast": review_ref, "criteria": criteria, "issues": checks,
            "plan_sha256": plan["sha256"] if plan else None,
        }

    known = {row["source_id"] for row in info["auxiliaries"] if inventory._text(row["source_id"])}
    unbound = sorted(proposals.keys() - known)
    if unbound:
        reasons.append("CONTRAST_FOR_UNKNOWN_AUXILIARY")
    # Plans with unlike control conditions cannot be offered as comparable alternatives.
    if len({_sha(p["configuration"]["fixed_conditions"]) for p in supported}) > 1:
        reasons.append("INCONSISTENT_COMPARISON_CONDITIONS")
    decision = "ABSTAIN"
    if not reasons and supported:
        decision = "SELECT_FOR_REVIEW" if len(supported) == 1 else "PRESENT_ALTERNATIVES"
    elif not reasons:
        reasons.append("NO_DEFENSIBLE_SINGLE_AUXILIARY_PLAN")
    return {
        "decision": decision, "reasons": sorted(set(reasons)), "base_family": family,
        "base_inventory": info["base"], "base_plan": base_plan, "base_post": base_post,
        "catalog_availability": info["catalog_availability"],
        "saved_decision": info["saved_decision"], "s02_context": s02_branch,
        "assessments": assessments, "unbound_contrasts": unbound,
        "review_plans": sorted(supported, key=lambda p: p["sha256"]) if decision != "ABSTAIN" else [],
        "selected": supported[0]["sha256"] if decision == "SELECT_FOR_REVIEW" else None,
        "execution_authorized": False, "generation_authorized": False,
    }


def evaluate(dossier_path, *, review_path=None, declarations_path=None, s02_path=None, contrasts_path=None):
    """Evaluate saved JSON. No selection engine, audio, or verification is run."""
    context = inventory.plan(dossier_path, review_path=review_path, declarations_path=declarations_path)
    dossier, ref = inventory._read(dossier_path, DOSSIER_SCHEMA)
    if ref != context["inputs"]["dossier"]:
        raise ValueError("dossier changed during import")
    reports = dict(context["inputs"])
    contrasts = {}
    s02 = {}
    song, mix_sha = context["song_id"], context["mix"]["sha256"]
    if contrasts_path is not None:
        document, reports["contrasts"] = inventory._read(contrasts_path, CONTRAST_SCHEMA)
        if document.get("song_id") != song or document.get("mix_sha256") != mix_sha:
            raise ValueError("contrasts do not refer to the original Mix")
        contrasts = inventory._obj(document.get("branches"), "contrast branches")
        if contrasts.keys() - inventory.BRANCHES.keys():
            raise ValueError("unknown contrast branch")
    if s02_path is not None:
        document, reports["s02"] = inventory._read(s02_path, "S02-level1-report-v2")
        source = inventory._obj(document.get("inputs"), "S02 inputs")
        if (document.get("song_id") != song
                or inventory._obj(document.get("mix"), "S02 Mix").get("sha256") != mix_sha
                or document.get("generation_authorized") is not False
                or any(inventory._obj(source.get(name), f"S02 {name}").get("sha256") != bound["sha256"]
                       for name, bound in context["inputs"].items() if name in ("dossier", "review"))):
            raise ValueError("S02 report does not match saved evidence")
        s02 = inventory._obj(document.get("branches"), "S02 branches")

    mix = dossier["mix"]
    pre = _measurements(mix, mix_sha, context["mix"]["reference"], "PRE")
    branches = {}
    for branch in inventory.BRANCHES:
        old = inventory._optional(s02.get(branch), "S02 branch")
        summary = None if not old else {
            "kind": "DOCUMENTED_FACT", "use": "CONTEXT_ONLY", "decision": old.get("decision"),
            "rules": old.get("rules"), "pointer": inventory._ptr("branches", branch),
        }
        branches[branch] = _evaluate_branch(
            branch, context, dossier, inventory._optional(contrasts.get(branch), "branch contrasts"),
            _coverage(mix["m1"], context["mix"]["completed_frames"]), summary,
        )
    return {"schema": "alice-assisted-evaluation-v1", "song_id": song, "mix_pre": pre, "inputs": reports,
            "branches": branches, "execution_authorized": False, "generation_authorized": False,
            "audio_written": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dossier", required=True)
    for name in ("review", "declarations", "s02", "contrasts"):
        parser.add_argument(f"--{name}")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.dossier, review_path=args.review, declarations_path=args.declarations,
                          s02_path=args.s02, contrasts_path=args.contrasts)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
