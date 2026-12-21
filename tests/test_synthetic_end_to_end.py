"""5C composition, confined to tests and generated WAV fixtures."""
from dataclasses import replace
import hashlib
from pathlib import Path
import struct
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.branch_coordinator import BranchPolicy
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.numeric_executor import _simulate, execute
from alice_sdv_sdi.publication import BranchTarget, PublishedArtifact, SyntheticOutput, SyntheticStore, publish
from alice_sdv_sdi.route_adapter import PreparedRoute, _exact, prepare
from alice_sdv_sdi.trusted_host import Claim, SignedClaim, TrustedHost, signing_bytes
from alice_sdv_sdi.wav_adapter import read_wav, write_wav
import test_branch_coordinator as coordinator_fixtures
import test_numeric_executor as executor_fixtures
import test_route_adapter as route_fixtures
import test_trusted_host as host_fixtures
from test_input_manifest import fixture_manifest
from test_m1_binding import host_result


class Rejected(Exception):
    pass


class SyntheticPipeline:
    def __init__(self, root, recipe):
        self.recipe = recipe
        self.root = root
        self.manifest = fixture_manifest()
        self.paths, self.original, self.digests = {}, {}, {}
        self.target = BranchTarget('SDV' if recipe == 'rr-b' else 'SDI', 'fixture:destination')
        self.store = SyntheticStore()
        self.sink = executor_fixtures.MemorySink()
        self.registry = None
        for i, sid in enumerate(('mix', 'rr-B', 'k-E')):
            data = b''.join(struct.pack('<ff', j + i*(j+1) + 1, -2*j + i*(2*j+3)) for j in range(8))
            path = root / f'{sid}.wav'
            written = write_wav(path, data, expected_frames=8)
            self.paths[sid] = path
            self.original[sid] = path.read_bytes()
            self.digests[sid] = written.sha256

    def prepare(self):
        manifest = self.manifest
        declarations = (manifest['mix'], *(s['artifact'] for s in manifest['stems']))
        verified = {}
        records = {}
        for declaration in declarations:
            sid = declaration['source_id']
            result = read_wav(self.paths[sid], expected_sha256=self.digests[sid], expected_frames=8)
            verified[sid] = result.data
            # The M1 record describes the synthetic projection, not a WAV decoder receipt.
            declaration['sha256'] = declaration['m1']['sha256'] = result.sha256
            records[sid] = replace(host_result(sid), sha256=result.sha256)
        binding = bind_m1_results(manifest, records)
        if binding.diagnostics:
            raise Rejected(binding.diagnostics)
        plan, host_route = route_fixtures.RouteAdapterTest().fixture(self.recipe, binding)
        route = prepare(binding, plan.recipe.engine, plan.candidate, 'attempt:e2e',
                        {host_route.candidate_id: host_route})
        if not isinstance(route, PreparedRoute):
            raise Rejected(route)
        return route, MappingProxyType(verified)

    def run(self, *, change_registry=lambda p: None, after_authorize=lambda p: None,
            during_read=lambda p: None, change_output=lambda o: o):
        route, verified = self.prepare()
        sink = self.sink = executor_fixtures.MemorySink()
        self.route = route
        op = route.operation
        policy = BranchPolicy(route.plan.recipe.engine, route, 'e2e:policy', 'synthetic only')
        key = Ed25519PrivateKey.generate()
        self.registry = host_fixtures.Registry(policy, key)
        self.registry.sources = {sid: ('fixture:' + sid, p.read_bytes()) for sid, p in self.paths.items()}

        def sign(claim):
            return SignedClaim(claim, key.sign(signing_bytes(claim)))

        self.sign = sign
        self.registry.batch = tuple(sign(Claim('lab', 100, 200, e))
                                    for e in coordinator_fixtures.evidence(op))
        change_registry(self)
        host = self.host = TrustedHost(self.registry)
        authorized = self.outcome = host.authorize(route)
        if authorized.authorization is None:
            raise Rejected(('authorize', authorized.status))
        self.authorization = authorized.authorization
        after_authorize(self)
        fresh = host.revalidate(self.authorization, route)
        if fresh.authorization is None:
            raise Rejected(('revalidate', fresh.status))
        self.fresh = fresh.authorization
        samples = MappingProxyType({sid: tuple(struct.iter_unpack('<ff', data))
                                    for sid, data in verified.items()})
        source = executor_fixtures.MemorySource(op, values=samples)
        source.chunks = {sid: (3, 2, 3) for sid in source.artifacts}
        blocks = source.blocks

        def observed(artifact):
            for block in blocks(artifact):
                during_read(self)
                actual = b''.join(struct.pack('<ff', *frame) for frame in block.frames)
                if actual != verified[artifact.id][block.start * 8:block.end * 8]:
                    raise Rejected('block differs from verified WAV samples')
                yield block

        source.blocks = observed
        # Same real coordinator and installed service that issued the receipt.
        receipt = _simulate(host._coordinator, self.fresh, route, policy, source, sink)
        if receipt.status != 'SYNTHETIC_COMPLETE':
            raise Rejected(('execute', receipt.status))
        session = sink.sessions[0]
        if not session.complete:
            raise Rejected('unfinished synthetic staging')
        parts = tuple(session.parts)
        content = b''.join(data for _, data in parts)
        prepared = self.prepared = SyntheticOutput(receipt, 'fixture:receipt', 'fixture:result',
                                        'fixture:signed-batch', route, parts,
                                        hashlib.sha256(content).hexdigest())
        target, store = self.target, self.store
        proposed = change_output(prepared)
        if not _exact(proposed, prepared):
            raise Rejected('publish: proposal differs from executed result')
        result = publish(prepared, target, store)
        if not isinstance(result, PublishedArtifact):
            raise Rejected(('publish', result.reason))
        if (result.content != content or result.sha256 != prepared.expected_sha256
                or result.attempt_id != op.attempt_id or result.receipt is not receipt
                or store.get(target.destination) is not result):
            raise Rejected('publish: result differs from executed result')
        return result


class SyntheticEndToEndTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        clock = patch('alice_sdv_sdi.trusted_host.time.time_ns', return_value=150_000_000_000)
        self.clock = clock.start()
        self.addCleanup(clock.stop)

    def pipeline(self, recipe='rr-b'):
        return SyntheticPipeline(Path(tempfile.mkdtemp(dir=self.root)), recipe)

    def assert_stopped(self, p, reason, **kwargs):
        with self.assertRaisesRegex(Rejected, reason):
            p.run(**kwargs)
        self.assertIsNone(p.store.get(p.target.destination))
        self.assertFalse(list(p.root.glob('.alice-wav-*')))
        for sid, raw in p.original.items():
            self.assertEqual(p.paths[sid].read_bytes(), raw)

    def test_complete_and_reproducible_both_branches(self):
        for recipe, stem in (('rr-b', 'rr-B'), ('k-e', 'k-E')):
            first = None
            for _ in range(2):
                p = self.pipeline(recipe)
                result = p.run()
                self.assertIs(result, p.store.get(p.target.destination))
                self.assertIsNot(p.fresh, p.authorization)
                self.assertEqual(p.fresh.decision.status, gate.Status.ADMISSIBLE)
                self.assertEqual(p.fresh.decision.operation, p.route.operation)
                self.assertEqual(p.fresh.policy.route, p.route)
                self.assertEqual(result.candidate_id, p.route.operation.candidate_id)
                self.assertEqual(result.attempt_id, p.route.operation.attempt_id)
                self.assertEqual(result.branch, p.target.branch)
                self.assertEqual(result.frames, 8)
                op = p.route.operation
                self.assertEqual((op.sample_rate, op.channels, op.frame_count), (44100, ('L', 'R'), 8))
                self.assertEqual(op.mix.sha256, p.digests['mix'])
                for step in op.steps:
                    for term in step.operands:
                        self.assertEqual(term.source.sha256, p.digests[term.source.id])
                        self.assertEqual(term.source.immutable_ref, 'fixture:' + term.source.id)
                self.assertEqual(result.sha256, p.prepared.expected_sha256)
                self.assertEqual(result.content, b''.join(b for _, b in p.prepared.blocks))
                expected = b''.join(struct.pack('<ff', ml-sl, mr-sr)
                                    for (ml, mr), (sl, sr) in zip(*(struct.iter_unpack('<ff', read_wav(p.paths[sid],
                                        expected_sha256=p.digests[sid]).data) for sid in ('mix', stem))))
                self.assertTrue(all(l != r for l, r in struct.iter_unpack('<ff', expected)))
                self.assertEqual(result.content, expected)
                self.assertEqual(hashlib.sha256(result.content).hexdigest(), result.sha256)
                if first is not None:
                    self.assertEqual((result.content, result.sha256), first)
                first = result.content, result.sha256
                # Independent export/verification in the temp test directory, not the publisher API.
                path = p.root / 'verified.wav'
                written = write_wav(path, result.content, expected_frames=8)
                self.assertEqual(read_wav(path, expected_sha256=written.sha256).data, expected)
                for sid, raw in p.original.items():
                    self.assertEqual(p.paths[sid].read_bytes(), raw)
                self.assertEqual(execute(None, p.fresh, p.route, None, None, None).status, 'ABSTENTION')

    def test_bad_expired_and_revoked_signatures(self):
        def invalid(p):
            a, *tail = p.registry.batch
            p.registry.batch = (replace(a, signature=bytes(64)), *tail)
        def expired(p):
            a, *tail = p.registry.batch
            p.registry.batch = (p.sign(replace(a.claim, expires=150)), *tail)
        def revoked(p):
            p.registry.revoked.add(p.registry.batch[0].signature)
        for change in (invalid, expired, revoked):
            with self.subTest(change=change.__name__):
                p = self.pipeline()
                self.assert_stopped(p, 'authorize.*ABSTENTION', change_registry=change)
                self.assertFalse(p.sink.sessions)

    def test_gate_abstention_conflict_and_wrong_scope(self):
        def incomplete(p):
            p.registry.batch = ()
        def conflict(p):
            a = p.registry.batch[0].claim
            p.registry.batch += (p.sign(replace(a, evidence=replace(a.evidence, finding=gate.Finding.VIOLATION))),)
        def wrong_scope(p):
            a, *tail = p.registry.batch
            op = replace(a.claim.evidence.operation, attempt_id='wrong')
            p.registry.batch = (p.sign(replace(a.claim, evidence=replace(a.claim.evidence, operation=op))), *tail)
        for change in (incomplete, conflict, wrong_scope):
            p = self.pipeline()
            self.assert_stopped(p, 'authorize.*ABSTENTION', change_registry=change)
            if change is conflict:
                self.assertTrue(p.outcome.decision.conflicts)
            if change is wrong_scope:
                self.assertTrue(p.outcome.decision.ignored_evidence)

    def test_revalidation_before_and_during_execution(self):
        def revoke(p):
            p.registry.revoked.add(p.registry.batch[0].signature)
        self.assert_stopped(self.pipeline(), 'revalidate.*ABSTENTION', after_authorize=revoke)
        p = self.pipeline()
        result = p.run(during_read=revoke)
        self.assertIs(result, p.store.get(p.target.destination))
        self.assertIsNone(p.host.authorize(p.route).authorization)
        self.assertIsNone(p.host.revalidate(p.fresh, p.route).authorization)
        p = self.pipeline()
        def revoke_after_calculation(output):
            revoke(p)
            return output
        self.assertIsInstance(p.run(change_output=revoke_after_calculation), PublishedArtifact)
        self.assertIsNone(p.host.authorize(p.route).authorization)

    def test_live_reference_changes_do_not_replace_verified_snapshot(self):
        p = self.pipeline()

        def redirect(pipeline):
            pipeline.paths['mix'] = pipeline.paths['rr-B']
            pipeline.registry.sources['mix'] = pipeline.registry.sources['rr-B']

        result = p.run(during_read=redirect)
        self.assertEqual(struct.unpack_from('<ff', result.content), (-1.0, -3.0))
        self.assertIsNone(p.host.authorize(p.route).authorization)

    def test_rejects_substituted_samples_and_channel_swap(self):
        original = executor_fixtures.MemorySource.blocks
        for swap in (False, True):
            with self.subTest(swap=swap):
                p = self.pipeline()

                def altered(source, artifact):
                    for block in original(source, artifact):
                        frames = tuple((r, l) if swap else (l+10, r) for l, r in block.frames)
                        yield replace(block, frames=frames)

                with patch.object(executor_fixtures.MemorySource, 'blocks', altered):
                    self.assert_stopped(p, 'execute.*ABSTENTION')
                self.assertTrue(p.sink.sessions[0].aborted)

    def test_rejects_rehashed_output_and_changed_attempt(self):
        def forged_bytes(output):
            content = struct.pack('<ff', 42.0, -42.0) * output.receipt.frames
            return replace(output, blocks=((0, content),),
                           expected_sha256=hashlib.sha256(content).hexdigest())

        def different_attempt(output):
            operation = replace(output.route.operation, attempt_id='other-attempt')
            return replace(output, route=replace(output.route, operation=operation))

        for substitution in (forged_bytes, different_attempt):
            with self.subTest(substitution=substitution.__name__):
                self.assert_stopped(self.pipeline(), 'publish.*differs', change_output=substitution)

    def test_incompatible_or_changed_input(self):
        for incompatible in (False, True):
            p = self.pipeline()
            path = p.paths['mix']
            data = bytearray(path.read_bytes())
            if incompatible:
                struct.pack_into('<I', data, 24, 48000)
                p.digests['mix'] = hashlib.sha256(data).hexdigest()
            else:
                data[-1] ^= 1
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, '44100' if incompatible else 'SHA-256'):
                p.run()
            self.assertIsNone(p.registry)
            self.assertIsNone(p.store.get(p.target.destination))

    def test_registry_hash_reference_and_output_hash(self):
        for field in ('reference', 'content'):
            def altered(p):
                ref, content = p.registry.sources['mix']
                p.registry.sources['mix'] = (ref + '!', content) if field == 'reference' else (ref, content + b'!')
            self.assert_stopped(self.pipeline(), 'authorize.*ABSTENTION', change_registry=altered)
        self.assert_stopped(self.pipeline(), 'publish.*differs',
                            change_output=lambda o: replace(o, expected_sha256='0'*64))

    def test_existing_destination_preserved_and_fault_cleaned(self):
        p = self.pipeline()
        existing = p.run()
        with self.assertRaisesRegex(Rejected, 'publish.*occupied'):
            p.run()
        self.assertIs(p.store.get(p.target.destination), existing)
        for fault in ('write', 'close', 'commit'):
            p = self.pipeline()
            p.store = SyntheticStore(faults=(fault,))
            self.assert_stopped(p, 'publish.*' + fault)
            self.assertEqual(p.store.failures()[-1].cleanup, 'CLEANED')

    def test_execution_error_and_interrupt_cleanup(self):
        for error in (OSError('read failed'), KeyboardInterrupt()):
            p = self.pipeline()
            def fail(p):
                if p.sink.sessions[0].parts:
                    raise error
            if isinstance(error, Exception):
                self.assert_stopped(p, 'execute.*ABSTENTION', during_read=fail)
            else:
                with self.assertRaises(KeyboardInterrupt):
                    p.run(during_read=fail)
            self.assertTrue(p.sink.sessions[0].aborted)
            self.assertFalse(p.sink.sessions[0].parts)
            self.assertIsNone(p.store.get(p.target.destination))

    def test_publication_interrupt_and_retry(self):
        p = self.pipeline()
        p.store = SyntheticStore(faults=('interrupt:commit',))
        with self.assertRaises(KeyboardInterrupt):
            p.run()
        self.assertIsNone(p.store.get(p.target.destination))
        self.assertEqual(p.store.failures()[-1].cleanup, 'CLEANED')
        p.store.faults = frozenset()
        self.assertIsInstance(p.run(), PublishedArtifact)
