"""Migration checks use opaque bytes; no audio reader or estimator is invoked."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import migrate_prueba_b as migration


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.title = "Tristania - Lethean River"
        self.root = Path(self.enterContext(TemporaryDirectory())) / self.title / "CodeRabbit_Audios"
        self.results = self.root / "Prueba_B"
        self.destination = self.results / self.title / "huber"
        self.ids = ("a" * 32, "b" * 32)
        self.originals = {}
        for branch, run_id in zip(("SDV", "SDI"), self.ids, strict=True):
            legacy = self.results / f"{branch}_huber_{run_id}"
            legacy.mkdir(parents=True)
            payload = f"opaque {branch}".encode()
            digest = hashlib.sha256(payload).hexdigest()
            manifest = {"status": "COMPLETE", "run_id": run_id, "branch": branch,
                        "consensus_method": "huber", "inputs": {"mix": {"sha256": "original"}},
                        "result": {"file": f"{branch}.wav", "sha256": digest}}
            encoded = json.dumps(manifest, indent=4).encode()
            (legacy / f"{branch}.wav").write_bytes(payload)
            (legacy / "manifest.json").write_bytes(encoded)
            self.originals[branch] = legacy, payload, encoded, digest
        for method in ("weighted_mean", "median"):
            path = self.results / "historic" / method / "keep"
            path.parent.mkdir(parents=True)
            path.write_text(method)

    def migrate(self):
        return migration.migrate(self.root, "huber", *self.ids)

    def test_hashes_manifest_bytes_and_repeat(self):
        original = self.migrate()
        self.assertEqual(original, self.migrate())
        self.assertEqual(len(list(self.destination.iterdir())), 4)
        for branch, (legacy, payload, manifest, digest) in self.originals.items():
            self.assertFalse(legacy.exists())
            final = self.destination / f"{self.title}_[{branch}].wav"
            self.assertEqual(final.read_bytes(), payload)
            self.assertEqual(final.with_suffix(".json").read_bytes(), manifest)
            self.assertEqual(original[branch]["sha256_before"], digest)
            self.assertEqual(original[branch]["sha256_after"], digest)
        for method in ("weighted_mean", "median"):
            self.assertEqual((self.results / "historic" / method / "keep").read_text(), method)

    def test_second_branch_collision_aborts_before_moving_first(self):
        self.destination.mkdir(parents=True)
        collision = self.destination / f"{self.title}_[SDI].json"
        collision.symlink_to("missing")
        with self.assertRaisesRegex(ValueError, "unexpected file type"):
            self.migrate()
        self.assertTrue(collision.is_symlink())
        for legacy, *_ in self.originals.values():
            self.assertEqual(len(list(legacy.iterdir())), 2)

    def test_resume_after_wav_move(self):
        actual = migration._move

        def interrupt(source, target, publish):
            if source.name == "manifest.json":
                raise KeyboardInterrupt
            actual(source, target, publish)

        with patch.object(migration, "_move", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.migrate()
        self.assertEqual(len(list(self.destination.iterdir())), 1)
        self.test_hashes_manifest_bytes_and_repeat()

    def test_hash_mismatch_leaves_both_runs_intact(self):
        legacy = self.originals["SDI"][0]
        (legacy / "SDI.wav").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.migrate()
        self.assertFalse(self.destination.exists())
        self.assertTrue((self.originals["SDV"][0] / "SDV.wav").exists())


if __name__ == "__main__":
    unittest.main()
