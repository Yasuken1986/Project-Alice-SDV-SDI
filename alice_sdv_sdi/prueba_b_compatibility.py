"""Paired, read-only evidence for Prueba B. Never an operation credential."""
from contextlib import contextmanager
from dataclasses import asdict
import json
import os
from pathlib import Path
import stat

import numpy as np

from mata.streaming import Block, _hash, _reader
from . import prueba_b as b

WINDOW = 4096
UNVERIFIED = dict.fromkeys(("samplewise_compatibility", "acoustic_alignment",
                            "phase_fidelity", "polarity", "scale"), "NOT_VERIFIED")


class GeometryMismatch(ValueError):
    pass


@contextmanager
def _source(source, evidence):
    path = Path(source["path"])
    if not path.is_absolute() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("expected absolute path to a regular file")
    with path.open("rb") as stream:
        original = os.fstat(stream.fileno())
        if not stat.S_ISREG(original.st_mode) or not 0 < original.st_size <= b.MAX_INPUT_BYTES:
            raise ValueError("invalid input file or size")
        if _hash(stream) != evidence["sha256"]:
            raise ValueError("SHA-256 mismatch")
        with _reader(stream, original.st_size, wav_only=False) as (info, read, verify):
            if (info.sample_rate, info.channels, info.frames) != (44100, 2, evidence["frames"]):
                raise GeometryMismatch("decoded geometry differs from reviewed Mix")
            if info.subtype not in b._AUDIO_SUBTYPES or asdict(info) != source["m1"]["info"]:
                raise ValueError("format or metadata differ from M1")
            yield info, read
            verify()
        stream.seek(0)
        if _hash(stream) != evidence["sha256"] or not os.path.samestat(original, path.stat()):
            raise ValueError("source changed during measurement")


def _samples(reader, start, count):
    info, read = reader
    raw = read(count)
    if len(raw) != count * info.frame_bytes:
        raise ValueError("short block")
    block = Block(start // WINDOW, start, count, 44100, raw, info=info)
    if info.container == "FLAC":
        # M1 decodes signed PCM left-aligned in native int32.
        samples = np.frombuffer(raw, dtype=np.int32).reshape(-1, 2) / 2**31
    elif info.subtype in ("FLOAT", "DOUBLE"):
        dtype = "<f4" if info.subtype == "FLOAT" else "<f8"
        samples = np.frombuffer(raw, dtype=dtype).reshape(-1, 2).astype(np.float64)
    else:
        samples = np.array(list(block.frames()), dtype=np.float64)
    if not np.isfinite(samples).all():
        raise ValueError("non-finite samples")
    return samples.T.copy()


class _Channel:
    def __init__(self, lag):
        self.lag = lag
        self.history = np.zeros((2, lag))
        self.products = np.zeros(2 * lag + 1)
        self.energy = np.zeros(2)
        self.low = np.full(2, np.inf)
        self.high = np.full(2, -np.inf)
        self.power = np.zeros((2, WINDOW // 2 + 1))
        self.cross = np.zeros(WINDOW // 2 + 1, dtype=complex)
        self.windows = 0

    def add(self, mix, stem):
        pair = np.stack((mix, stem))
        self.low = np.minimum(self.low, pair.min(axis=1))
        self.high = np.maximum(self.high, pair.max(axis=1))
        self.energy += (pair * pair).sum(axis=1)
        # Count each pair once, when its later sample arrives (including across blocks).
        k = self.lag
        x, y = extended = np.concatenate((self.history, pair), axis=1)
        self.products[k:] += np.correlate(x, stem, "valid")[::-1]
        self.products[:k] += np.correlate(y, mix, "valid")[:-1]
        self.history = extended[:, -k:].copy()
        if len(mix) == WINDOW:
            spectra = np.fft.rfft(pair)
            self.power += abs(spectra) ** 2
            self.cross += spectra[0].conj() * spectra[1]
            self.windows += 1

    def phase(self):
        # Descriptive cross-spectrum at the strongest shared non-DC, non-Nyquist bin.
        if self.windows < 2:
            return None
        shared = abs(self.cross[1:-1])
        if not shared.max() or np.count_nonzero(shared == shared.max()) != 1:
            return None
        i = int(shared.argmax()) + 1
        return {"frequency_hz": i * 44100 / WINDOW, "radians": float(np.angle(self.cross[i])),
                "magnitude_squared_coherence": float(abs(self.cross[i]) ** 2 / self.power[:, i].prod())}

    def result(self, frames):
        result = {"status": "NOT_VERIFIED", **UNVERIFIED, "frames": frames,
                  "spectral_windows": self.windows, "phase_bin": None}
        if np.any(self.low == self.high) or np.any(self.energy <= 0):
            return dict(result, reason="Silent or constant signal; insufficient variation.")
        x, y = np.sqrt(self.energy)
        scores = self.products / (x * y)
        peaks = np.flatnonzero(abs(scores) == abs(scores).max())
        lag = int(peaks[0]) - self.lag if len(peaks) == 1 else None
        zero = float(scores[self.lag])
        result.update(stem_to_mix_rms=float(y / x), zero_lag_correlation=zero,
                      zero_lag_sign=int(np.sign(zero)), phase_bin=self.phase(),
                      second_abs_correlation=float(np.partition(abs(scores), -2)[-2]),
                      peak_lag_frames=lag, peak_correlation=None if lag is None else float(scores[peaks[0]]),
                      peak_at_limit=None if lag is None else abs(lag) == self.lag)
        if lag is None or abs(lag) == self.lag:
            return dict(result, reason="Ambiguous maximum or search boundary.")
        return dict(result, status="COMPATIBILITY_PARTIAL",
                    reason="Peak away from zero." if lag else "Zero-lag peak only; no component reference.")


def _pair(sources, mix, stem, lag):
    if mix["frames"] != stem["frames"]:
        raise GeometryMismatch("unequal frame counts")
    frames = mix["frames"]
    if lag >= frames:
        raise ValueError("lag range exceeds recording")
    if os.path.samefile(sources["mix"]["path"], sources[stem["source"]]["path"]):
        raise ValueError("Mix and stem have the same file identity; check source assignment")
    channels = {name: _Channel(lag) for name in ("L", "R")}
    with (_source(sources["mix"], mix) as left,
          _source(sources[stem["source"]], stem) as right,
          np.errstate(over="raise", invalid="raise", divide="raise")):
        for start in range(0, frames, WINDOW):
            count = min(WINDOW, frames - start)
            for channel, m, s in zip(channels.values(), _samples(left, start, count),
                                     _samples(right, start, count), strict=True):
                channel.add(m, s)
        results = {name: ch.result(frames) for name, ch in channels.items()}
    return results


def _candidate(report, engine, slug, reviewed, mix, lag):
    slot, role = b._ROLES[engine]
    sid = f"{slug}:{slot}"
    original = report["branches"][engine.value]["candidates"][slug]
    if not isinstance(original, dict) or not isinstance(reviewed, dict):
        raise ValueError("invalid candidate record")
    provenance = original.get("provenance")
    row = {"family": b._FAMILIES[slug].value, "role": slot, "source": sid,
           "eligibility": reviewed.get("eligibility"), "provenance": provenance, **UNVERIFIED}
    try:
        if row["eligibility"] != "ELIGIBLE_FOR_REVIEW":
            raise ValueError("not eligible for review")
        if (original.get("source") != sid or reviewed.get("source") != sid
                or original.get("family") != row["family"] or original.get("recipe_id") != "direct"
                or original.get("required_role") != role.value
                or original.get("status") not in ("MISSING_PROVENANCE", "UNACCREDITED")
                or reviewed.get("candidate_status") != original["status"]
                or reviewed.get("provenance") != provenance
                or not b._reviewable_identity(provenance, slot)):
            raise ValueError("candidate identity or provenance mismatch")
        sources = report["sources"]
        evidence = b._level_evidence(sources, sid, "POST_COMPLEMENT")
        if reviewed.get("evidence") != evidence:
            raise ValueError("review and saved MATA evidence differ")
        row.update(evidence=evidence, format=sources[sid]["m1"]["info"])
        channels = _pair(sources, mix, evidence, lag)
    except (ValueError, OSError, EOFError, RuntimeError, FloatingPointError) as exc:
        status = "INCOMPATIBLE" if isinstance(exc, GeometryMismatch) else "NOT_VERIFIED"
        channels = {name: {"status": status, "reason": str(exc), **UNVERIFIED} for name in ("L", "R")}
    else:
        status = ("COMPATIBILITY_PARTIAL" if all(c["status"] == "COMPATIBILITY_PARTIAL"
                                                 for c in channels.values()) else "NOT_VERIFIED")
    return dict(row, status=status, channels=channels)


def compatibility(report_path: Path, review_path: Path, output: Path, lag: int):
    b._check_json_paths(output, report_path, review_path)
    if output.exists():
        raise FileExistsError(output)
    if type(lag) is not int or not 1 <= lag <= WINDOW:
        raise ValueError(f"max lag must be 1..{WINDOW} frames")
    report = b._load_abstaining_report(report_path)
    with review_path.open(encoding="utf-8") as stream:
        review = json.load(stream, object_pairs_hook=b._unique, parse_constant=b._reject_constant)
    mix = b._level_evidence(report["sources"], "mix", "PRE")
    if (not isinstance(review, dict) or review.get("schema") != "alice-prueba-b-technical-review-v1"
            or review.get("input_report") != str(report_path.resolve())
            or review.get("song_id") != report["song_id"] or review.get("mix") != mix
            or review.get("generation_authorized") is not False or review.get("audio_written") is not False
            or any(review.get(k) != report.get(k) for k in UNVERIFIED)):
        raise ValueError("review does not match the abstaining report and Mix")
    result = {"schema": "alice-prueba-b-compatibility-v1", "song_id": report["song_id"],
              "input_review": str(review_path.resolve()), "mix": mix,
              "mix_format": report["sources"]["mix"]["m1"]["info"],
              "max_lag_frames": lag, "spectral_window_frames": WINDOW,
              "generation_authorized": False, "audio_written": False, **UNVERIFIED, "branches": {},
              "limitations": "No isolated component reference for timing, polarity, phase or gain. "
                             "An absent phase bin means insufficient complete windows or no unique shared bin."}
    branches = b._fields(review.get("branches"), ("SDV", "SDI"), (), "branches")
    for engine in b._ROLES:
        branch = branches[engine.value]
        if not isinstance(branch, dict) or branch.get("decision") != "ABSTAIN":
            raise ValueError("expected an abstaining review")
        candidates = b._fields(branch.get("candidates"), b._FAMILIES, (), "candidates")
        result["branches"][engine.value] = {
            "decision": "ABSTAIN",
            "candidates": {slug: _candidate(report, engine, slug, candidates[slug], mix, lag)
                           for slug in b._FAMILIES},
        }
    b._write_json(output, result)
