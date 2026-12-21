"""Only synthetic bytes and test-host execution receipts, all in memory."""
from dataclasses import replace
import hashlib
import math
import struct
import threading
import unittest
from unittest.mock import patch

from alice_sdv_sdi.numeric_executor import ExecutionReceipt, _simulate, execute
from alice_sdv_sdi.publication import (BranchTarget, PublishedArtifact, PublicationFailure,
                                       SyntheticOutput, SyntheticStore, publish)
import test_numeric_executor as executor_fixtures
import test_branch_coordinator as coordinator_fixtures


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = executor_fixtures.ExecutorTests()
        self.fixture.setUp()

    def output(self, name='rr-b', attempt=None):
        route, policy, auth = self.fixture.setup_route(name)
        if attempt is not None:
            route = replace(route, operation=replace(route.operation, attempt_id=attempt))
            policy = replace(policy, route=route)
            host = self.fixture.fixture.host
            host.records[route.operation] = coordinator_fixtures.evidence(route.operation)
            auth = self.fixture.fixture.coordinator.authorize(route, policy).authorization
            self.assertIsNotNone(auth)
        source = executor_fixtures.MemorySource(route.operation)
        source.chunks = {key: (2, 3, 3) for key in source.artifacts}
        sink = executor_fixtures.MemorySink()
        receipt = _simulate(self.fixture.fixture.coordinator, auth, route, policy, source, sink)
        self.assertEqual(receipt.status, 'SYNTHETIC_COMPLETE')
        session = sink.sessions[0]
        self.assertTrue(session.complete)
        blocks = tuple(session.parts)
        digest = hashlib.sha256(b''.join(data for _, data in blocks)).hexdigest()
        return SyntheticOutput(receipt, 'fixture:receipt:' + name, 'fixture:source:' + name,
                               'fixture:evidence:' + name, route, blocks, digest)

    def test_valid_publication_and_exact_trace(self):
        out = self.output()
        store, target = SyntheticStore(), BranchTarget('SDV', 'synthetic:sdv')
        with patch('builtins.open', side_effect=AssertionError('no filesystem')):
            result = publish(out, target, store)
        self.assertIsInstance(result, PublishedArtifact)
        self.assertIs(store.get(target.destination), result)
        op = out.route.operation
        self.assertEqual((result.song_id, result.run_id, result.attempt_id, result.branch,
                          result.candidate_id, result.recipe_revision),
                         (op.song_id, op.run_id, op.attempt_id, op.engine, op.candidate_id, op.recipe_revision))
        self.assertIs(result.receipt, out.receipt)
        self.assertEqual((result.receipt_ref, result.source_id, result.evidence_ref),
                         (out.receipt_ref, out.source_id, out.evidence_ref))
        self.assertEqual((result.status, result.domain, result.frames, result.sha256),
                         ('PUBLISHED_SYNTHETIC', 'SYNTHETIC', out.receipt.frames, out.expected_sha256))
        self.assertEqual(hashlib.sha256(result.content).hexdigest(), result.sha256)

    def test_hash_mismatch_and_altered_content(self):
        out = self.output()
        first, data = out.blocks[0]
        for changed in (replace(out, expected_sha256='0' * 64),
                        replace(out, blocks=((first, bytes([data[0] ^ 1]) + data[1:]), *out.blocks[1:]))):
            with self.subTest(output=changed):
                store, target = SyntheticStore(), BranchTarget('SDV', 'x')
                result = publish(changed, target, store)
                self.assertIsInstance(result, PublicationFailure)
                self.assertIn('hash mismatch', result.reason)
                self.assertEqual(result.cleanup, 'CLEANED')
                self.assertIsNone(store.get('x'))
                self.assertEqual(store.failures(), (result,))

    def test_incomplete_and_invalid_coverage_and_values(self):
        out = self.output()
        cases = [out.blocks[:-1], ((1, out.blocks[0][1]), *out.blocks[1:]),
                 ((0, b'\x00' * 7),),
                 ((0, struct.pack('<ff', math.nan, 0.0) * out.receipt.frames),)]
        for blocks in cases:
            with self.subTest(blocks=blocks):
                store = SyntheticStore()
                failure = publish(replace(out, blocks=blocks), BranchTarget('SDV', 'x'), store)
                self.assertIsInstance(failure, PublicationFailure)
                self.assertIsNone(store.get('x'))
                self.assertEqual(failure.cleanup, 'CLEANED')

    def test_faults_never_publish_or_announce_partial_data(self):
        out = self.output()
        for phase in ('write', 'verify', 'hash', 'close', 'record', 'commit'):
            with self.subTest(phase=phase):
                store = SyntheticStore(faults=(phase,))
                failure = publish(out, BranchTarget('SDV', 'x'), store)
                self.assertIsInstance(failure, PublicationFailure)
                self.assertIn(phase, failure.reason)
                self.assertEqual(failure.cleanup, 'CLEANED')
                self.assertEqual((failure.song_id, failure.attempt_id, failure.receipt_ref, failure.source_id),
                                 (out.route.operation.song_id, out.route.operation.attempt_id, out.receipt_ref, out.source_id))
                self.assertIsNone(store.get('x'))
                self.assertEqual(store.failures(), (failure,))
                store.faults = frozenset()
                self.assertIsInstance(publish(out, BranchTarget('SDV', 'x'), store), PublishedArtifact)

    def test_existing_destination_is_immutable(self):
        out, store, target = self.output(), SyntheticStore(), BranchTarget('SDV', 'x')
        first = publish(out, target, store)
        failure = publish(out, target, store)
        self.assertIsInstance(first, PublishedArtifact)
        self.assertIsInstance(failure, PublicationFailure)
        self.assertIn('occupied', failure.reason)
        self.assertIs(store.get('x'), first)
        self.assertEqual(failure.cleanup, 'NOT_NEEDED')

    def test_concurrent_attempts_have_one_winner(self):
        outputs = (self.output(attempt='attempt-a'), self.output(attempt='attempt-b'))
        store, target = SyntheticStore(), BranchTarget('SDV', 'x')
        barrier = threading.Barrier(3)
        results = []
        def worker(out):
            barrier.wait()
            results.append(publish(out, target, store))
        threads = [threading.Thread(target=worker, args=(out,)) for out in outputs]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
        self.assertEqual(sum(isinstance(x, PublishedArtifact) for x in results), 1)
        self.assertEqual(sum(isinstance(x, PublicationFailure) for x in results), 1)
        self.assertIn(store.get('x'), results)

    def test_interruption_cleans_only_owned_reservation(self):
        out = self.output()
        store = SyntheticStore(faults=('interrupt:write',))
        other_token = store._reserve('another', 'SDI', 'another-attempt')
        with self.assertRaises(KeyboardInterrupt):
            publish(out, BranchTarget('SDV', 'x'), store)
        self.assertIsNone(store.get('x'))
        self.assertEqual(store.failures()[-1].cleanup, 'CLEANED')
        with self.assertRaises(Exception):
            store._reserve('another', 'SDV', 'attempt')
        store._cleanup('another', other_token)
        store.faults = frozenset()
        self.assertIsInstance(publish(out, BranchTarget('SDV', 'x'), store), PublishedArtifact)

    def test_interruption_with_failed_cleanup_preserves_original(self):
        out = self.output()
        store = SyntheticStore(faults=('interrupt:write', 'cleanup'))
        with self.assertRaises(KeyboardInterrupt) as caught:
            publish(out, BranchTarget('SDV', 'x'), store)
        self.assertIn('interrupt', str(caught.exception))
        self.assertIn('cleanup', str(caught.exception.__cause__))
        self.assertEqual(store.failures()[-1].cleanup, 'FAILED')
        self.assertIn('cleanup', store.failures()[-1].cleanup_reason)
        self.assertIsNone(store.get('x'))
        self.assertIsInstance(publish(out, BranchTarget('SDV', 'x'), store), PublicationFailure)

    def test_interrupted_commit_removes_only_its_own_artifact(self):
        out = self.output()
        store = SyntheticStore()
        other_token = store._reserve('another', 'SDI', 'attempt')
        commit = store._commit
        def interrupted_commit(*args):
            commit(*args)
            raise KeyboardInterrupt('after commit')
        with patch.object(store, '_commit', side_effect=interrupted_commit):
            with self.assertRaises(KeyboardInterrupt):
                publish(out, BranchTarget('SDV', 'x'), store)
        self.assertIsNone(store.get('x'))
        self.assertEqual(store.failures()[-1].cleanup, 'CLEANED')
        with self.assertRaises(Exception):
            store._reserve('another', 'SDV', 'attempt')
        store._cleanup('another', other_token)

    def test_error_with_failed_cleanup_keeps_original_failure(self):
        store = SyntheticStore(faults=('write', 'cleanup'))
        result = publish(self.output(), BranchTarget('SDV', 'x'), store)
        self.assertIsInstance(result, PublicationFailure)
        self.assertIn('write', result.reason)
        self.assertEqual(result.cleanup, 'FAILED')
        self.assertIsNone(store.get('x'))

    def test_independent_branches(self):
        sdv, sdi = self.output('rr-b'), self.output('k-e')
        for good, bad, good_branch, bad_branch in ((sdv, sdi, 'SDV', 'SDI'), (sdi, sdv, 'SDI', 'SDV')):
            with self.subTest(branch=good_branch):
                store = SyntheticStore()
                completed = publish(good, BranchTarget(good_branch, 'good'), store)
                rejected = publish(replace(bad, expected_sha256='0' * 64), BranchTarget(bad_branch, 'bad'), store)
                self.assertIsInstance(completed, PublishedArtifact)
                self.assertIsInstance(rejected, PublicationFailure)
                self.assertIs(store.get('good'), completed)
                self.assertIsNone(store.get('bad'))

    def test_rejects_wrong_receipt_branch_or_provenance(self):
        out = self.output()
        bad_receipts = (ExecutionReceipt('ABSTENTION', 'x'),
                        replace(out.receipt, domain='OPERATIONAL'),
                        replace(out.receipt, frames=out.receipt.frames-1), 'not a receipt')
        for receipt in bad_receipts:
            with self.subTest(receipt=receipt):
                store = SyntheticStore()
                failure = publish(replace(out, receipt=receipt), BranchTarget('SDV', 'x'), store)
                self.assertIsInstance(failure, PublicationFailure)
                self.assertIsNone(store.get('x'))
        for changed, target in ((out, BranchTarget('SDI', 'x')),
                                (replace(out, evidence_ref=''), BranchTarget('SDV', 'x')),
                                (replace(out, source_id=''), BranchTarget('SDV', 'x')),
                                (replace(out, receipt_ref=''), BranchTarget('SDV', 'x'))):
            self.assertIsInstance(publish(changed, target, SyntheticStore()), PublicationFailure)
        mismatch = replace(out.route.operation, candidate_id='another')
        self.assertIsInstance(publish(replace(out, route=replace(out.route, operation=mismatch)),
                                      BranchTarget('SDV', 'x'), SyntheticStore()), PublicationFailure)

    def test_public_executor_remains_closed(self):
        self.assertEqual(execute(None, None, None, None, None, None).status, 'ABSTENTION')


if __name__ == '__main__':
    unittest.main()
