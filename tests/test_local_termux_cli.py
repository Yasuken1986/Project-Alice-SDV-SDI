import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from alice_sdv_sdi import termux_cli
from alice_sdv_sdi.wav_adapter import _header
from mata.streaming import read_audio


class LocalCLI(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = self.root / "output"
        self.output.mkdir(mode=0o700)
        self.song = self.root / "CodeRabbit_Audios"
        self.song.mkdir()
        self.job = self.song / "job.json"
        self.frames = 4099
        self.pairs = {"mix": (8, -10), "rr_b": (2, -3), "rr_a": (4, -6),
                      "rr_d": (1, -2), "k_e": (3, -8), "k_c": (2, -1), "k_d": (4, -6)}
        self.paths = {sid: self.song / f"{sid} original.wav" for sid in self.pairs}
        for sid, (left, right) in self.pairs.items():
            self.write(sid, left, right)
        self.job.write_text(json.dumps({sid: p.name for sid, p in self.paths.items()}))

    def write(self, sid, left, right, frames=None):
        if frames is None:
            frames = self.frames
        body = struct.pack("<ff", left, right) * frames
        self.paths[sid].write_bytes(_header(len(body)) + body)

    def invoke(self, mode, *options, site_packages=False):
        return subprocess.run(
            [sys.executable, *([] if site_packages else ["-S"]), "-m", "alice_sdv_sdi.termux_cli", mode,
             "--job", str(self.job), "--output", str(self.output), *options],
            capture_output=True, text=True, timeout=20,
        )

    def test_prepare_and_check_without_third_party_packages(self):
        for mode in ("prepare", "check"):
            with self.subTest(mode=mode):
                result = self.invoke(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["phase_fidelity"], "NOT_VERIFIED")
                self.assertEqual(report["acoustic_alignment"], "NOT_VERIFIED")
                self.assertEqual(report["inputs"]["mix"]["sha256"],
                                 hashlib.sha256(self.paths["mix"].read_bytes()).hexdigest())
                self.assertEqual(set(report["routes"]), {"rr-b", "rr-a-minus-d", "k-e", "k-c-plus-d"})
        self.assertFalse(list(self.output.iterdir()))

    def test_run_four_formulas_and_no_overwrite(self):
        before = {sid: path.read_bytes() for sid, path in self.paths.items()}
        result = self.invoke("run")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = {"SDV_rr-b.wav": (6, -7), "SDV_rr-a-minus-d.wav": (5, -6),
                    "SDI_k-e.wav": (5, -2), "SDI_k-c-plus-d.wav": (2, -3)}
        self.assertEqual({p.name for p in self.output.iterdir()}, expected.keys())
        for name, pair in expected.items():
            blocks = []
            observed = read_audio(self.output / name, lambda block: blocks.extend(block.frames()))
            self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                              observed.info.channels, observed.info.frames), ("FLOAT", 44100, 2, self.frames))
            self.assertEqual(blocks, [pair] * self.frames)
        outputs = {p.name: p.read_bytes() for p in self.output.iterdir()}
        result = self.invoke("run")
        self.assertEqual(result.returncode, 1)
        self.assertIn("output already exists", result.stderr)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, outputs)
        self.assertEqual({sid: path.read_bytes() for sid, path in self.paths.items()}, before)

    def test_each_recipe_runs_with_only_its_operands(self):
        cases = (
            ("rr-b", ("rr_b",), "SDV", (6, -7)),
            ("rr-a-minus-d", ("rr_a", "rr_d"), "SDV", (5, -6)),
            ("k-e", ("k_e",), "SDI", (5, -2)),
            ("k-c-plus-d", ("k_c", "k_d"), "SDI", (2, -3)),
        )
        for route, stems, branch, expected in cases:
            with self.subTest(route=route):
                sources = ("mix", *stems)
                self.job.write_text(json.dumps({sid: self.paths[sid].name for sid in sources}))
                before = set(self.output.iterdir())
                result = self.invoke("run", "--route", route)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout.splitlines()[0])
                self.assertEqual(set(report["routes"]), {route})
                self.assertEqual(set(report["inputs"]), set(sources))
                target = self.output / f"{branch}_{route}.wav"
                self.assertEqual(set(self.output.iterdir()) - before, {target})
                frames = []
                observed = read_audio(target, lambda block: frames.extend(block.frames()))
                self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                                  observed.info.channels), ("FLOAT", 44100, 2))
                self.assertEqual(frames, [expected] * self.frames)

    def test_shared_job_ignores_unselected_inputs_and_outputs(self):
        self.paths["rr_a"].unlink()
        self.paths["k_c"].unlink()
        self.write("k_e", float("nan"), -8)
        first = self.invoke("run", "--route", "rr-b")
        self.assertEqual(first.returncode, 0, first.stderr)
        sdv = self.output / "SDV_rr-b.wav"
        prior = sdv.read_bytes()
        self.write("k_e", 3, -8)
        self.paths["rr_b"].unlink()
        second = self.invoke("run", "--route", "k-e")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(sdv.read_bytes(), prior)
        self.assertEqual({p.name for p in self.output.iterdir()}, {"SDV_rr-b.wav", "SDI_k-e.wav"})

    def test_missing_operand_and_multiple_selections_do_not_fall_back(self):
        self.job.write_text(json.dumps({sid: self.paths[sid].name for sid in ("mix", "rr_b", "k_e", "k_c")}))
        missing = self.invoke("run", "--route", "k-c-plus-d")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("k-c-plus-d: missing required inputs: k_d", missing.stderr)
        multiple = self.invoke("run", "--route", "rr-b", "--route", "k-e")
        self.assertEqual(multiple.returncode, 2)
        self.assertFalse(list(self.output.iterdir()))

    core4 = ("mt_171", "mt_4", "mt_163", "mt_189")

    def _consensus_job(self):
        job = {sid: self.paths[sid].name for sid in ("mix", "rr_b", "k_e")}
        job["consensus"] = {}
        for branch, role, base_numerator, numerators, pairs in (
            ("SDV", "instrumental-full", 4, (1, 1, 1, 1), ((6, 1), (4, -5), (8, 3), (2, -7))),
            ("SDI", "vocals-full", 3, (2, 1, 1, 1), ((1, -2), (3, -4), (-1, 2), (5, -6))),
        ):
            guides = {}
            for model, numerator, pair in zip(self.core4, numerators, pairs, strict=True):
                sid = f"{branch}-{model}"
                self.paths[sid] = self.song / f"{sid}.wav"
                self.write(sid, *pair)
                guides[model] = {"numerator": numerator, "path": self.paths[sid].name, "role": role}
            job["consensus"][branch] = {"base_numerator": base_numerator, "denominator": 8, "guides": guides}
        return job

    def test_experimental_consensus_uses_only_selected_branch_and_preserves_lr(self):
        job = self._consensus_job()
        with self.paths["mix"].open("r+b") as mix:
            mix.seek(len(_header(self.frames * 8)))
            mix.write(struct.pack("<ff", -8, 10))
        paths = {p: p.read_bytes() for p in self.paths.values()}
        # Neither invocation has a usable configuration for the other branch.
        full = job["consensus"]
        for branch, recipe, base, expected in (
            ("SDV", "sdv-consensus", "rr_b", (4.5, -7.5)),
            ("SDI", "sdi-consensus", "k_e", (5.75, -5.5)),
        ):
            with self.subTest(branch=branch):
                selected = {"mix": job["mix"], base: job[base], "consensus": {branch: full[branch]}}
                self.job.write_text(json.dumps(selected))
                explicit = ("--method", "weighted_mean") if branch == "SDI" else ()
                result = self.invoke("run", "--route", recipe, *explicit)
                self.assertEqual(result.returncode, 0, result.stderr)
                report, published = map(json.loads, result.stdout.splitlines())
                self.assertEqual(report["domain"], "EXPERIMENTAL_LOCAL")
                self.assertEqual(report["acoustic_compatibility"], "NOT_VERIFIED")
                self.assertEqual(report["consensus_method"], "weighted_mean")
                ids = [f"guide:{model}" for model in sorted(self.core4)]
                self.assertEqual(set(report["inputs"]), {"mix", base, *ids})
                self.assertEqual([term["source"]["id"] for term in report["routes"][recipe]["steps"][0]["operands"]],
                                 [base, *ids])
                self.assertEqual(published["domain"], "EXPERIMENTAL_LOCAL")
                dest = Path(published["wav"])
                self.assertEqual((dest.parent.parent, dest.name), (self.song / "Prueba_B", f"{branch}.wav"))
                samples = []
                observed = read_audio(dest, lambda block: samples.extend(block.frames()))
                self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                                  observed.info.channels, observed.info.frames), ("FLOAT", 44100, 2, self.frames))
                self.assertEqual(samples, [(expected[0] - 16, expected[1] + 20)]
                                 + [expected] * (self.frames - 1))
                self.assertEqual(observed.sha256, published["sha256"])
                rerun = self.invoke("run", "--route", recipe)
                self.assertEqual(rerun.returncode, 0, rerun.stderr)
                self.assertNotEqual(Path(json.loads(rerun.stdout.splitlines()[-1])["wav"]), dest)
                self.assertTrue(dest.is_file())
        self.assertEqual({p: p.read_bytes() for p in self.paths.values()}, paths)

    def test_robust_consensus_runs_each_branch_and_matches_known_stereo_subtraction(self):
        for branch, route, base, center, direction, expected in (
            ("SDV", "sdv-consensus", "rr_b", (3, -2), (2, -4), {"median": (5, -8), "huber": (4.5, -7)}),
            ("SDI", "sdi-consensus", "k_e", (1, -3), (-2, 4), {"median": (7, -7), "huber": (7.5, -8)}),
        ):
            job = self._consensus_job()
            for sid, position in zip((base, *(f"{branch}-{model}" for model in self.core4)),
                                     (-2, -0.25, 0, 1, 10), strict=True):
                self.write(sid, *(c + position * d for c, d in zip(center, direction, strict=True)))
            spec = job["consensus"][branch]
            job = {"mix": job["mix"], base: job[base], "consensus": {branch: spec}}
            before = {p: p.read_bytes() for p in self.paths.values()}
            for method, pair in expected.items():
                with self.subTest(branch=branch, method=method):
                    if method == "huber":
                        # Median uses the same job as weighted_mean; Huber uses paths and roles alone.
                        job["consensus"][branch] = {"guides": {
                            model: {key: guide[key] for key in ("path", "role")}
                            for model, guide in spec["guides"].items()}}
                    self.job.write_text(json.dumps(job))
                    result = self.invoke("run", "--route", route, "--method", method, site_packages=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    report, publication = map(json.loads, result.stdout.splitlines())
                    self.assertEqual(report["consensus_method"], method)
                    self.assertEqual(report["domain"], "EXPERIMENTAL_LOCAL")
                    self.assertEqual(set(report["inputs"]), {"mix", base, *(f"guide:{m}" for m in self.core4)})
                    dest = Path(publication["wav"])
                    self.assertEqual((dest.parent.parent, dest.name), (self.song / "Prueba_B", f"{branch}.wav"))
                    self.assertIn(method, dest.parent.name)
                    samples = []
                    observed = read_audio(dest, lambda block: samples.extend(block.frames()))
                    self.assertEqual((observed.info.subtype, observed.info.sample_rate,
                                      observed.info.channels, observed.info.frames), ("FLOAT", 44100, 2, self.frames))
                    self.assertEqual(samples, [pair] * self.frames)
            self.assertEqual({p: p.read_bytes() for p in self.paths.values()}, before)

    def test_robust_methods_inherit_core4_and_reject_invalid_dispatch(self):
        job = self._consensus_job()
        del job["consensus"]["SDV"]["guides"]["mt_189"]
        self.job.write_text(json.dumps(job))
        for method in ("median", "huber"):
            with self.subTest(method=method):
                result = self.invoke("run", "--route", "sdv-consensus", "--method", method, site_packages=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn("missing=['mt_189']", result.stderr)
        result = self.invoke("run", "--route", "rr-b", "--method", "median")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--method requires", result.stderr)
        self.assertFalse(list(self.output.iterdir()))

    def test_experimental_consensus_rejects_missing_guide_but_base_is_available(self):
        job = self._consensus_job()
        self.paths["SDV-mt_171"].unlink()
        self.job.write_text(json.dumps(job))
        missing = self.invoke("run", "--route", "sdv-consensus")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("SDV-mt_171.wav", missing.stderr)
        self.assertFalse(list(self.output.iterdir()))
        base = self.invoke("run", "--route", "rr-b")
        self.assertEqual(base.returncode, 0, base.stderr)
        self.assertEqual({p.name for p in self.output.iterdir()}, {"SDV_rr-b.wav"})

    def test_each_branch_rejects_any_missing_core4_guide_or_base(self):
        for branch, route, base in (("SDV", "sdv-consensus", "rr_b"), ("SDI", "sdi-consensus", "k_e")):
            for missing in (*self.core4, base):
                with self.subTest(branch=branch, missing=missing):
                    job = self._consensus_job()
                    if missing == base:
                        del job[base]
                    else:
                        del job["consensus"][branch]["guides"][missing]
                    self.job.write_text(json.dumps(job))
                    result = self.invoke("run", "--route", route)
                    self.assertEqual(result.returncode, 1)
                    diagnostic = (f"missing required inputs: {base}" if missing == base
                                  else f"missing=['{missing}']")
                    self.assertIn(diagnostic, result.stderr)
                    self.assertFalse(list(self.output.iterdir()))

    def test_experimental_consensus_rejects_crossed_roles_invalid_weights_and_other_models(self):
        cases = ("role", "sum", "base-zero", "base-negative", "guide-zero",
                 "guide-negative", "replacement", "extra")
        for branch, route in (("SDV", "sdv-consensus"), ("SDI", "sdi-consensus")):
            for change in cases:
                with self.subTest(branch=branch, change=change):
                    job = self._consensus_job()
                    spec = job["consensus"][branch]
                    guide = spec["guides"]["mt_4"]
                    if change == "role":
                        guide["role"] = "vocals-full" if branch == "SDV" else "instrumental-full"
                        diagnostic = f"{branch}/mt_4: expected role"
                    elif change == "sum":
                        spec["denominator"] = 9
                        diagnostic = "numerators must sum exactly to the denominator"
                    elif change.startswith("base-"):
                        spec["base_numerator"] = 0 if change == "base-zero" else -1
                        spec["denominator"] = spec["base_numerator"] + sum(
                            term["numerator"] for term in spec["guides"].values())
                        diagnostic = "invalid common denominator, base numerator or auxiliary terms"
                    elif change.startswith("guide-"):
                        guide["numerator"] = 0 if change == "guide-zero" else -1
                        spec["denominator"] = spec["base_numerator"] + sum(
                            term["numerator"] for term in spec["guides"].values())
                        diagnostic = f"{branch}/mt_4: numerator must be a positive integer"
                    else:
                        spec["guides"]["mt_81"] = guide.copy()
                        if change == "replacement":
                            del spec["guides"]["mt_4"]
                        diagnostic = "unexpected=['mt_81']"
                    self.job.write_text(json.dumps(job))
                    result = self.invoke("run", "--route", route)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertFalse(list(self.output.iterdir()))

    def test_flac_mix_preserves_stereo_arithmetic(self):
        import soundfile

        soundfile.write(self.paths["mix"], [(0.25, -0.5)] * self.frames,
                        44100, format="FLAC", subtype="PCM_16")
        completed = subprocess.run(
            [sys.executable, "-m", "alice_sdv_sdi.termux_cli", "run",
             "--job", str(self.job), "--output", str(self.output)],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        with soundfile.SoundFile(self.output / "SDV_rr-b.wav") as audio:
            self.assertEqual(tuple(audio.read(1)[0]), (-1.75, 2.5))

    def test_mismatched_length_and_nonfinite_or_truncated_input(self):
        for issue in ("length", "nonfinite", "truncated"):
            with self.subTest(issue=issue):
                self.write("k_d", float("nan") if issue == "nonfinite" else 4, -6,
                           frames=8 if issue == "length" else self.frames)
                if issue == "truncated":
                    p = self.paths["k_d"]
                    p.write_bytes(p.read_bytes()[:-1])
                result = self.invoke("run")
                self.assertEqual(result.returncode, 1)
                self.assertFalse(list(self.output.iterdir()))

    def test_changed_source_is_rejected_and_temporaries_removed(self):
        original = termux_cli._prepare

        def changed(job, route):
            plan = original(job, route)
            self.write("rr_b", 1, -1)
            return plan

        with patch.object(termux_cli, "_prepare", changed), patch("builtins.print"):
            result = termux_cli.main(["run", "--job", str(self.job), "--output", str(self.output)])
        self.assertEqual(result, 1)
        self.assertFalse(list(self.output.iterdir()))

    def test_write_failure_cleans_unpublished_output(self):
        with patch("alice_sdv_sdi.route_integration._WavStaging.write",
                   side_effect=OSError("forced write failure")), patch("builtins.print"):
            result = termux_cli.main(["run", "--job", str(self.job), "--output", str(self.output)])
        self.assertEqual(result, 1)
        self.assertFalse(list(self.output.iterdir()))
