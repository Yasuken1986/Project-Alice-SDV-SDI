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

    def test_hashes_manifest_values_and_repeat(self):
        original = self.migrate()
        self.assertEqual(original, self.migrate())
        self.assertEqual(len(list(self.destination.iterdir())), 4)
        for branch, (legacy, payload, manifest, digest) in self.originals.items():
            self.assertFalse(legacy.exists())
            final = self.destination / f"{self.title}_[{branch}].wav"
            self.assertEqual(final.read_bytes(), payload)
            expected = json.loads(manifest)
            expected["result"]["file"] = final.name
            self.assertEqual(json.loads(final.with_suffix(".json").read_bytes()), expected)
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
        with patch.object(migration, "_publish_manifest", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.migrate()
        self.assertEqual(len(list(self.destination.iterdir())), 1)
        self.test_hashes_manifest_values_and_repeat()

    def test_resume_after_manifest_publication_before_source_removal(self):
        actual = migration.commit

        def interrupt(source, target):
            actual(source, target)
            if target.suffix == ".json":
                raise KeyboardInterrupt

        with patch.object(migration, "commit", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.migrate()
        original = self.originals["SDV"][0] / "manifest.json"
        final = self.destination / f"{self.title}_[SDV].json"
        self.assertTrue(original.is_file())
        self.assertTrue(final.is_file())
        self.test_hashes_manifest_values_and_repeat()

    def test_source_manifest_must_name_original_wav(self):
        source = self.originals["SDI"][0] / "manifest.json"
        data = json.loads(source.read_bytes())
        data["result"]["file"] = f"{self.title}_[SDI].wav"
        source.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "manifest identity"):
            self.migrate()
        self.assertFalse(self.destination.exists())
        self.assertTrue((self.originals["SDV"][0] / "SDV.wav").exists())

    def test_conflicting_manifest_on_retry_is_not_overwritten(self):
        with patch.object(migration, "_publish_manifest", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.migrate()
        collision = self.destination / f"{self.title}_[SDV].json"
        collision.write_bytes(b'{"unexpected": true}')
        with self.assertRaises(FileExistsError):
            self.migrate()
        self.assertEqual(collision.read_bytes(), b'{"unexpected": true}')
        self.assertTrue((self.originals["SDV"][0] / "manifest.json").exists())

    def test_hash_mismatch_leaves_both_runs_intact(self):
        legacy = self.originals["SDI"][0]
        (legacy / "SDI.wav").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.migrate()
        self.assertFalse(self.destination.exists())
        self.assertTrue((self.originals["SDV"][0] / "SDV.wav").exists())


if __name__ == "__main__":
    unittest.main()
