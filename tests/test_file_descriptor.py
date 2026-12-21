"""Access-mode checks for the trusted host using only small synthetic files."""

from contextlib import contextmanager
from dataclasses import replace
import hashlib
from io import BytesIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi.compatibility_gate import Artifact
from alice_sdv_sdi.trusted_host import _verify_file


class FileRegistry:
    def __init__(self, path, mode='rb', *, flags=None, ref='fixture:source'):
        self.path, self.mode, self.flags, self.ref = path, mode, flags, ref

    @contextmanager
    def open_artifact(self, source_id):
        if self.flags is None:
            stream = self.path.open(self.mode)
        else:
            stream = os.fdopen(os.open(self.path, self.flags), self.mode)
        with stream:
            yield self.ref, stream


class FileDescriptorTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'source'
        self.content = b'synthetic bytes'
        self.path.write_bytes(self.content)
        self.artifact = Artifact('source', hashlib.sha256(self.content).hexdigest(), 'fixture:source')

    def assert_denied(self, registry, reason):
        snapshot = BytesIO()
        with self.assertRaisesRegex(ValueError, reason):
            _verify_file(registry, self.artifact, snapshot)
        self.assertEqual(snapshot.getvalue(), b'')
        self.assertEqual(self.path.read_bytes(), self.content)

    def test_read_only_descriptor_creates_verified_snapshot(self):
        snapshot = BytesIO()
        self.assertEqual(_verify_file(FileRegistry(self.path), self.artifact, snapshot), len(self.content))
        self.assertEqual(snapshot.getvalue(), self.content)

    def test_read_write_descriptor_is_rejected_even_with_read_only_wrapper(self):
        for registry in (FileRegistry(self.path, 'r+b'),
                         FileRegistry(self.path, 'rb', flags=os.O_RDWR)):
            with self.subTest(mode=registry.mode):
                self.assert_denied(registry, 'descriptor must be read-only')

    def test_write_only_descriptor_is_rejected(self):
        self.assert_denied(FileRegistry(self.path, 'wb', flags=os.O_WRONLY),
                           'descriptor must be read-only')

    def test_failed_mode_query_is_rejected(self):
        with patch('fcntl.fcntl', side_effect=OSError('synthetic query failure')):
            self.assert_denied(FileRegistry(self.path), 'cannot determine artifact descriptor access mode')

    def test_missing_fcntl_is_rejected(self):
        with patch.dict(sys.modules, {'fcntl': None}):
            self.assert_denied(FileRegistry(self.path), 'cannot determine artifact descriptor access mode')

    def test_read_only_descriptor_still_requires_matching_reference_and_hash(self):
        self.assert_denied(FileRegistry(self.path, ref='fixture:other'), 'artifact reference mismatch')
        with self.assertRaisesRegex(ValueError, 'artifact length or hash mismatch'):
            _verify_file(FileRegistry(self.path), replace(self.artifact, sha256='0' * 64))
