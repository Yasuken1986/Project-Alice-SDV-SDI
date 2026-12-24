"""Exercise the local campaign with generated stereo WAV, never musical inputs."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi import termux_cli
from alice_sdv_sdi.wav_adapter import _header
from mata.streaming import _inspect_wav


class ConsensusCampaign(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.song = self.root / "CodeRabbit_Audios"
        self.song.mkdir()
        self.scratch = self.root / "scratch"
        self.scratch.mkdir(mode=0o700)
        template = Path(__file__).resolve().parents[1] / "docs/validacion/prueba-b-local.example.json"
        data = json.loads(template.read_text())
        data["mix"] = "Título Canción.wav"
        inputs = {data["mix"]: (8., -10.), data["rr_b"]: (2., -3.), data["k_e"]: (3., -4.)}
        for branch, center in (("SDV", (2., -3.)), ("SDI", (3., -4.))):
            for i, guide in zip((-2, -1, 1, 2), data["consensus"][branch]["guides"].values(), strict=True):
                inputs[guide["path"]] = (center[0] + i, center[1] + 2 * i)
        for filename, frame in inputs.items():
            payload = struct.pack("<ff", *frame) * 4101
            (self.song / filename).write_bytes(_header(len(payload)) + payload)
        (self.song / "trabajo.json").write_text(json.dumps(data))

    def invoke(self):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = termux_cli.main(["campaign", "--song-dir", str(self.song), "--output", str(self.scratch)])
        self.assertTrue(stdout.getvalue(), stderr.getvalue())
        return code, json.loads(stdout.getvalue())

    def test_all_six_wavs_and_manifests_and_safe_repeat(self):
        originals = {p: p.read_bytes() for p in self.song.iterdir()}
        code, summary = self.invoke()
        self.assertEqual(code, 0)
        self.assertEqual((summary["status"], summary["completed"]), ("COMPLETE", 6))
        campaign = Path(summary["campaign"])
        self.assertEqual(campaign, self.song / "Prueba_B" / "Título_Canción")
        self.assertEqual(json.loads((campaign / "campaign_summary.json").read_text()), summary)
        for method in ("weighted_mean", "median", "huber"):
            report = json.loads((campaign / method / "execution_report.json").read_text())
            self.assertEqual(report["method"], method)
            self.assertEqual([row["branch"] for row in report["results"]], ["SDV", "SDI"])
            for row in report["results"]:
                branch = row["branch"]
                wav = campaign / method / f"Título_Canción_[{branch}].wav"
                self.assertEqual(row["wav"], str(wav))
                manifest = json.loads(wav.with_suffix(".json").read_text())
                self.assertEqual((manifest["branch"], manifest["consensus_method"]), (branch, method))
                self.assertEqual(manifest["result"]["sha256"], hashlib.sha256(wav.read_bytes()).hexdigest())
                with wav.open("rb") as stream:
                    offset, info = _inspect_wav(stream, wav.stat().st_size)
                    self.assertEqual((info.subtype, info.sample_rate, info.channels, info.frames),
                                     ("FLOAT", 44100, 2, 4101))
                    stream.seek(offset)
                    expected = (6., -7.) if branch == "SDV" else (5., -6.)
                    self.assertEqual(stream.read(), struct.pack("<ff", *expected) * 4101)
        before = {p: p.read_bytes() for p in campaign.rglob("*") if p.is_file()}
        code, repeated = self.invoke()
        self.assertEqual(code, 0)
        self.assertNotEqual(repeated["campaign"], str(campaign))
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)
        self.assertFalse(list(self.scratch.iterdir()))

    def test_missing_sdi_guide_keeps_sdv_and_records_errors(self):
        (self.song / "mt_171-V.wav").unlink()
        code, summary = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual((summary["status"], summary["completed"]), ("INCOMPLETE", 3))
        self.assertEqual(len(summary["results"]), 6)
        for row in summary["results"]:
            if row["branch"] == "SDV":
                self.assertEqual(row["status"], "COMPLETE")
                self.assertTrue(Path(row["wav"]).is_file())
            else:
                self.assertEqual(row["status"], "FAILED")
                self.assertIn("mt_171-V.wav", row["error"])
                self.assertNotIn("wav", row)
        self.assertEqual(len(list(Path(summary["campaign"]).rglob("*.wav"))), 3)
        self.assertFalse(list(self.scratch.iterdir()))

    def test_failed_manifest_does_not_leave_a_partial_result(self):
        write_json = termux_cli._write_json

        def fail_one(stream, data):
            if data.get("branch") == "SDI" and data.get("consensus_method") == "median":
                stream.write('{"status":')
                raise OSError("simulated manifest write failure")
            return write_json(stream, data)

        with patch.object(termux_cli, "_write_json", side_effect=fail_one):
            code, summary = self.invoke()
        self.assertEqual((code, summary["status"], summary["completed"]), (1, "INCOMPLETE", 5))
        median = Path(summary["campaign"]) / "median"
        self.assertEqual({p.name for p in median.iterdir()},
                         {"Título_Canción_[SDV].wav", "Título_Canción_[SDV].json",
                          "execution_report.json"})
        report = json.loads((median / "execution_report.json").read_text())
        self.assertIn("simulated manifest write failure", report["results"][1]["error"])
