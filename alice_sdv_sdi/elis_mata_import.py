"""Import saved Elis descriptors into M5 without opening any media."""
import argparse
import csv
from dataclasses import asdict
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re

from mata.comparisons import SourceContext, _METRICS
from mata.diagnostics import Origin, SourceEvidence, build_report
from mata.observers import Analysis, Band, Observation, Progress, Region, SpectralGrid, SpectrumConfig, State
from mata.streaming import AudioInfo, Result, Status

from . import prueba_b as b
from .prueba_b_adjudication import _branch, _envelope
from .prueba_b_dossier import BASE, MODELS


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _read(path, suffix):
    path = Path(path)
    _require(path.suffix == suffix and path.resolve().suffix == suffix,
             f"expected a {suffix} document: {path}")
    raw = path.read_bytes()
    return raw, {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def _number(value):
    value = float(value)
    _require(math.isfinite(value), "non-finite value")
    return value


def _json(path):
    raw, ref = _read(path, ".json")
    return json.loads(raw, object_pairs_hook=b._unique, parse_float=_number,
                      parse_constant=b._reject_constant), ref


def _relative(path, root):
    _require(type(path) is str and bool(path), "missing source path")
    p = PurePosixPath(path)
    _require(".." not in p.parts and (not p.is_absolute() or p.is_relative_to(root)),
             "source path outside declared root")
    return str(p.relative_to(root) if p.is_absolute() else p)


def _inventory(doc):
    root = PurePosixPath(doc["directorio"])
    _require(root.is_absolute() and root.anchor == "/" and root != PurePosixPath("/")
             and ".." not in root.parts, "invalid inventory root")
    rows, hashes = {}, set()
    for row in doc["archivos"]:
        path, sha = _relative(row["archivo"], root), row["sha256"]
        _require(path not in rows and isinstance(sha, str) and re.fullmatch("[0-9a-f]{64}", sha)
                 and sha not in hashes, "invalid or ambiguous inventory identity/hash")
        rows[path] = row
        hashes.add(sha)
    _require(len(rows) == doc["cantidad_archivos"], "inventory count mismatch")
    return root, rows


def _observation(raw, region, read, path):
    _require(raw["method"] in _METRICS and raw["version"] == "1", "unknown M3 method/version")
    unit, channels, unsigned = _METRICS[raw["method"]]
    _require(raw["unit"] == unit and raw["channel"] in channels and raw["source"] == path
             and raw["sha256"] == read.sha256 and Region(**raw["region"]) == region
             and type(raw["measured_frames"]) is int and raw["measured_frames"] == region.end,
             "M3 identity, units or coverage mismatch")
    fields = dict(raw, region=region, state=State(raw["state"]))
    if raw["band"] is not None:
        fields["band"] = Band(**raw["band"])
    grid = raw["grid"]
    method = raw["method"]
    spectral = method in {"mean_periodogram", "band_power", "band_fraction"}
    _require((grid is not None) == spectral and
             (raw["band"] is not None) == (method in {"band_power", "band_fraction"}),
             "M3 spectral metadata mismatch")
    if grid is not None:
        cfg = grid["config"]
        config = SpectrumConfig(**dict(cfg, bands=tuple(Band(**row) for row in cfg["bands"])))
        hz = read.info.sample_rate / config.fft_frames
        frequencies = tuple(grid["frequencies_hz"])
        _require(frequencies == tuple(i * hz for i in range(config.fft_frames // 2 + 1))
                 and grid["step_hz"] == hz and grid["sample_rate_hz"] == read.info.sample_rate
                 and grid["region_origin_frame"] == 0 and grid["windows"] > 0
                 and 0 < grid["last_window_frames"] <= config.window_frames
                 and (fields["band"] is None or fields["band"] in config.bands),
                 "invalid M3 spectral grid")
        fields["grid"] = SpectralGrid(**dict(grid, frequencies_hz=frequencies, config=config))
    value = raw["value"]
    if fields["state"] is State.OK:
        values = value
        if method == "mean_periodogram":
            _require(type(values) is list and len(values) == len(frequencies), "invalid periodogram shape")
            fields["value"] = tuple(values)
        else:
            values = [value]
        _require(all(type(v) in (int, float) and math.isfinite(v) and (not unsigned or v >= 0)
                     for v in values), "invalid observation value")
    else:
        _require(value is None and fields["state"] in (State.UNAVAILABLE, State.NOT_APPLICABLE)
                 and bool(raw["reason"]), "invalid missing observation")
    peak = raw["peak_frame"]
    _require(peak is None or (method == "sample_peak" and type(peak) is int
                              and 0 <= peak < region.end), "invalid peak coordinate")
    return Observation(**fields)


def _source(ctx, path, saved, root, rows, seen):
    identity = _relative(path, root) if path is not None else None
    if saved is None:
        return SourceEvidence(ctx, path or f"missing:{ctx.source_id}"), None
    _require(saved["source"] == path and saved["state"] == "OK", "M3 source or state mismatch")
    r = saved["read"]
    info = AudioInfo(**r["info"])
    _require(info.container in ({"FLAC", "WAV"} if ctx.role == "mix" else {"WAV"})
             and saved.get("origin", "declared_real") == "declared_real",
             "only saved real-file records are supported")
    row = rows.get(identity)
    _require(row is not None and r["sha256"] == row["sha256"] and r["sha256"] not in seen,
             "saved source hash or identity mismatch")
    seen.add(r["sha256"])
    _require(all(getattr(info, k) == row[s] for k, s in (
        ("container", "formato"), ("subtype", "subtipo"), ("size_bytes", "bytes"),
        ("frames", "frames"), ("channels", "canales"), ("sample_rate", "sample_rate")))
        and info.channels == 2 and info.sample_rate == r["sample_rate"] == 44100
        and r["completed_frames"] == r["expected_frames"] == info.frames > 0
        and r["status"] == "complete" and r["completed_blocks"] > 0, "M1 geometry or coverage mismatch")
    read = Result(**dict(r, info=info, status=Status(r["status"])))
    region = Region("song", 0, info.frames)
    observations = tuple(_observation(o, region, read, path) for o in saved["observations"])
    required = {(m, ch) for m, (_, channels, _) in _METRICS.items()
                if m not in ("band_power", "band_fraction") for ch in channels}
    _require({(o.method, o.channel) for o in observations} >= required, "incomplete M3 observations")
    progress = tuple(Progress(**dict(p, region=Region(**p["region"]))) for p in saved["progress"])
    _require(len(progress) == 1 and progress[0].region == region and progress[0].finalized is True
             and progress[0].level_stereo_frames == progress[0].spectral_frames == region.end
             and progress[0].spectral_windows > 0
             and all(o.grid is None or o.grid.windows == progress[0].spectral_windows
                     for o in observations)
             and saved["affected_interval"] is None and saved["reason"] is None,
             "M3 progress mismatch")
    analysis = Analysis(path, State.OK, read, observations, progress)
    levels = b._level_evidence({ctx.source_id: {"stage": "import", "status": "OK",
                              "m1": r, "path": path, "observations": saved["observations"]}},
                              ctx.source_id, "import")
    return SourceEvidence(ctx, path, read, analysis), levels


def _saved(entry):
    if entry is None:
        return None
    return dict(source=entry["path"], state=entry["status"], read=entry["m1"],
                **{k: entry[k] for k in ("observations", "progress", "affected_interval", "reason")})


_CSV_FIELDS = (
    "start_s", "end_s", "rms_L_dbfs", "rms_R_dbfs", "peak_L_dbfs", "peak_R_dbfs",
    "crest_L_db", "crest_R_db", "centroid_L_hz", "centroid_R_hz", "flatness_L",
    "flatness_R", "spectral_flux",
)


def _profile(char, summary, csv_data, mix, root):
    _require(_relative(char["source_file"], root) == _relative(mix.path, root)
             and summary["source"] == char["source_file"]
             and all(summary[k] == char[k] for k in ("sample_rate_hz", "channels", "duration_s",
                                                     "window_s", "fft_size", "stereo_correlation_global"))
             and char["window_s"] == 1 and char["fft_size"] == 65536,
             "historical Mix profile mismatch")
    rate, frames = mix.read.info.sample_rate, mix.read.info.frames
    _require((char["sample_rate_hz"], char["channels"], char["frames"], char["duration_s"])
             == (rate, 2, frames, round(frames / rate, 6)), "historical Mix geometry mismatch")
    reader = csv.DictReader(io.StringIO(csv_data.decode("utf-8")))
    rows, windows = list(reader), char["windows"]
    _require(tuple(reader.fieldnames or ()) == _CSV_FIELDS and
             len(rows) == len(windows) == (frames + rate - 1) // rate,
             "historical window count or CSV columns mismatch")
    for i, (row, window) in enumerate(zip(rows, windows, strict=True)):
        _require(None not in row and all(row[k] is not None and _number(row[k]) == window[k]
                                        for k in _CSV_FIELDS)
                 and (window["start_s"], window["end_s"]) == (i, round(min(i + 1, frames / rate), 3)),
                 "historical CSV/JSON window identity mismatch")
    return {"association": "DECLARED_MIX_NAME_AND_GEOMETRY; NO INDEPENDENT AUDIO HASH",
            "method": "Elis legacy: Hann FFT 65536; centred L/R Pearson; rounded dBFS",
            "producer": "evidencia/elis/scripts/elis_mata.py",
            "summary_producer": "evidencia/elis/scripts/elis_resumen_mata.py",
            "characterization": char, "summary": summary, "csv_matched_windows": len(rows)}


def import_elis(dossier_path, review_path, inventory_path, characterization_path, summary_path, csv_path):
    dossier, d_ref = _json(dossier_path)
    review, r_ref = _json(review_path)
    inventory, i_ref = _json(inventory_path)
    char, c_ref = _json(characterization_path)
    summary, s_ref = _json(summary_path)
    csv_data, csv_ref = _read(csv_path, ".csv")
    song = b._text(dossier["song_id"], "song")
    _envelope(dossier, "alice-prueba-b-dossier-v1", song, "dossier")
    _envelope(review, "alice-prueba-b-technical-review-v1", song, "review")
    _require(dossier["decisions"] == dict.fromkeys(BASE, "ABSTAIN"), "non-abstaining dossier")
    root, rows = _inventory(inventory)
    seen = set()
    mix_row = dossier["mix"]
    mix, mix_levels = _source(SourceContext("mix", song, "mix", "mixture", True),
                              mix_row["path"], _saved(mix_row), root, rows, seen)
    _require(mix_row["stage"] == "PRE" and review["mix"] == mix_levels, "review Mix mismatch")
    sources, comparisons, branches = [mix], {}, {}
    links = {"mix": {"dossier_pointer": "/mix"}}
    for branch, (family, slots, _) in BASE.items():
        base_rows = dossier["base"][branch]["stems"]
        reviewed = _branch(review, branch, "review")
        reference_id = slots["B" if branch == "SDV" else "E"][0]
        reference = None
        for letter, (sid, slot, role) in slots.items():
            entry = base_rows[letter]
            _require(tuple(entry[k] for k in ("source_id", "family", "destination", "slot", "role",
                                              "group", "mix_ref"))
                     == (sid, family, branch, slot, role, "BASE", "mix"), "base identity mismatch")
            declared, saved = entry["input"], entry["saved_mata"]
            prov = entry["provenance"]
            links[sid] = {"dossier_pointer": f"/base/{branch}/stems/{letter}", "provenance": prov}
            ctx = SourceContext(sid, song, "candidate", slot, False, branch, prov.get("model"),
                                prov.get("checkpoint"), prov.get("config_sha256"))
            src, levels = _source(ctx, declared["path"] if declared else None, saved, root, rows, seen)
            if levels is not None:
                _require(dossier["base_mix_binding"] == "SAVED_MIX_HASH_MATCH"
                         and all(declared[k] == v for k, v in asdict(src.read.info).items())
                         and declared["sha256"] == src.read.sha256
                         and levels == entry["evaluation"]["mata_levels"], "base evidence disagreement")
            sources.append(src)
            if sid == reference_id:
                reference = levels
        role = "instrumental" if branch == "SDV" else "vocals"
        candidates = {}
        for slug, model_family in b._FAMILIES.items():
            entry = dossier["support"][slug][role]
            reviewed_row = reviewed[slug]
            sid = f"{slug}:{role}"
            _require(tuple(entry[k] for k in ("source_id", "family", "destination", "role", "group", "mix_ref"))
                     == (sid, model_family.value, branch, role, "SUPPORT", "mix")
                     and entry["catalog_model_id"] == MODELS[slug] and reviewed_row["source"] == sid
                     and entry["historical_status"] == reviewed_row["candidate_status"]
                     and entry["provenance"] == reviewed_row["provenance"], "support identity mismatch")
            prov, evidence = entry["provenance"], entry["evidence"]
            links[sid] = {"dossier_pointer": f"/support/{slug}/{role}",
                          "review_pointer": f"/branches/{branch}/candidates/{slug}", "provenance": prov}
            ctx = SourceContext(sid, song, "candidate", role, False, branch, prov.get("model"),
                                prov.get("checkpoint"), prov.get("config_sha256"))
            _require(evidence is None or evidence["stage"] == "POST_COMPLEMENT", "support stage mismatch")
            src, levels = _source(ctx, evidence["path"] if evidence else None, _saved(evidence), root, rows, seen)
            if levels is not None:
                _require(levels == entry["levels"] == reviewed_row["evidence"], "support evidence disagreement")
            sources.append(src)
            comparisons[sid] = None
            candidates[sid] = {"provenance": prov,
                               "eligibility": reviewed_row["eligibility"],
                               "levels": levels, "comparison": "DESCRIPTIVE_ONLY" if levels and reference
                               else "NOT_VERIFIED", "M4": "ABSTAINED"}
        branches[branch] = {"decision": "ABSTAIN", "reference_id": reference_id,
                            "reference_levels": reference, "candidates": candidates}
    _require(all(s.read is None or s.read.info.frames == mix.read.info.frames for s in sources),
             "source geometry differs from the Mix")
    report = build_report(d_ref["sha256"], song, Origin.DECLARED_REAL, tuple(sources), comparisons)
    return dict(report, inputs={"dossier": d_ref, "review": r_ref, "inventory": i_ref,
                               "characterization": c_ref, "summary": s_ref, "csv": csv_ref},
                historical_mix_profile=_profile(char, summary, csv_data, mix, root), branches=branches,
                source_links=links,
                evidence_domains={"saved_measurements": "DECLARED_REAL", "synthetic": "NOT_IMPORTED",
                                  "operational": "NOT_ACCREDITED"},
                s06="NOT_ACCREDITED", audio_written=False, generation_authorized=False,
                execution_authorized=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("dossier", "review", "inventory", "characterization", "summary", "csv", "output")
    for name in names:
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = vars(parser.parse_args(argv))
    try:
        report = import_elis(*(args[name] for name in names[:-1]))
        _require(args["output"].suffix == ".json", "output must be a new JSON document")
        b._write_json(args["output"], report)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
