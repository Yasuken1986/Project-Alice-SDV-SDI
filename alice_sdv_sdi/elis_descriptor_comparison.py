"""Compare scalar descriptors in an existing Hito 7.2 JSON report."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re

from .elis_mata_import import _json
from .prueba_b import _write_json
from .prueba_b_dossier import MODELS


_REFS = {"SDV": ("rr_b", "mt_9", "instrum", "instrumental"),
         "SDI": ("k_e", "mt_8", "vocals-full", "vocals")}
_FIELDS = ("method", "version", "unit", "channel", "region", "grid", "band")


def _key(obs):
    return json.dumps([obs[k] for k in _FIELDS], sort_keys=True, allow_nan=False)


def _index(report, sid, branch, semantics):
    entry = report["sources"][sid]
    context = entry["context"]
    if (context["source_id"], context["branch"], context["semantics"],
            context["song_id"], context["role"]) != (
            sid, branch, semantics, report["song_id"], "candidate"):
        raise ValueError(f"{sid}: source outside declared scope")
    read, analysis = entry["read"], entry["analysis"]
    identity = {"source_id": sid, "path": entry["path"],
                "sha256": read["sha256"] if read else None,
                "provenance": report["source_links"][sid]["provenance"],
                "dossier_pointer": report["source_links"][sid]["dossier_pointer"],
                "semantics_confirmed": context["semantics_confirmed"]}
    if read is None and analysis is None:
        return identity, None, {}
    if (read is None or analysis is None or analysis["read"] != read
            or analysis["source"] != entry["path"] or analysis["state"] != "OK"
            or read["status"] != "complete" or not re.fullmatch("[a-f0-9]{64}", read["sha256"])):
        raise ValueError(f"{sid}: inconsistent saved analysis")
    info = read["info"]
    frames = info["frames"]
    if (info["container"] != "WAV" or info["channels"] != 2 or info["sample_rate"] != 44100
            or not (0 < frames == read["expected_frames"] == read["completed_frames"])):
        raise ValueError(f"{sid}: inconsistent saved geometry")
    indexed = defaultdict(dict)
    for offset, obs in enumerate(analysis["observations"]):
        region = obs["region"]
        if (obs["sha256"] != read["sha256"] or obs["source"] != entry["path"]
                or not 0 <= region["start"] < region["end"] <= frames
                or obs["measured_frames"] != region["end"] - region["start"]):
            raise ValueError(f"{sid}: observation identity or coverage mismatch")
        group = indexed[obs["method"], obs["channel"]]
        key = _key(obs)
        if key in group:
            raise ValueError(f"{sid}: ambiguous observation")
        group[key] = offset, obs
    identity["geometry"] = {k: info[k] for k in ("sample_rate", "channels", "frames", "subtype")}
    return identity, (info["sample_rate"], frames), indexed


def _descriptor(item):
    if item is None:
        return None
    offset, obs = item
    grid = obs["grid"]
    return {"observation_index": offset, **{k: obs[k] for k in _FIELDS if k != "grid"},
            "grid": ({k: v for k, v in grid.items() if k != "frequencies_hz"} if grid else None)}


def _row(reference, auxiliary, reason=None):
    out = {"reference": _descriptor(reference), "auxiliary": _descriptor(auxiliary),
           "status": "NOT_COMPARABLE"}
    if reason is None:
        left, right = reference[1], auxiliary[1]
        a, b = left["value"], right["value"]
        if left["state"] != "OK" or right["state"] != "OK":
            reason = "saved observation unavailable"
        elif isinstance(a, list) or isinstance(b, list):
            reason = "matching grid; vector comparison omitted from this scalar report"
        elif any(type(value) not in (int, float) or not math.isfinite(value) for value in (a, b)):
            reason = "invalid or missing scalar"
        elif not math.isfinite(b - a):
            reason = "difference is not finite"
        else:
            return dict(out, status="DESCRIPTIVE_ONLY", reference_value=a,
                        auxiliary_value=b, auxiliary_minus_reference=b - a)
    return dict(out, reason=reason)


def _matrix(reference, auxiliary):
    rows = []
    for group in sorted(reference.keys() | auxiliary.keys()):
        left, right = reference.get(group, {}), auxiliary.get(group, {})
        common = left.keys() & right.keys()
        rows.extend(_row(left[k], right[k]) for k in sorted(common))
        unmatched_left = [left[k] for k in sorted(left.keys() - common)]
        unmatched_right = [right[k] for k in sorted(right.keys() - common)]
        if len(unmatched_left) == len(unmatched_right) == 1:
            a, b = unmatched_left[0], unmatched_right[0]
            fields = [k for k in _FIELDS if json.dumps(a[1][k], sort_keys=True)
                      != json.dumps(b[1][k], sort_keys=True)]
            rows.append(_row(a, b, "different " + ", ".join(fields)))
        else:
            rows.extend(_row(a, None, "no auxiliary observation with matching method, channel and scope")
                        for a in unmatched_left)
            rows.extend(_row(None, b, "no reference observation with matching method, channel and scope")
                        for b in unmatched_right)
    return rows


def compare_descriptors(report_path):
    """Read only the JSON generated by Hito 7.2, never any path stored in it."""
    report, ref = _json(report_path)
    if (report["schema_version"] != 1 or report["origin"] != "declared_real"
            or report["evidence_domains"]["saved_measurements"] != "DECLARED_REAL"
            or any(report[k] is not False for k in ("generation_authorized", "execution_authorized",
                                                    "audio_written"))):
        raise ValueError("expected a non-operational Hito 7.2 report")
    branches = {}
    for branch, (sid, model, slot, role) in _REFS.items():
        saved = report["branches"][branch]
        if (saved["decision"], saved["reference_id"]) != ("ABSTAIN", sid):
            raise ValueError(f"{branch}: unexpected reference or decision")
        identity, geometry, ref_index = _index(report, sid, branch, slot)
        candidates = {}
        for slug, model_id in MODELS.items():
            aid = f"{slug}:{role}"
            identity_aux, geo_aux, aux_index = _index(report, aid, branch, role)
            provenance = saved["candidates"][aid]["provenance"]
            if (identity_aux["provenance"] != provenance
                    or provenance.get("model_id") not in (None, model_id)
                    or (identity_aux["sha256"] is not None and identity_aux["sha256"] == identity["sha256"])):
                raise ValueError(f"{aid}: auxiliary identity mismatch")
            if geometry is None or geo_aux is None:
                rows = []
                reason = "reference or auxiliary measurement missing"
            elif geometry != geo_aux:
                rows = []
                reason = "different saved geometry"
            else:
                rows = _matrix(ref_index, aux_index)
                reason = None if rows else "no saved observations"
            counts = {k: sum(r["status"] == k for r in rows) for k in ("DESCRIPTIVE_ONLY", "NOT_COMPARABLE")}
            candidates[model_id] = dict(identity_aux, role=role, matrix=rows, counts=counts,
                                        status="DESCRIPTIVE_ONLY" if counts["DESCRIPTIVE_ONLY"]
                                        else "NOT_COMPARABLE", reason=reason)
        candidates["mt_81"] = {"status": "NOT_AVAILABLE", "role": role,
                                "reason": "no published Elis output in Hito 7.2"}
        branches[branch] = {"decision": "ABSTAIN", "reference": dict(identity, model_id=model),
                            "auxiliaries": candidates}
    return {"schema": "alice-elis-descriptor-comparison-v1", "song_id": report["song_id"],
            "input_report": ref, "source_documents": report["inputs"], "branches": branches,
            "evidence": {"descriptors": "DECLARED_REAL", "operational": "NOT_ACCREDITED",
                         "temporal_correspondence": "NOT_VERIFIED"},
            "limitations": ["differences describe saved observations, not residual signal, bleed or quality",
                            "matching measurement settings do not confirm source semantics or alignment",
                            "no spectral vectors expanded or subtracted"],
            "execution_authorized": False, "generation_authorized": False, "audio_written": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output.suffix != ".json":
            raise ValueError("output must be a new JSON document")
        _write_json(args.output, compare_descriptors(args.input))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
