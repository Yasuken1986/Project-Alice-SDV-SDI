"""Filesystem-only tests: the reader, estimator and renderer never process audio."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from alice_sdv_sdi import termux_cli as cli
from mata.streaming import AudioInfo


class ConsensusLayout(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.scratch = self.root / "scratch"
        self.scratch.mkdir(mode=0o700)
        (self.scratch / "unrelated.txt").write_text("keep")
        self.read = self.enterContext(patch.object(cli, "_inspect_consensus_input", side_effect=self.read_stub))
        self.enterContext(patch.object(cli, "_AudioSource"))
        self.render = self.enterContext(patch.object(cli, "_stage_local_consensus", side_effect=self.render_stub))
        self.enterContext(patch("alice_sdv_sdi.local_consensus.block_estimator"))

    def make_job(self, name, branch="SDV"):
        song = self.root / name / "CodeRabbit_Audios"
        song.mkdir(parents=True)
        base = "rr_b" if branch == "SDV" else "k_e"
        names = ("mix", base, *sorted(cli._CORE_4))
        for item in names:
            (song / f"{item}.txt").write_text(item)
        job = song.parent / "job.json"
        job.write_text(json.dumps({
            **{item: f"CodeRabbit_Audios/{item}.txt" for item in ("mix", base)},
            "consensus": {branch: {"base_numerator": 4, "denominator": 8, "guides": {
                model: {"path": f"CodeRabbit_Audios/{model}.txt", "numerator": 1,
                        "role": cli.GUIDE_ROLES[branch]} for model in cli._CORE_4}}},
        }))
        return song, job

    @staticmethod
    def read_stub(files, sid):
        raw = files.paths[sid].read_bytes()
        return AudioInfo("WAV", "FLOAT", 32, 44100, 2, 10, len(raw), 32), hashlib.sha256(raw).hexdigest()

    @staticmethod
    def render_stub(private, route, calculate):
        (Path(private) / "intermediate.txt").write_text("scratch")
        raw = b"Not audio; opaque test bytes."
        dest = Path(private) / "result.wav"
        dest.write_bytes(raw)
        return SimpleNamespace(path=dest, sha256=hashlib.sha256(raw).hexdigest(),
                               frames=route.operation.frame_count)

    def invoke(self, job, branch="SDV", method="weighted_mean", output=True):
        stdout, stderr = StringIO(), StringIO()
        args = ["run", "--job", str(job), "--route", f"{branch.lower()}-consensus", "--method", method]
        if output:
            args += ["--output", str(self.scratch)]
        with redirect_stdout(stdout), redirect_stderr(stderr), patch.object(cli, "gettempdir",
                                                                           return_value=str(self.scratch)):
            code = cli.main(args)
        return code, [json.loads(s) for s in stdout.getvalue().splitlines()], stderr.getvalue()

    def assert_scratch_is_clean(self):
        self.assertEqual({p.name for p in self.scratch.iterdir()}, {"unrelated.txt"})

    def test_song_branch_and_method_have_independent_runs(self):
        song_a, job_a = self.make_job("Primera canción")
        song_b, job_b = self.make_job("Segunda canción", "SDI")
        results = []
        for song, job, branch, method in (
            (song_a, job_a, "SDV", "weighted_mean"),
            (song_a, job_a, "SDV", "median"), (song_b, job_b, "SDI", "huber"),
        ):
            code, rows, err = self.invoke(job, branch, method, output=not results)
            self.assertEqual(code, 0, err)
            final = Path(rows[-1]["wav"])
            manifest = json.loads(final.with_suffix(".json").read_text())
            self.assertEqual((final.parent, final.name),
                             (song / "Prueba_B" / song.parent.name / method, f"{song.parent.name}_[{branch}].wav"))
            self.assertEqual({p.name for p in final.parent.iterdir()}, {final.name, final.with_suffix(".json").name})
            self.assertEqual((manifest["branch"], manifest["consensus_method"], manifest["status"]),
                             (branch, method, "COMPLETE"))
            self.assertEqual(manifest["result"]["sha256"], hashlib.sha256(final.read_bytes()).hexdigest())
            self.assertEqual(manifest["inputs"]["mix"]["path"], "mix.txt")
            self.assertEqual(len(manifest["inputs"]), 6)
            if method == "weighted_mean":
                self.assertEqual(manifest["weights"]["denominator"], 8)
            else:
                self.assertNotIn("weights", manifest)
            self.assertEqual((song / "mix.txt").read_text(), "mix")
            results.append(final)
        self.assertEqual(len(set(results)), 3)
        self.assertTrue(all(final.is_file() for final in results))
        self.assert_scratch_is_clean()

    def make_dual_job(self):
        song, job = self.make_job("Tristán - Río 夜")
        data = json.loads(job.read_text())
        (song / "k_e.txt").write_text("vocal base")
        data["k_e"] = "CodeRabbit_Audios/k_e.txt"
        spec = data["consensus"]["SDV"]
        data["consensus"]["SDI"] = {
            **spec, "guides": {model: {**guide, "role": cli.GUIDE_ROLES["SDI"]}
                                for model, guide in spec["guides"].items()}}
        job.write_text(json.dumps(data))
        return song, job

    def test_two_single_branches_share_method_directory(self):
        song, job = self.make_dual_job()
        directory = song / "Prueba_B" / song.parent.name / "huber"
        for branch in ("SDV", "SDI"):
            code, rows, error = self.invoke(job, branch, "huber")
            self.assertEqual(code, 0, error)
            self.assertEqual(Path(rows[-1]["wav"]),
                             directory / f"{song.parent.name}_[{branch}].wav")
        self.assertEqual({path.name for path in directory.iterdir()},
                         {f"{song.parent.name}_[{branch}].{ext}"
                          for branch in ("SDV", "SDI") for ext in ("wav", "json")})

    def test_campaign_uses_same_title_and_never_overwrites(self):
        song, job = self.make_dual_job()
        job.write_text(job.read_text().replace("CodeRabbit_Audios/", ""))
        output, error = StringIO(), StringIO()
        args = ["campaign", "--song-dir", str(song), "--job", str(job),
                "--output", str(self.scratch)]
        with redirect_stdout(output), redirect_stderr(error):
            self.assertEqual(cli.main(args), 0, error.getvalue())
        summary = json.loads(output.getvalue())
        campaign = song / "Prueba_B" / song.parent.name
        self.assertEqual(summary["campaign"], str(campaign))
        self.assertEqual(summary["completed"], 6)
        for row in summary["results"]:
            wav = campaign / row["method"] / f"{song.parent.name}_[{row['branch']}].wav"
            self.assertEqual(Path(row["wav"]), wav)
            self.assertEqual(Path(row["manifest"]), wav.with_suffix(".json"))
        before = {p: p.read_bytes() for p in campaign.rglob("*") if p.is_file()}
        with redirect_stdout(StringIO()), redirect_stderr(error):
            self.assertEqual(cli.main(args), 1)
        self.assertIn("FileExistsError", error.getvalue())
        self.assertEqual({p: p.read_bytes() for p in before}, before)

    def test_cross_song_symlink_is_rejected_before_reading(self):
        song, job = self.make_job("canción")
        outside = self.root / "outside.txt"
        outside.write_text("elsewhere")
        (song / "rr_b.txt").unlink()
        (song / "rr_b.txt").symlink_to(outside)
        code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("same song directory", err)
        self.read.assert_not_called()
        self.render.assert_not_called()

    def test_mix_outside_named_root_is_rejected(self):
        _, job = self.make_job("canción")
        data = json.loads(job.read_text())
        outside = job.parent / "mix.txt"
        outside.write_text("elsewhere")
        data["mix"] = outside.name
        job.write_text(json.dumps(data))
        code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("CodeRabbit_Audios", err)
        self.read.assert_not_called()

    def test_managed_render_failure_leaves_only_prior_files(self):
        song, job = self.make_job("canción")
        old = song / "Prueba_B" / "prior"
        old.mkdir(parents=True)
        (old / "keep.txt").write_text("keep")

        def fail(private, *args):
            (Path(private) / "intermediate.txt").write_text("scratch")
            raise OSError("render failed")

        self.render.side_effect = fail
        code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("render failed", err)
        self.assertEqual(list(old.parent.iterdir()), [old])
        self.assertEqual((old / "keep.txt").read_text(), "keep")
        self.assert_scratch_is_clean()

    def test_manifest_failure_removes_incomplete_run_and_preserves_prior_run(self):
        song, job = self.make_job("canción")
        _, rows, _ = self.invoke(job)
        prior = Path(rows[-1]["wav"])
        prior_contents = {p: p.read_bytes() for p in prior.parent.iterdir()}

        def fail(manifest, stream, **kwargs):
            stream.write("{")
            raise OSError("manifest failed")

        with patch.object(cli.json, "dump", side_effect=fail):
            code, _, err = self.invoke(job, method="median")
        self.assertEqual(code, 1)
        self.assertIn("manifest failed", err)
        self.assertEqual(list((prior.parent.parent / "median").iterdir()), [])
        self.assertEqual({p: p.read_bytes() for p in prior.parent.iterdir()}, prior_contents)
        self.assert_scratch_is_clean()

    def test_results_symlink_does_not_redirect_writes(self):
        song, job = self.make_job("canción")
        (song / "Prueba_B").symlink_to(self.scratch, target_is_directory=True)
        code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("not a symlink", err)
        self.assert_scratch_is_clean()

    def test_fixed_destination_collision_preserves_existing_run(self):
        _, job = self.make_job("canción")
        with patch.object(cli, "uuid4", return_value=SimpleNamespace(hex="same-id")):
            code, rows, err = self.invoke(job)
            self.assertEqual(code, 0, err)
            prior = Path(rows[-1]["wav"]).parent
            contents = {p: p.read_bytes() for p in prior.iterdir()}
            code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("FileExistsError", err)
        self.assertEqual({p: p.read_bytes() for p in prior.iterdir()}, contents)
        self.assert_scratch_is_clean()

    def test_inconsistent_hash_does_not_leave_wav_or_manifest(self):
        song, job = self.make_job("canción")

        def corrupt(*args):
            result = self.render_stub(*args)
            result.path.write_text("changed after staging")
            return result

        self.render.side_effect = corrupt
        code, _, err = self.invoke(job)
        self.assertEqual(code, 1)
        self.assertIn("result hash changed", err)
        self.assertEqual(list((song / "Prueba_B" / song.parent.name / "weighted_mean").iterdir()), [])
        self.assert_scratch_is_clean()


if __name__ == "__main__":
    unittest.main()
