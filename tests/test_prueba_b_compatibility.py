import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

from alice_sdv_sdi import prueba_b as b
from alice_sdv_sdi import prueba_b_compatibility as compat


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.report, self.review, self.output = (self.root / f"{key}.json"
                                                 for key in ("report", "review", "output"))
        self.mix = np.random.default_rng(10).integers(-1000, 1000, (8203, 2)) / 2048
        self.stem = self.mix * [0.5, -2.0]

    def source(self, sid, data, recorded_frames):
        flac = sid == "mix" and getattr(self, "flac", False)
        path = self.root / (sid + (".flac" if flac else ".wav"))
        sf.write(path, data, 44100, subtype="PCM_24" if flac else "FLOAT")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        info = dict(sample_rate=44100, channels=2, frames=recorded_frames, container="WAV",
                    bits=32, storage_bits=32, numeric_type="float64", subtype="FLOAT",
                    size_bytes=path.stat().st_size)
        if flac:
            info.update(container="FLAC", subtype="PCM_24", bits=24)
        levels, observations = {}, []
        for channel, samples in zip("LR", data.T):
            clean = np.nan_to_num(samples)
            levels[channel] = {"rms": float(np.sqrt(np.mean(clean**2))),
                               "sample_peak": float(abs(clean).max())}
            for method, value in levels[channel].items():
                observations.append(dict(source=str(path), sha256=digest, method=method, version="1",
                                         state="OK", unit="amplitude", channel=channel, value=value,
                                         measured_frames=recorded_frames,
                                         region=dict(name="song", start=0, end=recorded_frames)))
        self.saved["sources"][sid] = dict(
            path=str(path), stage="PRE" if sid == "mix" else "POST_COMPLEMENT", status="OK",
            m1=dict(status="complete", info=info, sample_rate=44100, sha256=digest,
                    expected_frames=recorded_frames, completed_frames=recorded_frames),
            observations=observations)
        return dict(source=sid, sha256=digest, frames=recorded_frames, sample_rate=44100,
                    unit="amplitude", mata_observer_version="1", levels=levels)

    def fixture(self):
        common = dict(song_id="synthetic", audio_written=False, **compat.UNVERIFIED)
        self.saved = dict(common, schema="alice-prueba-b-preflight-v1", status="REVIEW_REQUIRED",
                          sources={}, branches={})
        self.checked = dict(common, schema="alice-prueba-b-technical-review-v1", generation_authorized=False,
                            input_report=str(self.report.resolve()), branches={},
                            mix=self.source("mix", self.mix, len(self.mix)))
        for engine, (slot, role) in b._ROLES.items():
            original, reviewed = {}, {}
            self.saved["branches"][engine.value] = dict(decision="ABSTAIN", candidates=original)
            self.checked["branches"][engine.value] = dict(decision="ABSTAIN", candidates=reviewed)
            for slug, family in b._FAMILIES.items():
                sid = f"{slug}:{slot}"
                provenance = dict(status="PARTIAL", provider="MVSEP", model=family.value, slot=slot,
                                  model_id="mt_189", pass_id=None, semantics_ref=None)
                original[slug] = dict(family=family.value, source=sid, recipe_id="direct",
                                      required_role=role.value, status="MISSING_PROVENANCE",
                                      provenance=provenance)
                row = reviewed[slug] = dict(source=sid, eligibility="BLOCKED", provenance=provenance,
                                            candidate_status="MISSING_PROVENANCE")
                if slug == "subroformer":
                    row.update(eligibility="ELIGIBLE_FOR_REVIEW",
                               evidence=self.source(sid, self.stem, len(self.mix)))
        self.report.write_text(json.dumps(self.saved))
        self.review.write_text(json.dumps(self.checked))

    def measure(self):
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir()}
        with (patch.object(b, "prepare", side_effect=AssertionError),
              patch.object(b, "enrich", side_effect=AssertionError),
              patch.object(b, "evaluate", side_effect=AssertionError),
              patch("mata.observers.analyze", side_effect=AssertionError)):
            self.assertEqual(b.main(["compatibility", "--report", str(self.report), "--review",
                                     str(self.review), "--output", str(self.output), "--max-lag-frames", "16"]), 0)
        self.assertEqual(set(self.root.iterdir()), set(before) | {self.output})
        for p, record in before.items():
            self.assertEqual((p.read_bytes(), p.stat().st_mtime_ns), record)
        result = json.loads(self.output.read_text())
        self.assertFalse(result["audio_written"])
        self.assertFalse(result["generation_authorized"])
        for name, branch in result["branches"].items():
            self.assertEqual(branch["decision"], "ABSTAIN")
            self.assertEqual(branch["candidates"]["bs-polarformer"]["status"], "NOT_VERIFIED")
            item = branch["candidates"]["subroformer"]
            self.assertEqual(item["role"], "instrumental" if name == "SDV" else "vocals")
            self.assertEqual(item["provenance"]["status"], "PARTIAL")
            for key in ("acoustic_alignment", "phase_fidelity", "scale", "polarity", "samplewise_compatibility"):
                self.assertEqual(item[key], "NOT_VERIFIED")
        return result["branches"]["SDV"]["candidates"]["subroformer"]

    def test_aligned_inverted_scaled_channels_and_read_only(self):
        self.fixture()
        result = self.measure()
        self.assertEqual(result["status"], "COMPATIBILITY_PARTIAL")
        for key, gain in zip("LR", [0.5, -2]):
            channel = result["channels"][key]
            self.assertEqual(channel["peak_lag_frames"], 0)
            self.assertAlmostEqual(channel["stem_to_mix_rms"], abs(gain))
            self.assertAlmostEqual(channel["zero_lag_correlation"], np.sign(gain))
            self.assertAlmostEqual(abs(channel["phase_bin"]["radians"]), 0 if gain > 0 else np.pi)
            self.assertAlmostEqual(channel["phase_bin"]["magnitude_squared_coherence"], 1)
        with self.assertRaises(FileExistsError):
            compat.compatibility(self.report, self.review, self.output, 16)

    def test_signed_delays_across_blocks_and_tail(self):
        self.stem[:] = 0
        self.stem[7:, 0] = self.mix[:-7, 0]
        self.stem[:-4, 1] = -self.mix[4:, 1]
        self.fixture()
        result = self.measure()
        for i, lag in enumerate((7, -4)):
            channel = result["channels"]["LR"[i]]
            self.assertEqual(channel["peak_lag_frames"], lag)
            x, y = self.mix[:, i], self.stem[:, i]
            expected = np.correlate(y, x, "full")[len(x)-1+lag] / (np.linalg.norm(x)*np.linalg.norm(y))
            self.assertAlmostEqual(channel["peak_correlation"], expected, places=12)

    def test_silent_channel_is_not_evidence(self):
        self.stem[:, 1] = 0
        self.fixture()
        row = self.measure()
        self.assertEqual(row["status"], "NOT_VERIFIED")
        self.assertEqual(row["channels"]["L"]["status"], "COMPATIBILITY_PARTIAL")
        self.assertIsNone(row["channels"]["R"]["phase_bin"])

    def test_bad_geometry(self):
        self.stem = self.stem[:-1]
        self.fixture()
        self.assertEqual(self.measure()["status"], "INCOMPATIBLE")

    def test_nonfinite_tail_discards_all_results(self):
        self.stem[-1, 1] = np.nan
        self.fixture()
        self.assertIn("non-finite", self.measure()["channels"]["L"]["reason"])

    def test_hash_mismatch(self):
        self.fixture()
        (self.root / "subroformer:instrumental.wav").write_bytes(b"changed")
        self.assertIn("SHA-256", self.measure()["channels"]["R"]["reason"])

    def test_wrong_mix_report_rejected_before_reading(self):
        self.fixture()
        self.checked["mix"]["sha256"] = "0" * 64
        self.review.write_text(json.dumps(self.checked))
        with patch.object(compat, "_reader", side_effect=AssertionError), self.assertRaises(ValueError):
            compat.compatibility(self.report, self.review, self.output, 16)
        self.assertFalse(self.output.exists())

    def test_flac_mix_and_float_stem(self):
        self.flac = True
        self.fixture()
        row = self.measure()
        self.assertEqual(row["status"], "COMPATIBILITY_PARTIAL")
        self.assertEqual(row["channels"]["L"]["peak_lag_frames"], 0)
        self.assertAlmostEqual(row["channels"]["R"]["zero_lag_correlation"], -1)

    def test_peak_at_search_limit(self):
        self.stem[16:, 0] = self.mix[:-16, 0]
        self.stem[:16, 0] = 0
        self.fixture()
        row = self.measure()
        self.assertTrue(row["channels"]["L"]["peak_at_limit"])
        self.assertEqual(row["status"], "NOT_VERIFIED")
