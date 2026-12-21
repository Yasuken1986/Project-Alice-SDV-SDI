"""Integration of host-provided, generated WAV bytes. No musical inputs."""
from dataclasses import replace
import hashlib
import io
import struct
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import soundfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from alice_sdv_sdi.compatibility_gate import Artifact
from alice_sdv_sdi.branch_coordinator import BranchPolicy
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.numeric_executor import execute
from alice_sdv_sdi.publication import BranchTarget, PublicationFailure, SyntheticStore, publish
from alice_sdv_sdi.route_integration import (BLOCK_FRAMES, MAX_INPUT_BYTES, RouteIntegrationError,
                                              _AudioSource, _WavStaging, _run_synthetic_route)
from alice_sdv_sdi.trusted_host import Claim, SignedClaim, TrustedHost, signing_bytes
from alice_sdv_sdi.wav_adapter import _header
from test_branch_coordinator import evidence
from test_m1_binding import host_result
import test_route_adapter as route_fixtures
from test_trusted_host import Registry


class RouteIntegrationTests(unittest.TestCase):
    def fixture(self, recipe, overrides=None):
        helper = route_fixtures.RouteAdapterTest()
        helper.setUp()
        declarations = (helper.manifest['mix'], *(s['artifact'] for s in helper.manifest['stems']))
        sources, records = {}, {}
        samples = {
            'mix': (8, -10), 'rr-B': (2, -3), 'rr-A': (4, -6),
            'rr-D': (1, -2), 'k-E': (3, -8), 'k-C': (2, -1), 'k-D': (1, -3),
        }
        for item in declarations:
            sid = item['source_id']
            pair = samples.get(sid, (1, -1))
            data = struct.pack('<ff', *pair) * 8
            raw = (overrides or {}).get(sid, _header(len(data)) + data)
            digest = hashlib.sha256(raw).hexdigest()
            item['sha256'] = item['m1']['sha256'] = digest
            records[sid] = replace(host_result(sid), sha256=digest)
            sources[sid] = (item['location'], raw)
        binding = bind_m1_results(helper.manifest, records)
        self.assertFalse(binding.diagnostics)
        plan, host_route = helper.fixture(recipe, binding)
        route = helper.invoke(plan, host_route, binding=binding)
        policy = BranchPolicy(route.plan.recipe.engine, route, 'fixture-policy', 'synthetic-only',
                              allow_alternative=True)
        key = Ed25519PrivateKey.generate()
        registry = Registry(policy, key)
        registry.sources = sources
        claims = (Claim('lab', 100, 200, item) for item in evidence(route.operation))
        registry.batch = tuple(SignedClaim(c, key.sign(signing_bytes(c))) for c in claims)
        clock = patch('alice_sdv_sdi.trusted_host.time.time_ns', return_value=150_000_000_000)
        clock.start()
        self.addCleanup(clock.stop)
        return route, registry, BranchTarget(route.operation.engine, 'fixture:destination')

    def test_three_routes_publish_exact_asymmetric_float32(self):
        for recipe, pair in (('rr-b', (6, -7)), ('rr-a-minus-d', (5, -6)), ('k-e', (5, -2))):
            with self.subTest(recipe=recipe):
                route, registry, target = self.fixture(recipe)
                store = SyntheticStore()
                host = TrustedHost(registry)
                result = _run_synthetic_route(route, host, target, store)
                self.assertIs(result, store.get(target.destination))
                self.assertEqual(result.content, struct.pack('<ff', *pair) * 8)
                self.assertEqual(result.sha256, hashlib.sha256(result.content).hexdigest())
                self.assertEqual(result.wav_sha256, hashlib.sha256(result.wav_bytes).hexdigest())
                with soundfile.SoundFile(io.BytesIO(result.wav_bytes)) as exported:
                    self.assertEqual((exported.format, exported.subtype, exported.channels,
                                      exported.samplerate, exported.frames), ('WAV', 'FLOAT', 2, 44100, 8))
                    self.assertEqual(bytes(exported.buffer_read(8, dtype='float32')), result.content)
                self.assertEqual(result.attempt_id, route.operation.attempt_id)
                self.assertEqual(result.recipe_revision, route.operation.recipe_revision)
                self.assertEqual(result.branch, target.branch)
                self.assertEqual(result.domain, 'SYNTHETIC')
                self.assertIsInstance(_run_synthetic_route(route, host, target, store), PublicationFailure)
                self.assertIs(result, store.get(target.destination))

    def test_karaoke_derived_route_is_disabled_even_with_fixture_signatures(self):
        route, registry, target = self.fixture('k-c-plus-d')
        store = SyntheticStore()
        with patch.object(registry, 'artifact', side_effect=AssertionError('must not request WAVs')):
            with self.assertRaisesRegex(RouteIntegrationError, 'signs not confirmed'):
                _run_synthetic_route(route, TrustedHost(registry), target, store)
        self.assertIsNone(store.get(target.destination))

    def test_altered_artifact_or_revoked_evidence_cannot_publish(self):
        for reason in ('hash', 'reference', 'revoked'):
            route, registry, target = self.fixture('rr-a-minus-d')
            store = SyntheticStore()
            ref, raw = registry.sources['rr-D']
            if reason == 'hash':
                registry.sources['rr-D'] = ref, raw[:-1] + bytes([raw[-1] ^ 1])
            elif reason == 'reference':
                registry.sources['rr-D'] = ref + 'changed', raw
            else:
                registry.revoked.add(registry.batch[0].signature)
            with self.subTest(reason=reason), self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
                _run_synthetic_route(route, TrustedHost(registry), target, store)
            self.assertIsNone(store.get(target.destination))

    def test_revocation_after_loading_wav_stops_before_calculation(self):
        route, registry, target = self.fixture('rr-b')
        store = SyntheticStore()
        load = _AudioSource.__init__

        def revoke_on_load(source, *args):
            load(source, *args)
            registry.revoked.add(registry.batch[0].signature)

        with patch.object(_AudioSource, '__init__', revoke_on_load):
            with self.assertRaisesRegex(RouteIntegrationError, 'authorization unavailable or stale'):
                _run_synthetic_route(route, TrustedHost(registry), target, store)
        self.assertIsNone(store.get(target.destination))

    def test_direct_flac_and_wav_depths_keep_precision_until_export(self):
        for container, subtype, pair in (
                ('FLAC', 'PCM_16', (-0.25, 0.5)), ('FLAC', 'PCM_24', (-0.25, 0.5)),
                ('WAV', 'PCM_16', (0.25, -0.5)), ('WAV', 'PCM_24', (0.25, -0.5)),
                ('WAV', 'PCM_32', (1 - 2**-31, -1 + 2**-30)),
                ('WAV', 'DOUBLE', (1 + 2**-40, -1 - 2**-39))):
            with self.subTest(container=container, subtype=subtype):
                mix, stem = io.BytesIO(), io.BytesIO()
                soundfile.write(mix, [pair] * 8, 44100, format=container, subtype=subtype)
                soundfile.write(stem, [(1.0, -1.0)] * 8, 44100, format='WAV', subtype='FLOAT')
                route, registry, target = self.fixture('rr-b', {'mix': mix.getvalue(), 'rr-B': stem.getvalue()})
                result = _run_synthetic_route(route, TrustedHost(registry), target, SyntheticStore())
                self.assertEqual(result.content, struct.pack('<ff', pair[0]-1, pair[1]+1) * 8)

    def test_final_wav_subtype_and_no_extra_signal_change(self):
        stream = io.BytesIO()
        output = _WavStaging(stream, 2)
        samples = (1.234567891, -3.125, 2**-31, -0.0)
        output.begin()
        output.write(0, struct.pack('<dddd', *samples))
        output.finish()
        self.assertEqual(output.output(), ((0, struct.pack('<ffff', *samples)),))
        stream.seek(0)
        with soundfile.SoundFile(stream) as wav:
            self.assertEqual((wav.format, wav.subtype, wav.channels, wav.samplerate, wav.frames),
                             ('WAV', 'FLOAT', 2, 44100, 2))
            self.assertEqual(bytes(wav.buffer_read(2, dtype='float32')), struct.pack('<ffff', *samples))

    def test_publication_rejects_a_changed_wav_digest(self):
        route, registry, target = self.fixture('rr-b')
        store = SyntheticStore()

        def alter(output, target, store):
            return publish(replace(output, expected_wav_sha256='0' * 64), target, store)

        with patch('alice_sdv_sdi.route_integration.publish', side_effect=alter):
            failure = _run_synthetic_route(route, TrustedHost(registry), target, store)
        self.assertIsInstance(failure, PublicationFailure)
        self.assertEqual(failure.reason, 'synthetic WAV hash mismatch')
        self.assertIsNone(store.get(target.destination))

    def test_input_limit_before_decode(self):
        raw = bytes(MAX_INPUT_BYTES + 1)
        artifact = Artifact('mix', '0'*64, 'fixture:mix')
        registry = SimpleNamespace(artifact=lambda sid: (artifact.immutable_ref, raw))
        with self.assertRaisesRegex(RouteIntegrationError, '100 MB'):
            _AudioSource({'mix': artifact}, registry, 8)

    def test_wrong_mix_geometry_does_not_publish(self):
        for container, rate, pair, frames in (
                ('WAV', 48000, (0.25, -0.5), 8), ('FLAC', 44100, (0.25,), 8),
                ('FLAC', 44100, (0.25, -0.5), 7)):
            with self.subTest(container=container, rate=rate, channels=len(pair), frames=frames):
                mix = io.BytesIO()
                soundfile.write(mix, [pair] * frames, rate, format=container, subtype='PCM_16')
                route, registry, target = self.fixture('rr-b', {'mix': mix.getvalue()})
                store = SyntheticStore()
                with self.assertRaisesRegex(RouteIntegrationError, 'execution refused'):
                    _run_synthetic_route(route, TrustedHost(registry), target, store)
                self.assertIsNone(store.get(target.destination))

    def test_decoded_windows_stay_bounded(self):
        frames = 256 * 1024
        data = struct.pack('<ff', 0.125, -0.25) * frames
        raw = _header(len(data)) + data
        artifact = Artifact('mix', hashlib.sha256(raw).hexdigest(), 'fixture:mix')
        registry = SimpleNamespace(artifact=lambda sid: (artifact.immutable_ref, raw))
        source = _AudioSource({'mix': artifact}, registry, frames)
        end = 0
        tracemalloc.start()
        try:
            for block in source.blocks(artifact):
                self.assertEqual(block.start, end)
                self.assertLessEqual(len(block.frames), BLOCK_FRAMES)
                self.assertEqual(block.frames[0], (0.125, -0.25))
                end = block.end
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(end, frames)
        self.assertLess(peak, len(raw))

    def test_public_execute_stays_closed(self):
        self.assertEqual(execute(None, None, None, None, None, None).status, 'ABSTENTION')
