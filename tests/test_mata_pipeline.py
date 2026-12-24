from dataclasses import replace
from hashlib import sha256
import json
import unittest

import numpy as np

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.mata_evidence import Trial
from alice_sdv_sdi.prueba_b_adjudication import diagnose_synthetic
from mata.comparisons import SourceContext
from mata.observers import Band, Region, SpectrumConfig
from mata.streaming import SyntheticStereo


def artifact(signal):
    return gate.Artifact(signal.source_id, sha256(signal.data).hexdigest(), str(signal))


def fixture(branch="SDV", name="one", transform=lambda x: x):
    rng = np.random.default_rng(42)
    mix = SyntheticStereo("mix", rng.normal(size=(8201, 2)).astype("<f4").tobytes())
    data = np.frombuffer(mix.data, "<f4").reshape(-1, 2)
    ref = SyntheticStereo("ref-" + branch, (data * .5).tobytes())
    samples = np.frombuffer(ref.data, "<f4").reshape(-1, 2)
    stem = SyntheticStereo(name, transform(samples).astype("<f4").tobytes())
    role, slot = ("instrumental", "instrumental") if branch == "SDV" else ("vocal", "vocals")
    cfg = gate.Configuration("fixture", "BS-Roformer", "synthetic", "fixture", "1",
                             "a"*64, "1", slot)
    step = gate.Step("subtract", (gate.Operand(artifact(mix), 1), gate.Operand(artifact(stem), -1)))
    op = gate.Operation("song", "run", name, name, branch, role, "engines:v1:direct",
                        "synthetic", cfg, artifact(mix), artifact(mix), (step,), len(data), 44100)
    ctx = SourceContext(ref.source_id, "song", "candidate", role, True, branch,
                        "known component", "fixture", "1")
    return Trial(op, mix, stem, ref, ctx, artifact(ref), SpectrumConfig(128, 64, 128, "sine",
                 (Band("low", 0, 4000),)), (Region("excerpt", 31, 511),), 32, 2, 12)


def single(trial):
    return diagnose_synthetic([trial])["branches"]["SDV"]["candidates"]["one"]


class Pipeline(unittest.TestCase):
    def test_both_branches_and_trace(self):
        out = diagnose_synthetic([fixture(), fixture("SDI", "two")])
        json.dumps(out, allow_nan=False)
        self.assertFalse(out["generation_authorized"])
        for branch, name in (("SDV", "one"), ("SDI", "two")):
            row = out["branches"][branch]["candidates"][name]
            report = row["mata"]
            src = report["sources"][name]
            self.assertEqual(src["context"]["branch"], branch)
            self.assertEqual(src["read"]["completed_frames"], 8201)
            self.assertEqual(src["temporal"]["status"], "insufficient")
            self.assertEqual({x["best_lag_frames"] for x in src["temporal"]["regions"]}, {0})
            self.assertTrue(any(d["region"] == "excerpt" and d["method"] == "band_power"
                                for d in report["descriptive_pairs"].values()))
            self.assertEqual({x["state"] for x in report["comparisons"].values()}, {"ABSTAINED"})
            self.assertEqual(row["s06"]["status"], "ABSTENTION")
            self.assertEqual(len(row["s06"]["ignored_evidence"]), len(gate.Property))
            self.assertEqual(row["s06"]["evidence"], ())
            for record in row["evidence"]:
                self.assertEqual(record["operation"], row["s06"]["operation"])
                self.assertEqual(record["id"], row["trace"][record["property"]])
        self.assertNotEqual(out["branches"]["SDV"]["candidates"]["one"]["trace"],
                            out["branches"]["SDI"]["candidates"]["two"]["trace"])

    def test_inversion_scale_and_phase(self):
        row = single(fixture(transform=lambda x: x * [-1, 2]))
        left, right = row["verification"]["channels"].values()
        self.assertEqual(row["synthetic_s06"]["status"], "INCOMPATIBLE")
        pairs = row["mata"]["descriptive_pairs"].values()
        rms = next(d for d in pairs if d["method"] == "rms" and d["channel"] == "R"
                   and d["region"] == "song")
        self.assertAlmostEqual(rms["descriptor_delta"], rms["reference"])
        self.assertEqual(left["polarity_sign"], -1)
        self.assertEqual(right["exact_gain"], 2)
        self.assertTrue(left["exact_inversion"])
        self.assertEqual(left["peak_lag_frames"], 0)
        self.assertAlmostEqual(abs(left["phase_bin"]["radians"]), np.pi)
        self.assertAlmostEqual(right["candidate_to_reference_rms"], 2)
        self.assertFalse(right["exact_samples"])
        self.assertEqual(row["s06"]["status"], "ABSTENTION")

    def test_delay_and_swap(self):
        row = single(fixture(transform=lambda x: np.roll(x, 3, axis=0)))
        self.assertEqual(row["verification"]["channels"]["R"]["peak_lag_frames"], 3)
        self.assertTrue(row["verification"]["channels"]["R"]["exact_lag_overlap"])
        swapped = single(fixture(transform=lambda x: x[:, ::-1]))
        self.assertEqual(swapped["verification"]["layout"], "SWAPPED")

    def test_silence(self):
        row = single(fixture(transform=np.zeros_like))
        self.assertEqual(row["verification"]["channels"]["L"]["status"], "NOT_VERIFIED")
        self.assertEqual(row["decision"], "ABSTAIN")

    def test_invalid_input_isolated(self):
        bad = fixture(transform=lambda x: x * np.nan)
        rows = diagnose_synthetic([bad, fixture(name="ok")])["branches"]["SDV"]["candidates"]
        self.assertIn("non-finite", rows["one"]["reason"])
        self.assertFalse(rows["one"]["evidence"])
        self.assertIn("mata", rows["ok"])

    def test_wrong_scope_or_contradiction(self):
        t = fixture()
        step = t.operation.steps[0]
        wrong = replace(step, operands=(step.operands[0], replace(step.operands[1], sign=1)))
        for bad in (replace(t, operation=replace(t.operation, steps=(wrong,))),
                    replace(t, reference_context=replace(t.reference_context, branch="SDI")),
                    replace(t, stem=fixture(transform=lambda x: -x).stem),
                    replace(t, regions=(Region("outside", 0, 9000),))):
            row = single(bad)
            self.assertFalse(row["evidence"])
            self.assertEqual(row["s06"]["status"], "ABSTENTION")
        with self.assertRaises(ValueError):
            diagnose_synthetic([t, t])

    def test_missing_provenance_and_wrong_reference(self):
        trial = fixture()
        for bad in (replace(trial, expected_reference=artifact(trial.mix)),
                    replace(trial, operation=replace(trial.operation, provider_pass_id="")),
                    replace(trial, reference_context=replace(trial.reference_context, song_id="other"))):
            row = single(bad)
            self.assertEqual(row["s06"]["status"], "ABSTENTION")
            self.assertFalse(row["evidence"])

    def test_reproducible_record_links(self):
        row = single(fixture())
        def digest(data):
            return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest(row["mata"]), row["verification"]["report_sha256"])
        for criterion in row["synthetic_s06"]["criteria"]:
            record_id = row["trace"][criterion["property"]]
            self.assertEqual(criterion["evidence_ids"], (record_id,))
            self.assertEqual(record_id.split(":")[0], digest(row["verification"]))
