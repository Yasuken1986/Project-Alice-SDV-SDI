"""MATA M5: assemble evidence already produced by M1–M4."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from html import escape
import json
from typing import Mapping

from .comparisons import Comparison, ComparisonState, Input, SourceContext
from .correspondence import Correspondence, Provenance, Scope, TemporalEvidence
from .observers import Analysis, State
from .streaming import Result, Status


class Origin(str, Enum):
    SYNTHETIC = "synthetic"
    CONTRACT_SIMULATION = "contract_simulation"
    DECLARED_REAL = "declared_real"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class SourceEvidence:
    context: SourceContext
    path: str
    read: Result | None = None
    analysis: Analysis | None = None
    temporal: TemporalEvidence | None = None


def _record(value):
    return asdict(value) if value is not None else None


def _check_read(read: Result) -> None:
    if not isinstance(read, Result) or not isinstance(read.status, Status):
        raise ValueError("invalid read record or status")
    if min(read.completed_frames, read.completed_blocks) < 0 or (
            read.expected_frames is not None and read.completed_frames > read.expected_frames):
        raise ValueError("inconsistent read coverage")
    if read.info is not None and (read.expected_frames != read.info.frames
                                  or read.sample_rate != read.info.sample_rate):
        raise ValueError("inconsistent read geometry")
    if read.status is Status.COMPLETE and (
            read.info is None or not read.sha256 or read.completed_frames != read.expected_frames
            or read.completed_frames <= 0 or read.completed_blocks <= 0):
        raise ValueError("COMPLETE read without full coverage or identity")


def _same_file(left: Result | None, right: Result | None) -> bool:
    if left is None or right is None:
        return left is right
    # Separate passes can use different block sizes, and failures can lack
    # identity metadata. Compare only facts available in both records.
    return all(x is None or y is None or x == y for x, y in (
        (left.sha256, right.sha256), (left.info, right.info),
        (left.expected_frames, right.expected_frames), (left.sample_rate, right.sample_rate)))


def _validate_analysis(source: SourceEvidence, read: Result | None) -> None:
    a = source.analysis
    if a is None:
        return
    if not isinstance(a, Analysis) or not isinstance(a.state, State):
        raise ValueError("invalid analysis record or state")
    if a.source != source.path or (a.read is not None and not _same_file(a.read, read)):
        raise ValueError("analysis file or read does not match its source")
    if a.read is not None:
        _check_read(a.read)
    if a.complete and (a.read is None or a.read.status is not Status.COMPLETE):
        raise ValueError("complete analysis without complete read")
    if not a.complete and a.observations:
        raise ValueError("incomplete analysis contains published observations")
    read = a.read
    progress = {p.region: p for p in a.progress}
    if len(progress) != len(a.progress):
        raise ValueError("ambiguous region progress")
    keys = set()
    for o in a.observations:
        key = (o.method, o.version, o.channel, o.region, o.band)
        if key in keys:
            raise ValueError("ambiguous observation identity")
        keys.add(key)
        if (not isinstance(o.state, State) or o.source != source.path or read is None
                or o.sha256 != read.sha256 or o.region.end > read.completed_frames
                or not 0 <= o.measured_frames <= o.region.end - o.region.start
                or (o.state is State.OK) != (o.value is not None)):
            raise ValueError("inconsistent observation identity, coverage or value")
        if o.region not in progress:
            raise ValueError("observation without region progress")


def _bind(operand: Input, sources: Mapping[str, SourceEvidence]) -> dict:
    src = sources.get(operand.context.source_id)
    if (src is None or src.context != operand.context or src.analysis != operand.analysis
            or src.temporal != operand.temporal):
        raise ValueError("comparison operand does not match registered source evidence")
    matches = [i for i, obs in enumerate(src.analysis.observations) if obs == operand.observation]
    if len(matches) != 1:
        raise ValueError("comparison operand is absent or ambiguous in registered observations")
    return {"source_id": src.context.source_id, "observation_index": matches[0]}


def _covered(item: Input) -> bool:
    t = item.temporal
    if (t is None or t.status is not Correspondence.VERIFIED or t.synthetic_outcome is not None
            or t.calibration is None or t.calibration.provenance is not Provenance.INDEPENDENT_REFERENCE
            or t.calibration.scope is not Scope.REAL_OUTPUT):
        return False
    region = item.observation.region
    if t.mix is None or t.output is None or t.mix.info is None or t.output.info is None:
        return False
    mix, output = t.mix.info, t.output.info
    if (mix.frames, mix.channels, mix.sample_rate) != (output.frames, output.channels, output.sample_rate):
        return False
    edges = (*t.guards, t.tail) if t.tail is not None else t.guards
    if any(not edge.consistent or edge.compared_frames != edge.end_frame - edge.start_frame
           for edge in edges):
        return False
    for channel in ("L", "R"):
        intervals = [(r.start_frame, r.end_frame) for r in t.regions
                     if r.channel == channel and r.decisive and r.best_lag_frames == 0]
        intervals.extend((e.start_frame, e.end_frame) for e in edges)
        if any(not 0 <= start < end <= mix.frames for start, end in intervals):
            return False
        cursor = region.start
        for start, end in sorted(intervals):
            if end <= cursor:
                continue
            if start > cursor:
                break
            cursor = end
            if cursor >= region.end:
                break
        if cursor < region.end:
            return False
    return True


def build_report(run_id: str, song_id: str, origin: Origin, sources: tuple[SourceEvidence, ...],
                 comparisons: Mapping[str, Comparison | None]) -> dict:
    """Return a JSON-ready report. Missing requested comparisons use None."""
    if not run_id.strip() or not song_id.strip() or not isinstance(origin, Origin):
        raise ValueError("run, song and origin are required")
    by_id: dict[str, SourceEvidence] = {}
    reads: dict[str, Result | None] = {}
    for source in sources:
        ctx = source.context
        if (not source.path.strip() or not ctx.source_id.strip() or ctx.song_id != song_id
                or ctx.source_id in by_id or ctx.role not in {"mix", "candidate"}):
            raise ValueError("invalid or duplicate source identity")
        by_id[ctx.source_id] = source
        read = source.read if source.read is not None else (source.analysis.read if source.analysis else None)
        if read is not None:
            _check_read(read)
        reads[ctx.source_id] = read
        _validate_analysis(source, read)

    entries = {}
    checks = {}
    findings = []

    def finding(level: str, evidence: str, reason: str) -> None:
        findings.append({"level": level, "evidence": evidence, "reason": reason})

    def pointer(section: str, key: str) -> str:
        return "/" + section + "/" + key.replace("~", "~0").replace("/", "~1")

    if origin is Origin.UNKNOWN:
        finding("unknown", "/origin", "execution origin unknown")
    elif origin is Origin.DECLARED_REAL:
        finding("limitation", "/origin", "real origin is caller-declared; no operational validation")
    else:
        finding("limitation", "/origin", "synthetic evidence; not operational")
    if not by_id:
        finding("unknown", "/sources", "no sources supplied")
    for key, src in sorted(by_id.items()):
        base = pointer("sources", key)
        r, a, t = reads[key], src.analysis, src.temporal
        if not src.context.semantics.strip() or not src.context.semantics_confirmed or (
                src.context.role == "candidate" and not all((src.context.branch, src.context.model,
                                                             src.context.checkpoint, src.context.configuration))):
            finding("unknown", base + "/context", "source provenance or semantics not confirmed")
        if r is None or r.status is Status.UNKNOWN:
            finding("unknown", base + "/read", "read coverage unknown")
        elif r.status is not Status.COMPLETE:
            finding("failed" if r.status is Status.FAILED else "incomplete",
                    base + "/read", r.reason or "read not complete")
        if a is None:
            finding("unknown", base + "/analysis", "analysis missing")
        elif not a.complete:
            finding("failed" if a.state is State.ERROR else "incomplete", base + "/analysis",
                    a.reason or "analysis not complete")
        else:
            song = [p for p in a.progress if p.region.name == "song" and p.region.start == 0
                    and p.region.end == r.expected_frames]
            if len(song) != 1 or any(
                    not p.finalized or p.level_stereo_frames != p.region.end - p.region.start
                    or p.spectral_frames != p.region.end - p.region.start or p.spectral_windows < 1
                    for p in a.progress):
                finding("incomplete", base + "/analysis/progress", "whole-song or region coverage insufficient")
            if not any(o.state is State.OK for o in a.observations):
                finding("incomplete", base + "/analysis/observations", "no available observations")
            for i, o in enumerate(a.observations):
                if (o.state is not State.OK or o.measured_frames != o.region.end - o.region.start
                        or not any(p.region == o.region and p.finalized for p in a.progress)):
                    finding("failed" if o.state is State.ERROR else "incomplete",
                            base + f"/analysis/observations/{i}", o.reason or "observation unavailable or incomplete")

        if t is not None:
            if not isinstance(t, TemporalEvidence) or not isinstance(t.status, Correspondence):
                raise ValueError("invalid temporal evidence")
            matches = [k for k, other in by_id.items() if other.context.role == "mix"
                       and other.path == t.mix_path and _same_file(reads[k], t.mix)]
            if (src.context.role != "candidate" or t.output_path != src.path
                    or (t.output is not None and not _same_file(t.output, r)) or len(matches) > 1):
                raise ValueError("temporal evidence is detached from its source")
            for name, embedded in (("mix", t.mix), ("output", t.output)):
                if embedded is not None:
                    _check_read(embedded)
                    if embedded.status is Status.FAILED:
                        finding("failed", base + "/temporal/" + name, embedded.reason or "temporal read failed")
                    elif embedded.status is not Status.COMPLETE:
                        finding("incomplete", base + "/temporal/" + name, embedded.reason or "temporal read incomplete")
            if not matches or t.output is None or t.status is not Correspondence.VERIFIED:
                finding("incomplete", base + "/temporal", t.reason or "temporal evidence insufficient")
            if (t.synthetic_outcome is not None or t.calibration is None
                    or t.calibration.provenance is not Provenance.INDEPENDENT_REFERENCE
                    or t.calibration.scope is not Scope.REAL_OUTPUT):
                finding("incomplete", base + "/temporal", "temporal evidence does not establish operational verification")
            if t.status is Correspondence.VERIFIED and (t.mix is None or t.output is None
                    or t.mix.status is not Status.COMPLETE or t.output.status is not Status.COMPLETE):
                raise ValueError("VERIFIED temporal status without complete reads")
        elif src.context.role == "candidate":
            finding("unknown", base + "/temporal", "candidate correspondence missing")
        entries[key] = {"context": _record(src.context), "path": src.path, "read": _record(r),
                        "analysis": _record(a), "temporal": _record(t),
                        "temporal_intervals": t.comparison_intervals if t else None,
                        "temporal_reference_source_id": matches[0] if t and matches else None}

    if not comparisons:
        finding("unknown", "/comparisons", "no comparison requests supplied")
    for key, result in sorted(comparisons.items()):
        if not key.strip():
            raise ValueError("empty comparison identity")
        ref = pointer("comparisons", key)
        if result is None:
            checks[key] = None
            finding("unknown", ref, "no result for requested comparison")
            continue
        if not isinstance(result, Comparison) or not isinstance(result.state, ComparisonState):
            raise ValueError("invalid comparison record or state")
        comparable = result.state is ComparisonState.COMPARABLE
        if ((comparable and result.delta is None)
                or (not comparable and (result.delta is not None or result.ratio is not None))):
            raise ValueError("comparison state is inconsistent with its values")
        left, right = _bind(result.left, by_id), _bind(result.right, by_id)
        if comparable and any(item.observation.state is not State.OK
                              for item in (result.left, result.right)):
            raise ValueError("COMPARABLE result with unavailable observation")
        if comparable and any(
            item.context.role == "candidate" and not _covered(item)
            for item in (result.left, result.right)
        ):
            raise ValueError("COMPARABLE candidate without verified temporal coverage")
        checks[key] = {"state": result.state, "reason": result.reason, "left": left, "right": right,
                       "operation": result.operation, "delta": result.delta, "ratio": result.ratio,
                       "ratio_reason": result.ratio_reason, "limits": result.limits}
        if not comparable:
            finding("failed" if result.state is ComparisonState.FAILED else "incomplete", ref, result.reason)

    levels = {f["level"] for f in findings}
    report = {"schema_version": 1, "run_id": run_id, "song_id": song_id, "origin": origin,
              "diagnosis": "failed" if "failed" in levels else
              "incomplete" if levels & {"incomplete", "unknown"} else "complete",
              "sources": entries, "comparisons": checks, "findings": findings}
    # Round-trip produces plain JSON data, rejecting NaN/Inf and unsupported types.
    return json.loads(json.dumps(report, allow_nan=False))


def render_json(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n"


def render_markdown(report: dict) -> str:
    def safe(value):
        return escape(str(value)).replace("\n", " ").replace("\r", " ").replace("|", "&#124;")

    out = ["# Diagnóstico MATA", "",
           f"Ejecución: {safe(report['run_id'])} · Canción: {safe(report['song_id'])}",
           f"Origen: {safe(report['origin'])} · Estado: **{safe(report['diagnosis'])}**", "",
           "## Fuentes y observaciones", ""]
    if not report["sources"]:
        out.append("Sin fuentes registradas.")
    for key, src in report["sources"].items():
        r, a, t = src["read"], src["analysis"], src["temporal"]
        out += [f"### {safe(key)}", "",
                f"- Archivo: {safe(src['path'])}; SHA-256: {safe(r['sha256'] if r else None)}",
                f"- Lectura: {safe(r['status'])}; frames: {r['completed_frames']}/{r['expected_frames']}"
                if r else "- Lectura: desconocida",
                f"- Análisis: {safe(a['state'])}" if a else "- Análisis: desconocido",
                f"- Correspondencia: {safe(t['status'])} (diagnóstico sintético: {safe(t['synthetic_outcome'])})"
                if t else "- Correspondencia: sin registro", ""]
        for i, o in enumerate(a["observations"] if a else ()):
            value = o["value"]
            summary = f"{len(value)} bins (ver JSON)" if isinstance(value, list) else safe(value)
            out.append(f"- [{i}] {safe(o['method'])} · {safe(o['channel'])} · {safe(o['region']['name'])}: "
                       f"{safe(o['state'])}; {summary} {safe(o['unit'])}")
        out.append("")
    out += ["## Comparaciones", ""]
    if not report["comparisons"]:
        out.append("Sin comparaciones registradas.")
    for key, result in report["comparisons"].items():
        if result is None:
            out.append(f"- {safe(key)}: sin resultado")
        else:
            refs = " / ".join(f"{safe(result[k]['source_id'])}[{result[k]['observation_index']}]"
                              for k in ("left", "right"))
            delta = result["delta"]
            summary = f"{len(delta)} bins (ver JSON)" if isinstance(delta, list) else safe(delta)
            out.append(f"- {safe(key)}: {safe(result['state'])} · {refs} · Δ: {summary} · {safe(result['reason'])}")
    out += ["", "## Limitaciones y datos pendientes", ""]
    out += [f"- {safe(f['level'])} · {safe(f['evidence'])}: {safe(f['reason'])}" for f in report["findings"]]
    return "\n".join(out) + "\n"
