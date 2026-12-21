import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from alice_sdv_sdi import prueba_b
from alice_sdv_sdi.wav_adapter import _header
from mata.observers import SpectrumConfig
import struct


class PruebaBTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.job = self.root / "job.json"
        self.config = SpectrumConfig(8, 4, 8, "sine")
        self.data = {"song_id": "Fixture", "mix": "mix.wav", "families": {}}
        self._wav("mix.wav", 1.0)

    def _wav(self, name, amplitude, count=19):
        samples = b"".join(struct.pack("<ff", amplitude * (-1)**i, amplitude / 4)
                           for i in range(count))
        (self.root / name).write_bytes(_header(len(samples)) + samples)
        return name

    def _family(self, slug, *, amplitude=0.25):
        spec = {"pass_id": f"pass:{slug}", "provider": "fixture", "model": slug,
                "checkpoint": "fixture", "version": "1", "config_sha256": "a" * 64}
        for index, key in enumerate(("instrumental", "vocals"), 1):
            spec[key] = {"path": self._wav(f"{slug}-{key}.wav", amplitude / index),
                         "slot": key, "semantics_ref": f"fixture:{key}"}
        self.data["families"][slug] = spec
        return spec

    def _prepare(self):
        self.job.write_text(json.dumps(self.data), encoding="utf-8")
        return prueba_b.prepare(self.job, self.config)

    def test_four_families_build_eight_canonical_plans_without_authorizing_or_writing(self):
        slugs = ("bs-roformer-124", "mel-band-roformer", "bs-polarformer", "subroformer")
        for i, slug in enumerate(slugs, 1):
            self._family(slug, amplitude=i / 8)
        routes_a = ("rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d")
        self.data["prueba_a"] = {route: self._wav(f"A-{route}.wav", 0.5) for route in routes_a}
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.glob("*.wav")}
        result = self._prepare()
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertFalse(result["audio_written"])
        self.assertEqual(len(result["sources"]), 13)
        for engine, role, routes in (("SDV", "instrumental", routes_a[:2]), ("SDI", "vocals", routes_a[2:])):
            view = result["branches"][engine]
            self.assertEqual(view["decision"], "ABSTAIN")
            self.assertEqual(view["s01_reference"], routes[0])
            self.assertEqual(tuple(view["prueba_a"]), routes)
            self.assertEqual(tuple(view["candidates"]), slugs)
            for slug, candidate in view["candidates"].items():
                self.assertEqual(candidate["status"], "UNACCREDITED")
                self.assertEqual(candidate["operations"], [{
                    "step": "mix-minus-estimate-v1", "frames": [0, 19], "rate": 44100,
                    "channels": ("L", "R"), "terms": [
                        {"source": "mix", "sign": 1}, {"source": f"{slug}:{role}", "sign": -1}
                    ],
                }])
        source = result["sources"]["mix"]
        self.assertEqual(source["m1"]["sha256"], hashes["mix.wav"])
        self.assertTrue(source["progress"][0]["finalized"])
        self.assertEqual(source["progress"][0]["spectral_frames"], 19)
        rms = {obs["channel"]: obs["value"] for obs in source["observations"] if obs["method"] == "rms"}
        self.assertEqual((rms["L"], rms["R"]), (1.0, 0.25))
        self.assertEqual(hashes, {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in self.root.glob("*.wav")})

    def test_missing_pass_provenance_keeps_observations_but_blocks_plan(self):
        spec = self._family("subroformer")
        del spec["checkpoint"]
        del spec["vocals"]["semantics_ref"]
        result = self._prepare()
        candidates = result["branches"]["SDI"]["candidates"]
        self.assertEqual(candidates["subroformer"]["missing_fields"], ["checkpoint", "vocals.semantics_ref"])
        self.assertNotIn("operations", candidates["subroformer"])
        self.assertEqual(result["sources"]["subroformer:vocals"]["status"], "OK")
        self.assertEqual(candidates["mel-band-roformer"]["status"], "MISSING_INPUT")

    def test_mata_blocks_wrong_frame_count_and_truncation_per_source(self):
        spec = self._family("bs-polarformer")
        spec["instrumental"]["path"] = self._wav("short.wav", 0.4, 18)
        self._family("mel-band-roformer")
        bad = self.root / "mel-band-roformer-instrumental.wav"
        bad.write_bytes(bad.read_bytes()[:-1])
        result = self._prepare()
        sdv = result["branches"]["SDV"]["candidates"]
        sdi = result["branches"]["SDI"]["candidates"]
        self.assertEqual(sdv["bs-polarformer"]["status"], "BLOCKED_MATA")
        self.assertIn("frame count", sdv["bs-polarformer"]["reason"])
        self.assertEqual(sdv["mel-band-roformer"]["status"], "BLOCKED_MATA")
        self.assertNotIn("observations", result["sources"]["mel-band-roformer:instrumental"])
        self.assertEqual(sdi["mel-band-roformer"]["status"], "UNACCREDITED")

    def test_cli_reports_invalid_mix_without_processing_stems(self):
        self.data["mix"] = "missing.wav"
        self.job.write_text(json.dumps(self.data), encoding="utf-8")
        process = subprocess.run([sys.executable, "-m", "alice_sdv_sdi.prueba_b", "--job", str(self.job)],
                                 capture_output=True, text=True, check=False)
        self.assertEqual(process.returncode, 1, process.stderr)
        output = json.loads(process.stdout)
        self.assertEqual(output["status"], "MIX_INVALID")
        self.assertEqual(list(output["sources"]), ["mix"])
        self.assertFalse(output["branches"])

    def test_duplicate_roles_in_json_are_rejected(self):
        self.job.write_text('{"song_id":"Fixture","mix":"mix.wav","families":{},"families":{}}')
        with self.assertRaisesRegex(ValueError, "duplicate input key"):
            prueba_b.prepare(self.job, self.config)


if __name__ == "__main__":
    unittest.main()
