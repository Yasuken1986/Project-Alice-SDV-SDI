"""Synthetic Prueba B evidence. No file input, selection or rendering."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

import numpy as np

from mata import comparisons as m4, correspondence as m2, diagnostics as m5
from mata.observers import Region, SpectrumConfig, analyze
from mata.streaming import SyntheticStereo, read_audio
from . import compatibility_gate as gate, route_adapter
from .prueba_b_compatibility import WINDOW, _Channel


@dataclass(frozen=True)
class Trial:
    operation: gate.Operation
    mix: SyntheticStereo
    stem: SyntheticStereo
    reference: SyntheticStereo
    reference_context: m4.SourceContext
    expected_reference: gate.Artifact
    spectrum: SpectrumConfig
    regions: tuple[Region, ...]
    window_frames: int
    lag_hops: int
    lag_frames: int


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _measure(trial, reads):
    op = trial.operation
    cfg = op.configuration
    mix, stem, ref = trial.mix, trial.stem, trial.reference
    contexts = (
        m4.SourceContext(mix.source_id, op.song_id, "mix", "mixture", True),
        m4.SourceContext(stem.source_id, op.song_id, "candidate", op.estimate_role,
                         True, op.engine, cfg.model, cfg.checkpoint, cfg.effective_config_sha256),
        trial.reference_context,
    )
    sources = []
    for signal, ctx, read in zip((mix, stem, ref), contexts, reads, strict=True):
        temporal = None
        if signal is not mix:
            temporal = m2.verify_correspondence(mix, signal, window_frames=trial.window_frames,
                                                max_lag_hops=trial.lag_hops)
            if temporal.mix != reads[0] or temporal.output != read:
                raise ValueError(temporal.reason)
        analysis = analyze(signal, trial.spectrum, regions=trial.regions)
        if not analysis.complete or analysis.read != read:
            raise ValueError(analysis.reason or "M3 identity or coverage mismatch")
        sources.append(m5.SourceEvidence(ctx, str(signal), read, analysis, temporal))

    def inputs(source):
        return [m4.Input(source.context, source.analysis, obs, source.temporal)
                for obs in source.analysis.observations]

    comparisons = {}
    descriptors = {}
    for i, (original, candidate, reference) in enumerate(zip(*map(inputs, sources), strict=True)):
        key = str(i)
        result = m4.compare(reference, candidate, reference=original)
        comparisons[key] = result
        levels = m4.synthetic_levels(result)
        if levels is not None:
            descriptors[key] = levels
    report = m5.build_report(op.run_id, op.song_id, m5.Origin.SYNTHETIC, tuple(sources), comparisons)
    report["descriptive_pairs"] = descriptors
    report["temporal_method"] = m2.METHOD
    report["mix_reference"] = mix.source_id
    return report


def _channels(trial):
    """Compare against a known synthetic component, never infer it from the Mix."""
    x, y = (np.frombuffer(s.data, dtype="<f4").reshape(-1, 2)
            for s in (trial.reference, trial.stem))
    results = {}
    for i, label in enumerate(("L", "R")):
        meter = _Channel(trial.lag_frames)
        for start in range(0, len(x), WINDOW):
            a, b = (s[start:start + WINDOW, i].astype(np.float64) for s in (x, y))
            meter.add(a, b, direct=True)
        stats = meter.result(len(x))
        active = np.ptp(x[:, i].astype(float)) > 0 and np.ptp(y[:, i].astype(float)) > 0
        equal = np.array_equal(x[:, i], y[:, i])
        inverted = np.array_equal(x[:, i], -y[:, i])
        # Products of two finite float32 values are exactly representable
        # in float64. Test proportionality before estimating any gain.
        a, b = x[:, i].astype(float), y[:, i].astype(float)
        pivot = int(np.argmax(abs(a)))
        proportional = active and np.array_equal(a * b[pivot], b * a[pivot])
        gain = float(b[pivot] / a[pivot]) if proportional else None
        lag = stats.get("peak_lag_frames")
        overlap = None
        if lag and not stats["peak_at_limit"]:
            overlap = (np.array_equal(a[:-lag], b[lag:]) if lag > 0
                       else np.array_equal(a[-lag:], b[:lag]))
        stats.update(exact_gain=gain, exact_lag_overlap=overlap,
                     sample_grid="EXACT" if active and equal else "UNRESOLVED",
                     polarity_sign=int(np.sign(gain)) if proportional else None,
                     phase_relation=("UNRESOLVED" if not proportional else
                                     "INVERTED" if gain < 0 else "PROPORTIONAL"))
        if "stem_to_mix_rms" in stats:
            stats["candidate_to_reference_rms"] = stats.pop("stem_to_mix_rms")
        stats["exact_samples"] = equal
        stats["exact_inversion"] = inverted if active else None
        stats["first_difference"] = None if equal else int(np.argmax(x[:, i] != y[:, i]))
        stats["phase_scope"] = "one shared bin; full identity only by exact sample comparison"
        results[label] = stats
    distinct = not np.array_equal(x[:, 0], x[:, 1])
    layout = ("UNRESOLVED" if not distinct else "SWAPPED" if np.array_equal(x, y[:, ::-1])
              else "EXACT" if np.array_equal(x, y) else "UNRESOLVED")
    return results, layout


def assess(trial):
    op = trial.operation
    signals = (trial.mix, trial.stem, trial.reference)
    if any(type(s) is not SyntheticStereo for s in signals):
        raise ValueError("only immutable synthetic stereo buffers are accepted")
    if len({s.source_id for s in signals}) != 3:
        raise ValueError("ambiguous source IDs")
    reads = tuple(read_audio(s, lambda block: None) for s in signals)
    artifacts = tuple(gate.Artifact(s.source_id, read.sha256, str(s))
                      for s, read in zip(signals, reads, strict=True))
    route_adapter.diagnostic_direct(op, *artifacts[:2], reads[0].completed_frames)
    ctx = trial.reference_context
    if (trial.expected_reference != artifacts[2]
            or (ctx.source_id, ctx.song_id, ctx.branch, ctx.role, ctx.semantics)
            != (trial.reference.source_id, op.song_id, op.engine, "candidate", op.estimate_role)
            or ctx.semantics_confirmed is not True or not all((ctx.configuration, ctx.model, ctx.checkpoint))
            or any(r.completed_frames != op.frame_count for r in reads)
            or type(trial.lag_frames) is not int or not 0 < trial.lag_frames < min(WINDOW, op.frame_count)):
        raise ValueError("reference scope, configuration, geometry or lag mismatch")
    report = _measure(trial, reads)
    report["configuration"] = asdict(trial.spectrum)
    channels, layout = _channels(trial)
    scope = dict(operation=asdict(op), reference=asdict(artifacts[2]), report_sha256=_digest(report),
                 lag_frames=trial.lag_frames, channels=channels, layout=layout,
                 method="synthetic-exact-lr+direct-xcorr+cross-spectrum:v1")
    key = _digest(scope)
    reasons = {
        gate.Property.IDENTITY: "M1 hashes bound; provider origin declared only",
        gate.Property.SEMANTICS: "branch role matched; synthetic declaration only",
        gate.Property.STRUCTURE: f"M1 full coverage and exact signed operands; L/R: {layout}",
        gate.Property.TIME: "M2 regional envelope scores; inspect exact_samples and peak_lag_frames",
        gate.Property.POLARITY: "exact_inversion per active channel; sign alone is descriptive",
        gate.Property.SCALE: "candidate_to_reference_rms and exact_gain; no gain correction",
        gate.Property.PHASE: "phase_bin and exact_samples; one bin cannot certify full bandwidth",
        gate.Property.PATH: "no operational path accreditation",
        gate.Property.PASSAGE: "no operational passage accreditation",
    }
    violations = set()
    if layout == "SWAPPED":
        violations.add(gate.Property.STRUCTURE)
    for values in channels.values():
        gain = values["exact_gain"]
        if gain is not None and gain < 0:
            violations.update((gate.Property.POLARITY, gate.Property.PHASE))
        if gain is not None and abs(gain) != 1:
            violations.add(gate.Property.SCALE)
        if values["exact_lag_overlap"] and not values["exact_samples"]:
            violations.add(gate.Property.TIME)
    records = tuple(gate.VerifiedEvidence(
        f"{key}:{prop.name}", op, op.steps[0].id, prop,
        gate.Finding.VIOLATION if prop in violations else gate.Finding.UNRESOLVED,
        "synthetic-fixture", scope["method"], f"sha256:{key}", reason,
        (0, op.frame_count), op.channels, gate.EvidenceDomain.SYNTHETIC)
        for prop, reason in reasons.items())
    return report, scope, records
