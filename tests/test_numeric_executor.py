"""Synthetic in-memory executor tests; the host is not an authentic verifier."""
from dataclasses import replace
import math
import struct
import unittest
from unittest.mock import patch

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi import engines as motor
from alice_sdv_sdi.branch_coordinator import BranchCoordinator
from alice_sdv_sdi.numeric_executor import Block, _simulate, execute
import test_branch_coordinator as coordinator_fixtures


class MemorySource:
    def __init__(self, op, chunks=None, values=None):
        self.artifacts = {term.source.id: term.source for step in op.steps for term in step.operands
                          if type(term.source) is gate.Artifact}
        seed = {'rr-B': 1, 'rr-A': 2, 'rr-D': 3, 'k-E': 4, 'k-C': 5, 'k-D': 6}
        self.values = values or {name: tuple((float(i + 10), float(i + 30)) if name == 'mix'
                            else (float(i + seed[name]), float(i + seed[name] + 1)) for i in range(op.frame_count))
                            for name in self.artifacts}
        self.chunks = chunks or {name: (op.frame_count,) for name in self.artifacts}
        self.overrides = {}
        self.identities = dict(self.artifacts)
        self.calls = {}

    def identity(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1
        return self.identities[name]

    def blocks(self, artifact):
        if artifact.id in self.overrides:
            yield from self.overrides[artifact.id]
            return
        start = 0
        for length in self.chunks[artifact.id]:
            end = start + length
            yield Block(artifact, start, end, 44100, ('L', 'R'), self.values[artifact.id][start:end])
            start = end


class MemorySession:
    def __init__(self):
        self.parts = []
        self.complete = False
        self.aborted = False

    def write(self, start, frames):
        self.parts.append((start, frames))

    def finish(self):
        self.complete = True

    def abort(self):
        self.parts.clear()
        self.aborted = True
        self.complete = False

    def frames(self):
        data = b''.join(part for _, part in self.parts)
        return tuple(struct.iter_unpack('<ff', data))


class MemorySink:
    def __init__(self):
        self.sessions = []
        self.other_data = ['unrelated']

    def begin(self):
        session = MemorySession()
        self.sessions.append(session)
        return session


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.fixture = coordinator_fixtures.BranchCoordinatorTest()
        self.fixture.setUp()

    def setup_route(self, name='rr-b'):
        f = self.fixture
        f.admit(name)
        route = f.routes[name]
        policy = f.policy(name, alternate=name in ('rr-a-minus-d', 'k-c-plus-d'))
        authorization = f.coordinator.authorize(route, policy).authorization
        self.assertIsNotNone(authorization)
        return route, policy, authorization

    def run_route(self, name='rr-b', *, source=None, sink=None, cancelled=lambda: False):
        route, policy, auth = self.setup_route(name)
        source = source or MemorySource(route.operation)
        sink = sink or MemorySink()
        result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink, cancelled=cancelled)
        return result, source, sink

    def test_four_formulas_and_independent_stereo(self):
        for name in ('rr-b', 'rr-a-minus-d', 'k-e', 'k-c-plus-d'):
            with self.subTest(recipe=name):
                result, source, sink = self.run_route(name)
                self.assertEqual((result.status, result.frames, result.domain), ('SYNTHETIC_COMPLETE', 8, 'SYNTHETIC'))
                expected = []
                for index in range(8):
                    mix = source.values['mix'][index]
                    if name == 'rr-b':
                        estimate = source.values['rr-B'][index]
                    elif name == 'k-e':
                        estimate = source.values['k-E'][index]
                    elif name == 'rr-a-minus-d':
                        estimate = tuple(a - d for a, d in zip(source.values['rr-A'][index], source.values['rr-D'][index]))
                    else:
                        estimate = tuple(c + d for c, d in zip(source.values['k-C'][index], source.values['k-D'][index]))
                    expected.append(tuple(m - e for m, e in zip(mix, estimate)))
                self.assertEqual(sink.sessions[0].frames(), tuple(expected))
                self.assertNotEqual(expected[0][0], expected[0][1])

    def test_two_steps_keep_parenthesized_float64_order(self):
        for name in ('rr-a-minus-d', 'k-c-plus-d'):
            with self.subTest(recipe=name):
                route, policy, auth = self.setup_route(name)
                source = MemorySource(route.operation)
                for key in source.values:
                    value = 1.0 if key == 'mix' else float(2**53)
                    if name == 'k-c-plus-d' and key == 'k-D':
                        value = -value
                    source.values[key] = ((value, -value),) * 8
                sink = MemorySink()
                result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink)
                self.assertEqual(result.status, 'SYNTHETIC_COMPLETE')
                self.assertEqual(sink.sessions[0].frames(), ((1.0, -1.0),) * 8)

    def test_variable_partitions_and_zero_cancellation(self):
        route, policy, auth = self.setup_route('rr-b')
        whole, partial = MemorySource(route.operation), MemorySource(route.operation)
        partial.chunks = {'mix': (1, 3, 4), 'rr-B': (2, 1, 2, 3)}
        outputs = []
        for source in (whole, partial):
            sink = MemorySink()
            self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).frames, 8)
            outputs.append(sink.sessions[0].frames())
        self.assertEqual(*outputs)
        partial.values['rr-B'] = partial.values['mix']
        sink = MemorySink()
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, partial, sink).status, 'SYNTHETIC_COMPLETE')
        self.assertEqual(sink.sessions[0].frames(), ((0.0, 0.0),) * 8)

    def test_bad_continuity_geometry_and_truncation(self):
        route, policy, auth = self.setup_route()
        base = MemorySource(route.operation)
        artifact = base.artifacts['rr-B']
        valid = Block(artifact, 0, 4, 44100, ('L', 'R'), base.values['rr-B'][:4])
        for blocks in (
            (valid, replace(valid, start=5, end=8, frames=valid.frames[:3])),
            (valid, replace(valid, start=3, end=7)),
            (valid, valid),
            (replace(valid, start=4, end=8), valid),
            (valid,),
            (replace(valid, channels=('R', 'L')),),
            (replace(valid, sample_rate=48000),),
        ):
            with self.subTest(blocks=blocks):
                source, sink = MemorySource(route.operation), MemorySink()
                source.overrides['rr-B'] = blocks
                result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink)
                self.assertEqual(result.status, 'ABSTENTION')
                self.assertTrue(sink.sessions[0].aborted)
                self.assertEqual(sink.sessions[0].parts, [])
                self.assertFalse(sink.sessions[0].complete)

    def test_identity_hash_and_source_changes_are_rejected(self):
        route, policy, auth = self.setup_route()
        for field in ('id', 'sha256', 'immutable_ref'):
            with self.subTest(field=field):
                source, sink = MemorySource(route.operation), MemorySink()
                source.identities['rr-B'] = replace(source.artifacts['rr-B'], **{field: 'changed'})
                self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'ABSTENTION')
                self.assertTrue(sink.sessions[0].aborted)
        source, sink = MemorySource(route.operation), MemorySink()
        original = source.identity
        def changing(name):
            item = original(name)
            return replace(item, sha256='changed') if name == 'rr-B' and source.calls[name] > 1 else item
        source.identity = changing
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'ABSTENTION')
        self.assertTrue(sink.sessions[0].aborted)
        source, sink = MemorySource(route.operation), MemorySink()
        bad = replace(source.artifacts['rr-B'], id='another')
        source.overrides['rr-B'] = (Block(bad, 0, 8, 44100, ('L', 'R'), source.values['rr-B']),)
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'ABSTENTION')
        source, sink = MemorySource(route.operation), MemorySink()
        def changed_at_eof(artifact):
            yield Block(artifact, 0, 8, 44100, ('L', 'R'), source.values[artifact.id])
            if artifact.id == 'rr-B':
                source.identities[artifact.id] = replace(artifact, sha256='changed')
        source.blocks = changed_at_eof
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'ABSTENTION')
        self.assertTrue(sink.sessions[0].aborted)

    def test_nonfinite_overflow_and_float32_boundary(self):
        route, policy, auth = self.setup_route()
        for value in (math.nan, math.inf, -math.inf, 3.5e38, 1e308, 1e-50):
            with self.subTest(value=value):
                source, sink = MemorySource(route.operation), MemorySink()
                source.values['mix'] = ((value, 0.0),) * 8
                source.values['rr-B'] = ((0.0, 0.0),) * 8
                self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'ABSTENTION')
                self.assertTrue(sink.sessions[0].aborted)
        source, sink = MemorySource(route.operation), MemorySink()
        limit = float.fromhex('0x1.fffffep+127')
        source.values['mix'] = ((limit, -limit),) * 8
        source.values['rr-B'] = ((0.0, 0.0),) * 8
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'SYNTHETIC_COMPLETE')
        self.assertEqual(sink.sessions[0].frames()[0], (limit, -limit))
        source.values['mix'] = ((2.0 ** -149, -(2.0 ** -149)),) * 8
        sink = MemorySink()
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, source, sink).status, 'SYNTHETIC_COMPLETE')
        self.assertEqual(sink.sessions[0].frames()[0], (2.0 ** -149, -(2.0 ** -149)))

    def test_cancel_and_failure_discard_only_owned_staging(self):
        route, policy, auth = self.setup_route()
        source, sink = MemorySource(route.operation), MemorySink()
        source.chunks = {'mix': (2, 6), 'rr-B': (2, 6)}
        count = iter((False, True))
        result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink, cancelled=lambda: next(count))
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertTrue(sink.sessions[0].aborted)
        self.assertEqual(sink.sessions[0].parts, [])
        self.assertEqual(sink.other_data, ['unrelated'])

    def test_source_failure_cleans_up_and_does_not_open_files(self):
        route, policy, auth = self.setup_route()
        source, sink = MemorySource(route.operation), MemorySink()
        source.chunks = {'mix': (2, 6), 'rr-B': (2, 6)}
        original = source.blocks
        def interrupted(artifact):
            iterator = original(artifact)
            yield next(iterator)
            raise OSError('simulated read failure')
        source.blocks = interrupted
        with patch('builtins.open', side_effect=AssertionError('file access forbidden')):
            result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink)
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertTrue(sink.sessions[0].aborted)
        self.assertEqual(sink.sessions[0].parts, [])

    def test_keyboard_interrupt_during_block_read_aborts_owned_staging(self):
        route, policy, auth = self.setup_route()
        source, sink = MemorySource(route.operation), MemorySink()
        source.chunks = {'mix': (2, 6), 'rr-B': (2, 6)}
        original_blocks = source.blocks
        interruption = KeyboardInterrupt()

        def interrupted(artifact):
            yield next(original_blocks(artifact))
            self.assertTrue(sink.sessions[0].parts)
            raise interruption

        source.blocks = interrupted
        with self.assertRaises(KeyboardInterrupt) as caught:
            _simulate(self.fixture.coordinator, auth, route, policy, source, sink)
        self.assertIs(caught.exception, interruption)
        self.assertTrue(sink.sessions[0].aborted)
        self.assertFalse(sink.sessions[0].complete)
        self.assertEqual(sink.sessions[0].parts, [])
        self.assertEqual(sink.other_data, ['unrelated'])

    def test_process_interruption_in_cancellation_callback_aborts_owned_staging(self):
        route, policy, auth = self.setup_route()
        for kind in (KeyboardInterrupt, SystemExit, GeneratorExit):
            with self.subTest(kind=kind.__name__):
                source, sink = MemorySource(route.operation), MemorySink()
                source.chunks = {'mix': (2, 6), 'rr-B': (2, 6)}
                interruption = kind()

                def cancelled():
                    if sink.sessions[0].parts:
                        raise interruption
                    return False

                with self.assertRaises(kind) as caught:
                    _simulate(self.fixture.coordinator, auth, route, policy, source, sink,
                              cancelled=cancelled)
                self.assertIs(caught.exception, interruption)
                self.assertTrue(sink.sessions[0].aborted)
                self.assertFalse(sink.sessions[0].complete)
                self.assertEqual(sink.sessions[0].parts, [])
                self.assertEqual(sink.other_data, ['unrelated'])

    def test_cleanup_failure_does_not_replace_process_interruption(self):
        route, policy, auth = self.setup_route()
        for cleanup_error in (OSError('abort failed'), SystemExit('abort interrupted')):
            with self.subTest(cleanup=type(cleanup_error).__name__):
                source, sink = MemorySource(route.operation), MemorySink()
                source.chunks = {'mix': (2, 6), 'rr-B': (2, 6)}
                interruption = KeyboardInterrupt()

                def cancelled():
                    if sink.sessions[0].parts:
                        raise interruption
                    return False

                with patch.object(MemorySession, 'abort', side_effect=cleanup_error) as abort:
                    with self.assertRaises(KeyboardInterrupt) as caught:
                        _simulate(self.fixture.coordinator, auth, route, policy, source, sink,
                                  cancelled=cancelled)
                    abort.assert_called_once_with()
                self.assertIs(caught.exception, interruption)
                self.assertIs(caught.exception.__cause__, cleanup_error)
                self.assertFalse(sink.sessions[0].complete)
                self.assertEqual(sink.other_data, ['unrelated'])

    def test_authorization_is_scoped_and_revalidated(self):
        route, policy, auth = self.setup_route()
        cases = [
            (self.fixture.coordinator, None, route, policy),
            (BranchCoordinator(service=self.fixture.host), auth, route, policy),
            (self.fixture.coordinator, auth, replace(route, operation=replace(route.operation, attempt_id='other')), policy),
            (self.fixture.coordinator, auth, route, replace(policy, revision='new')),
            (self.fixture.coordinator, auth, self.fixture.routes['k-e'], self.fixture.policy('k-e')),
        ]
        for coordinator, permit, current, current_policy in cases:
            with self.subTest(permit=permit, current=current.operation.attempt_id):
                sink = MemorySink()
                result = _simulate(coordinator, permit, current, current_policy, MemorySource(current.operation), sink)
                self.assertEqual(result.status, 'ABSTENTION')
                self.assertEqual(sink.sessions, [])
        self.fixture.host.revoked.add(self.fixture.host.records[route.operation][0].id)
        sink = MemorySink()
        self.assertEqual(_simulate(self.fixture.coordinator, auth, route, policy, MemorySource(route.operation), sink).status, 'ABSTENTION')
        self.assertEqual(sink.sessions, [])

    def test_revocation_during_execution_blocks_only_next_attempt(self):
        route, policy, auth = self.setup_route()
        source, sink = MemorySource(route.operation), MemorySink()
        revoked = self.fixture.host.records[route.operation][0].id
        def cancel():
            if sink.sessions and sink.sessions[0].parts:
                self.fixture.host.revoked.add(revoked)
            return False
        result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink, cancelled=cancel)
        self.assertEqual(result.status, 'SYNTHETIC_COMPLETE')
        self.assertTrue(sink.sessions[0].complete)
        next_sink = MemorySink()
        next_result = _simulate(self.fixture.coordinator, auth, route, policy, source, next_sink)
        self.assertEqual(next_result.status, 'ABSTENTION')
        self.assertFalse(next_sink.sessions)

    def test_tampered_graph_even_if_test_host_accepts_is_rejected(self):
        route, policy, _ = self.setup_route('rr-a-minus-d')
        first = route.operation.steps[0]
        altered_step = replace(first, operands=(first.operands[0], replace(first.operands[1], sign=1)))
        operation = replace(route.operation, steps=(altered_step, *route.operation.steps[1:]))
        changed = replace(route, operation=operation)
        policy = replace(policy, route=changed)
        self.fixture.host.records[operation] = coordinator_fixtures.evidence(operation)
        permit = self.fixture.coordinator.authorize(changed, policy).authorization
        self.assertIsNotNone(permit)
        sink = MemorySink()
        result = _simulate(self.fixture.coordinator, permit, changed, policy, MemorySource(operation), sink)
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertIn('differs from engine graph', result.reason)
        self.assertEqual(sink.sessions, [])

    def test_reverse_branch_authorization_cannot_be_reused(self):
        route, policy, auth = self.setup_route('k-e')
        other, other_policy, _ = self.setup_route('rr-b')
        sink = MemorySink()
        result = _simulate(self.fixture.coordinator, auth, other, other_policy,
                           MemorySource(other.operation), sink)
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertEqual(sink.sessions, [])

    def test_public_api_cannot_use_test_authorization_or_sources(self):
        route, policy, auth = self.setup_route()
        sink = MemorySink()
        result = execute(self.fixture.coordinator, auth, route, policy, MemorySource(route.operation), sink)
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertEqual(sink.sessions, [])

    def test_successful_simulation_has_no_file_io(self):
        route, policy, auth = self.setup_route()
        source, sink = MemorySource(route.operation), MemorySink()
        with patch('builtins.open', side_effect=AssertionError('file access forbidden')):
            result = _simulate(self.fixture.coordinator, auth, route, policy, source, sink)
        self.assertEqual(result.status, 'SYNTHETIC_COMPLETE')
        self.assertTrue(sink.sessions[0].complete)

    def test_real_m1_representation_cannot_use_simulation_core(self):
        route, policy, auth = self.setup_route()
        candidate = route.plan.candidate
        stem = candidate.stems[0]
        read = stem.artifact.read
        modified = replace(stem, artifact=replace(stem.artifact, read=replace(
            read, info=replace(read.info, container='WAV'))))
        candidate = replace(candidate, stems=(modified,))
        changed_plan = motor.operations_for(route.plan.recipe.engine,
                                            candidate.origin.run, candidate)
        changed = replace(route, plan=changed_plan)
        changed_policy = replace(policy, route=changed)
        permit = self.fixture.coordinator.authorize(changed, changed_policy).authorization
        self.assertIsNotNone(permit)  # Test host is deliberately not a security authority.
        sink = MemorySink()
        result = _simulate(self.fixture.coordinator, permit, changed, changed_policy,
                           MemorySource(changed.operation), sink)
        self.assertEqual(result.status, 'ABSTENTION')
        self.assertIn('synthetic M1', result.reason)
        self.assertEqual(sink.sessions, [])


if __name__ == '__main__':
    unittest.main()
