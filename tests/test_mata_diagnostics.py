"""Synthetic fixtures; hypothetical VERIFIED is a contract simulation only."""
from dataclasses import replace
import json
import unittest

from mata.comparisons import Comparison, ComparisonState, Input, SourceContext
from mata.correspondence import Calibration, Correspondence, Provenance, Scope, TemporalEvidence, RegionEvidence, ZeroLagEvidence
from mata.diagnostics import Origin, SourceEvidence, build_report, render_json, render_markdown
from mata.observers import Analysis, Observation, Progress, Region, State
from mata.streaming import AudioInfo, Result, Status


def example():
    song = Region("song", 0, 24)
    info = AudioInfo("WAV", "FLOAT", 32, 44100, 2, 24, 236, 32)
    progress = (Progress(song, 24, 24, 3, True),)

    def source(context, path, value, sha):
        read = Result(Status.COMPLETE, 24, 24, 3, sample_rate=44100, info=info, sha256=sha * 64)
        obs = Observation(path, read.sha256, "rms", "1", "L", song, 24, value, "amplitude", State.OK)
        return SourceEvidence(context, path, read, Analysis(path, State.OK, read, (obs,), progress))

    mix = source(SourceContext("mix", "song-01", "mix", "mixture", True), "synthetic-mix.wav", .5, "a")
    candidate = source(SourceContext("candidate", "song-01", "candidate", "vocal", True,
                                     "SDV", "fixture", "fixture", "fixture"),
                       "synthetic-candidate.wav", .25, "b")
    # M2 cannot issue this operational state at the base commit. The fixture
    # exercises the report contract only; Origin identifies that fact.
    temporal = TemporalEvidence(Correspondence.VERIFIED, "contract simulation", mix.path, candidate.path,
                                replace(mix.read, completed_blocks=1), candidate.read, 1, 3,
                                Calibration(.99, .1, Provenance.INDEPENDENT_REFERENCE, Scope.REAL_OUTPUT,
                                            "c" * 64),
                                regions=tuple(RegionEvidence(ch, a, b, 6, (0., 0., 0., 1., 0., 0., 0.),
                                                             0, 1., True)
                                              for a, b in ((3, 9), (9, 15), (15, 21)) for ch in ("L", "R")),
                                guards=tuple(ZeroLagEvidence(a, b, 3, (False, False), (True, True),
                                                             (1., 1.), True)
                                             for a, b in ((0, 3), (21, 24))))
    candidate = replace(candidate, temporal=temporal)
    comparison = Comparison(ComparisonState.COMPARABLE, "contract simulation",
                            Input(mix.context, mix.analysis, mix.analysis.observations[0]),
                            Input(candidate.context, candidate.analysis, candidate.analysis.observations[0],
                                  temporal),
                            "right_minus_left", -.25, .5)
    return (mix, candidate), {"rms-L": comparison}


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.sources, self.comparisons = example()

    def report(self, sources=None, comparisons=None, *, origin=Origin.CONTRACT_SIMULATION):
        return build_report("run-01", "song-01", origin,
                            self.sources if sources is None else sources,
                            self.comparisons if comparisons is None else comparisons)

    def test_valid_report_and_trace(self):
        report = self.report()
        self.assertEqual(report["diagnosis"], "complete")
        self.assertEqual(report["origin"], "contract_simulation")
        result = report["comparisons"]["rms-L"]
        self.assertEqual((result["state"], result["delta"], result["ratio"]), ("COMPARABLE", -.25, .5))
        self.assertEqual(result["right"], {"source_id": "candidate", "observation_index": 0})
        source = report["sources"]["candidate"]
        self.assertEqual(source["analysis"]["observations"][0]["sha256"], "b" * 64)
        self.assertEqual(source["context"]["checkpoint"], "fixture")
        self.assertEqual(source["temporal_reference_source_id"], "mix")

    def test_states_are_not_promoted(self):
        for state, expected in ((ComparisonState.ABSTAINED, "incomplete"),
                                (ComparisonState.NO_COMPARABLE, "incomplete"),
                                (ComparisonState.FAILED, "failed")):
            with self.subTest(state=state):
                item = replace(self.comparisons["rms-L"], state=state, delta=None, ratio=None)
                report = self.report(comparisons={"rms-L": item})
                self.assertEqual(report["diagnosis"], expected)
                self.assertEqual(report["comparisons"]["rms-L"]["state"], state.value)

    def test_failed_and_partial_read(self):
        for state, expected in ((Status.INCOMPLETE, "incomplete"), (Status.FAILED, "failed")):
            src = self.sources[0]
            read = replace(src.read, status=state, completed_frames=5)
            report = self.report((replace(src, read=read, analysis=None),), {})
            self.assertEqual(report["diagnosis"], expected)
            self.assertEqual(report["sources"]["mix"]["read"]["completed_frames"], 5)

    def test_missing_records_and_optional_fields(self):
        report = self.report((), {"pending": None}, origin=Origin.UNKNOWN)
        self.assertEqual(report["diagnosis"], "incomplete")
        self.assertIsNone(report["comparisons"]["pending"])
        self.assertIn("unknown", {f["level"] for f in report["findings"]})
        report = self.report((replace(self.sources[0], read=None, analysis=None),), {})
        self.assertIsNone(report["sources"]["mix"]["read"])
        self.assertIsNone(report["sources"]["mix"]["context"]["checkpoint"])

    def test_incomplete_observer_coverage(self):
        src = self.sources[0]
        a = replace(src.analysis, progress=(replace(src.analysis.progress[0], spectral_frames=23),))
        report = self.report((replace(src, analysis=a),), {})
        self.assertTrue(any(f["evidence"].endswith("/progress") for f in report["findings"]))
        self.assertEqual(report["diagnosis"], "incomplete")

    def test_inconsistent_structures(self):
        c = self.comparisons["rms-L"]
        for sources, comparisons in ((self.sources * 2, self.comparisons),
                                      (self.sources[:1], self.comparisons),
                                      (self.sources, {"bad": replace(c, delta=float("nan"))}),
                                      (self.sources, {"bad": replace(c, state=ComparisonState.FAILED)}),
                                      (self.sources, {"bad": replace(c, right=replace(c.right,
                                           observation=replace(c.right.observation, value=99)))})):
            with self.subTest(case=next(iter(comparisons))):
                with self.assertRaises(ValueError):
                    self.report(sources, comparisons)

    def test_comparable_with_temporal_gap_is_rejected(self):
        mix, src = self.sources
        c = self.comparisons["rms-L"]
        for t in (replace(src.temporal, guards=src.temporal.guards[1:]),
                  replace(src.temporal, regions=tuple(r for r in src.temporal.regions if r.channel == "L"))):
            with self.subTest(evidence=t):
                with self.assertRaisesRegex(ValueError, "temporal coverage"):
                    self.report((mix, replace(src, temporal=t)),
                                {"rms-L": replace(c, right=replace(c.right, temporal=t))})

    def test_determinism_and_renderers_use_same_report(self):
        a = self.report()
        b = self.report(tuple(reversed(self.sources)))
        self.assertEqual(render_json(a), render_json(b))
        self.assertEqual(render_markdown(a), render_markdown(b))
        self.assertEqual(json.loads(render_json(a)), a)
        md = render_markdown(a)
        for value in ("complete", "COMPARABLE", "candidate[0]", "-0.25", "contract_simulation"):
            self.assertIn(value, md)
        for label in ("winner", "ranking", "score", "cause"):
            self.assertNotIn(label, a)
        self.assertEqual(self.comparisons["rms-L"].delta, -.25)

    def test_observed_synthetic_correspondence_is_not_promoted(self):
        mix, src = self.sources
        t = replace(src.temporal, status=Correspondence.INSUFFICIENT, synthetic_outcome=Correspondence.VERIFIED)
        src = replace(src, temporal=t)
        c = replace(self.comparisons["rms-L"], state=ComparisonState.ABSTAINED,
                    delta=None, ratio=None, right=replace(self.comparisons["rms-L"].right, temporal=t))
        report = self.report((mix, src), {"rms-L": c}, origin=Origin.SYNTHETIC)
        self.assertEqual(report["diagnosis"], "incomplete")
        self.assertEqual(report["sources"]["candidate"]["temporal"]["status"], "insufficient")
        self.assertEqual(report["sources"]["candidate"]["temporal"]["synthetic_outcome"], "verified")
