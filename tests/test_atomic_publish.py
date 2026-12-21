"""Synthetic disk commits; use Linux libc to exercise the actual no-replace flag."""
from contextlib import contextmanager
import ctypes
import errno
import hashlib
import multiprocessing
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from alice_sdv_sdi import _atomic_publish as atomic, publication, route_integration
from alice_sdv_sdi.numeric_executor import ExecutionReceipt
from alice_sdv_sdi.wav_adapter import _header
import test_route_integration as routes


@contextmanager
def native():
    libc = ctypes.CDLL(None, use_errno=True)
    with patch.object(os, 'link', None, create=True), patch.object(atomic.sys, 'platform', 'android'), \
            patch.object(ctypes, 'CDLL', return_value=libc):
        yield


def compete(source, target, barrier, results, use_native):
    def race():
        barrier.wait(timeout=15)
        try:
            atomic.commit(source, target)
        except FileExistsError as exc:
            results.put((source.name, exc.errno))
        else:
            results.put((source.name, 0))
    if use_native:
        with native():
            race()
    else:
        race()


class DiskTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.pending = self.root / 'pending'
        self.target = self.root / 'final.wav'
        self.data = _header(64) + struct.pack('<ff', 6, -7) * 8
        self.pending.write_bytes(self.data)
        self.digest = hashlib.sha256(self.data).hexdigest()

    def publish(self, frames=8):
        op = SimpleNamespace(frame_count=8, sample_rate=44100, engine='SDV', song_id='song',
                             run_id='run', candidate_id='candidate', attempt_id='attempt', recipe_revision='v1')
        receipt = ExecutionReceipt('SYNTHETIC_COMPLETE', 'fixture', frames)
        return publication._publish_file(self.pending, self.target, SimpleNamespace(operation=op),
                                         receipt, self.digest)

    def test_link_preferred_even_on_android_and_never_retried(self):
        with patch.object(atomic, '_native_rename', side_effect=AssertionError), \
                patch.object(atomic, '_android', return_value=True):
            with patch.object(os, 'link', side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    self.publish()
            self.publish()
            self.assertTrue(self.pending.samefile(self.target))

    def test_missing_api_and_unsupported_platform(self):
        with patch.object(os, 'link', None, create=True), patch.object(ctypes, 'CDLL', return_value=object()):
            for android in (True, False):
                with patch.object(atomic, '_android', return_value=android):
                    with self.assertRaises(OSError) as error:
                        self.publish()
                    self.assertEqual(error.exception.errno, errno.ENOSYS)
                    self.assertFalse(self.target.exists())

    def test_native_abi_and_path_boundary(self):
        with native():
            move = atomic._native_rename()
            symbol = ctypes.CDLL.return_value.renameat2
            self.assertEqual(tuple(symbol.argtypes), (ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                                                     ctypes.c_char_p, ctypes.c_uint))
            self.assertIs(symbol.restype, ctypes.c_int)
            with self.assertRaises(ValueError):
                move(self.pending, str(self.target) + '\0suffix')
            self.assertFalse(self.target.exists())

    def test_native_errno_never_falls_back(self):
        with native(), patch.object(os, 'rename', side_effect=AssertionError), \
                patch.object(os, 'replace', side_effect=AssertionError):
            for code in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP, errno.EACCES, errno.EPERM, errno.EXDEV):
                def fail(*args):
                    ctypes.set_errno(code)
                    return -1
                with patch.object(ctypes.CDLL.return_value, 'renameat2', side_effect=fail):
                    with self.assertRaises(OSError) as error:
                        self.publish()
                    self.assertEqual(error.exception.errno, code)
                    self.assertFalse(self.target.exists())
                    self.assertEqual(routes.file_hash(self.pending), self.digest)

    def test_ignored_flag_fails_probe(self):
        with native(), patch.object(atomic, '_native_rename', return_value=lambda *_: None):
            with self.assertRaisesRegex(OSError, 'not enforced'):
                self.publish()
            self.assertFalse(self.target.exists())

    def test_invalid_receipt_and_changed_staging(self):
        with native(), patch.object(atomic, 'commit', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'receipt'):
                self.publish(frames=7)
            self.pending.write_bytes(self.data[:-1] + b'x')
            with self.assertRaisesRegex(ValueError, 'hash'):
                self.publish()
            self.assertFalse(self.target.exists())

    def test_occupied_names(self):
        for kind in ('file', 'dir', 'live', 'dangling'):
            self.target = self.root / f'{kind}.wav'
            if kind == 'file':
                self.target.write_bytes(b'prior')
            elif kind == 'dir':
                self.target.mkdir()
            else:
                self.target.symlink_to(self.pending if kind == 'live' else self.root / 'absent')
            before = self.target.lstat()
            self.assert_collision()
            with native():
                self.assert_collision()
            self.assertTrue(os.path.samestat(before, self.target.lstat()))
            if kind == 'file':
                self.assertEqual(self.target.read_bytes(), b'prior')
            self.assertEqual(routes.file_hash(self.pending), self.digest)

    def assert_collision(self):
        with self.assertRaises(FileExistsError) as error:
            self.publish()
        self.assertEqual(error.exception.errno, errno.EEXIST)

    def test_late_collision(self):
        commit = atomic.commit

        def insert(source, destination):
            destination.write_bytes(b'racer')
            commit(source, destination)

        with patch.object(atomic, 'commit', insert):
            self.assert_collision()
            self.assertEqual(self.target.read_bytes(), b'racer')
            self.target = self.root / 'second.wav'
            with native():
                self.assert_collision()
                self.assertEqual(self.target.read_bytes(), b'racer')

    def test_two_processes_one_complete_winner(self):
        ctx = multiprocessing.get_context('spawn')
        for use_native in (False, True):
            target = self.root / f'{use_native}.wav'
            barrier, queue = ctx.Barrier(2), ctx.Queue()
            processes, expected = [], {}
            for i in (1, 2):
                source = self.root / f'{use_native}-{i}'
                source.write_bytes(_header(65536) + struct.pack('<ff', i, -i) * 8192)
                expected[source.name] = (source.stat().st_ino, routes.file_hash(source))
                process = ctx.Process(target=compete, args=(source, target, barrier, queue, use_native))
                process.start()
                processes.append(process)
            while any(p.is_alive() for p in processes):
                if target.exists():
                    self.assertIn((target.stat().st_ino, routes.file_hash(target)), expected.values())
                for child in processes:
                    child.join(.001)
            self.assertEqual([p.exitcode for p in processes], [0, 0])
            winner, loser = sorted((queue.get(timeout=5) for _ in processes), key=lambda r: r[1])
            self.assertEqual((winner[1], loser[1]), (0, errno.EEXIST))
            self.assertEqual((target.stat().st_ino, routes.file_hash(target)), expected[winner[0]])
            queue.close()

    def test_native_four_authorized_routes(self):
        with native():
            case = routes.RouteIntegrationTests('test_four_routes_publish_exact_asymmetric_float32')
            case.debug()

    def test_sync_and_receipt_failure_are_before_commit(self):
        for failure in (patch('os.fsync', side_effect=OSError(errno.EIO, 'sync')),
                        patch.object(publication, 'PublishedSyntheticFile', side_effect=OSError('receipt'))):
            case = routes.RouteIntegrationTests()
            self.addCleanup(case.doCleanups)
            route, registry, target = case.fixture('rr-b')
            with native(), failure, self.assertRaises(OSError) as error:
                route_integration._run_synthetic_route(route, routes.TrustedHost(registry), target)
            if error.exception.errno == errno.EIO:
                self.assertIn('synchronization', error.exception.__notes__[0])
            case.assert_clean(target)

    def test_interrupt_at_commit_boundary(self):
        commit = atomic.commit
        for after in (False, True):
            def interrupt(source, destination):
                if after:
                    commit(source, destination)
                raise KeyboardInterrupt

            with native(), patch.object(atomic, 'commit', interrupt), self.assertRaises(KeyboardInterrupt) as error:
                self.publish()
            self.assertEqual(self.target.exists(), after)
            if after:
                self.assertIn(self.digest, error.exception.__notes__[0])
                self.assertFalse(self.pending.exists())
                self.assertEqual(routes.file_hash(self.target), self.digest)
            else:
                self.assertIn('not published', error.exception.__notes__[0])

    def test_cleanup_error_preserves_publication(self):
        case = routes.RouteIntegrationTests()
        self.addCleanup(case.doCleanups)
        route, registry, target = case.fixture('rr-b')
        cleanup = TemporaryDirectory.cleanup

        def fail_outer(directory):
            if Path(directory.name).name.startswith('.alice-'):
                self.addCleanup(cleanup, directory)
                raise OSError('cleanup')
            cleanup(directory)

        with native(), patch.object(TemporaryDirectory, 'cleanup', fail_outer), \
                self.assertRaises(OSError) as error:
            route_integration._run_synthetic_route(route, routes.TrustedHost(registry), target)
        self.assertIn(self.digest, error.exception.__notes__[0])
        self.assertEqual(routes.file_hash(Path(target.destination)), self.digest)
