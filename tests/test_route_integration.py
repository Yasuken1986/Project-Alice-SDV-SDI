"""Integration of host-provided, generated WAV bytes. No musical inputs."""
from dataclasses import replace
import hashlib
import struct
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from alice_sdv_sdi.branch_coordinator import BranchPolicy
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.numeric_executor import execute
from alice_sdv_sdi.publication import BranchTarget, PublicationFailure, SyntheticStore
from alice_sdv_sdi.route_integration import RouteIntegrationError, _run_synthetic_route
from alice_sdv_sdi.trusted_host import Claim, SignedClaim, TrustedHost, signing_bytes
from alice_sdv_sdi import wav_adapter
from alice_sdv_sdi.wav_adapter import _header
from test_branch_coordinator import evidence
from test_m1_binding import host_result
import test_route_adapter as route_fixtures
from test_trusted_host import Registry


class RouteIntegrationTests(unittest.TestCase):
    def fixture(self, recipe):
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
            raw = _header(len(data)) + data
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
        decode = wav_adapter._decode

        def revoke_on_decode(raw, frames):
            registry.revoked.add(registry.batch[0].signature)
            return decode(raw, frames)

        with patch.object(wav_adapter, '_decode', side_effect=revoke_on_decode):
            with self.assertRaisesRegex(RouteIntegrationError, 'authorization unavailable or stale'):
                _run_synthetic_route(route, TrustedHost(registry), target, store)
        self.assertIsNone(store.get(target.destination))

    def test_public_execute_stays_closed(self):
        self.assertEqual(execute(None, None, None, None, None, None).status, 'ABSTENTION')
