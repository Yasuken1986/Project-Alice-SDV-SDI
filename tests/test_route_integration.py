"""Integration of host-provided, generated WAV bytes. No musical inputs."""
from dataclasses import asdict, replace
import hashlib
import io
import struct
import tracemalloc
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import resource
import unittest
from unittest.mock import patch

import soundfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from mata.streaming import read_audio

from alice_sdv_sdi.compatibility_gate import Artifact
from alice_sdv_sdi.branch_coordinator import BranchPolicy
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.numeric_executor import execute
from alice_sdv_sdi.publication import BranchTarget, _publish_file
from alice_sdv_sdi.route_integration import (BLOCK_FRAMES, RouteIntegrationError,
                                              _AudioSource, _WavStaging, _run_synthetic_route,
                                              run_accredited_route)
from alice_sdv_sdi.trusted_host import MAX_INPUT_BYTES, Claim, SignedClaim, TrustedHost, signing_bytes
from alice_sdv_sdi.wav_adapter import _header
from test_branch_coordinator import evidence
from test_m1_binding import host_result
import test_route_adapter as route_fixtures
from test_trusted_host import Registry


class FileRegistry(Registry):
    @contextmanager
    def open_artifact(self, source_id):
        ref, path = self.sources[source_id]
        with path.open('rb') as stream:
            yield ref, stream

    def artifact(self, source_id):
        raise AssertionError('streaming integration must never request complete bytes')


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class RouteIntegrationTests(unittest.TestCase):
    def fixture(self, recipe, overrides=None, frames=8, *, file_metadata=False):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        helper = route_fixtures.RouteAdapterTest()
        helper.setUp()
        declarations = (helper.manifest['mix'], *(s['artifact'] for s in helper.manifest['stems']))
        sources, records = {}, {}
        samples = {
            'mix': (8, -10), 'rr-B': (2, -3), 'rr-A': (4, -6),
            'rr-D': (1, -2), 'k-E': (3, -8), 'k-C': (2, -1), 'k-D': (4, -6),
        }
        for item in declarations:
            sid = item['source_id']
            pair = samples.get(sid, (1, -1))
            path = root / sid
            if sid in (overrides or {}):
                path.write_bytes(overrides[sid])
            else:
                with path.open('wb') as file:
                    file.write(_header(frames * 8))
                    for start in range(0, frames, BLOCK_FRAMES):
                        file.write(struct.pack('<ff', *pair) * min(BLOCK_FRAMES, frames - start))
            digest = file_hash(path)
            item['sha256'] = item['m1']['sha256'] = digest
            item['m1'].update(expected_frames=frames, completed_frames=frames)
            item['m1']['info']['frames'] = frames
            record = host_result(sid)
            if file_metadata:
                record = read_audio(path, lambda block: None)
                item['m1'] = asdict(record)
                item['m1']['status'] = record.status.value
                records[sid] = record
            else:
                records[sid] = replace(record, sha256=digest, expected_frames=frames,
                                       completed_frames=frames, info=replace(record.info, frames=frames))
            sources[sid] = (item['location'], path)
        binding = bind_m1_results(helper.manifest, records)
        self.assertFalse(binding.diagnostics)
        plan, host_route = helper.fixture(recipe, binding)
        route = helper.invoke(plan, host_route, binding=binding)
        policy = BranchPolicy(route.plan.recipe.engine, route, 'fixture-policy', 'synthetic-only',
                              allow_alternative=True)
        key = Ed25519PrivateKey.generate()
        registry = FileRegistry(policy, key)
        registry.sources = sources
        claims = (Claim('lab', 100, 200, item) for item in evidence(route.operation))
        registry.batch = tuple(SignedClaim(c, key.sign(signing_bytes(c))) for c in claims)
        clock = patch('alice_sdv_sdi.trusted_host.time.time_ns', return_value=150_000_000_000)
        clock.start()
        self.addCleanup(clock.stop)
        return route, registry, BranchTarget(route.operation.engine, str(root / 'result.wav'))

    def test_accredited_file_routes_render_all_frames(self):
        frames = 2 * BLOCK_FRAMES + 7
        for recipe, pair in (('rr-b', (6, -7)), ('rr-a-minus-d', (5, -6)),
                             ('k-e', (5, -2)), ('k-c-plus-d', (2, -3))):
            with self.subTest(recipe=recipe):
                route, registry, target = self.fixture(recipe, frames=frames, file_metadata=True)
                originals = {sid: file_hash(path) for sid, (_, path) in registry.sources.items()}
                host = TrustedHost(registry)
                result = run_accredited_route(route, host, target)
                self.assertEqual((result.domain, result.frames), ('OPERATIONAL', frames))
                self.assertEqual(result.sha256, file_hash(result.path))
                with soundfile.SoundFile(result.path) as audio:
                    self.assertEqual((audio.format, audio.subtype, audio.samplerate, audio.channels),
                                     ('WAV', 'FLOAT', 44100, 2))
                    self.assertEqual(bytes(audio.buffer_read(frames, dtype='float32')),
                                     struct.pack('<ff', *pair) * frames)
                with self.assertRaises(FileExistsError):
                    run_accredited_route(route, host, target)
                self.assertEqual(result.sha256, file_hash(result.path))
                self.assertEqual(originals, {sid: file_hash(path) for sid, (_, path) in registry.sources.items()})
                self.assertFalse(list(result.path.parent.glob('.alice-*')))

    def test_accredited_flac_mix_keeps_channel_and_frame_order(self):
        mix = io.BytesIO()
        pairs = [(0.5, -0.75), (-0.25, 0.125)] * 4
        soundfile.write(mix, pairs, 44100, format='FLAC', subtype='PCM_24')
        route, registry, target = self.fixture('rr-b', {'mix': mix.getvalue()}, file_metadata=True)
        result = run_accredited_route(route, TrustedHost(registry), target)
        with soundfile.SoundFile(result.path) as audio:
            self.assertEqual(bytes(audio.buffer_read(8, dtype='float32')),
                             b''.join(struct.pack('<ff', left - 2, right + 3) for left, right in pairs))

    def test_file_route_rejects_fixture_metadata(self):
        route, registry, target = self.fixture('rr-b')
        with self.assertRaisesRegex(RouteIntegrationError, 'M1 metadata from WAV or FLAC'):
            run_accredited_route(route, TrustedHost(registry), target)
        self.assert_clean(target)

    def test_file_route_needs_fresh_signed_evidence(self):
        for problem in ('absent', 'revoked_after_snapshot', 'policy_changed'):
            with self.subTest(problem=problem):
                route, registry, target = self.fixture('rr-b', file_metadata=True)
                load = _AudioSource.__init__

                def load_then_change(source, *args, **kwargs):
                    load(source, *args, **kwargs)
                    if problem == 'policy_changed':
                        policy = registry.policy(route.operation)
                        registry.policy = lambda _: replace(policy, revision='policy-replaced')
                    else:
                        registry.revoked.add(registry.batch[0].signature)

                if problem == 'absent':
                    registry.batch = ()
                with patch.object(_AudioSource, '__init__', load_then_change):
                    with self.assertRaisesRegex(RouteIntegrationError, 'authorization'):
                        run_accredited_route(route, TrustedHost(registry), target)
                self.assert_clean(target)

    def test_four_routes_publish_exact_asymmetric_float32(self):
        for recipe, pair in (('rr-b', (6, -7)), ('rr-a-minus-d', (5, -6)),
                             ('k-e', (5, -2)), ('k-c-plus-d', (2, -3))):
            with self.subTest(recipe=recipe):
                route, registry, target = self.fixture(recipe)
                host = TrustedHost(registry)
                originals = {sid: file_hash(path) for sid, (_, path) in registry.sources.items()}
                result = _run_synthetic_route(route, host, target)
                self.assertEqual(result.sha256, file_hash(result.path))
                with soundfile.SoundFile(result.path) as exported:
                    self.assertEqual((exported.format, exported.subtype, exported.channels,
                                      exported.samplerate, exported.frames), ('WAV', 'FLOAT', 2, 44100, 8))
                    self.assertEqual(bytes(exported.buffer_read(8, dtype='float32')),
                                     struct.pack('<ff', *pair) * 8)
                self.assertEqual(result.attempt_id, route.operation.attempt_id)
                self.assertEqual(result.branch, target.branch)
                with self.assertRaises(FileExistsError):
                    _run_synthetic_route(route, host, target)
                self.assertEqual(file_hash(result.path), result.sha256)
                self.assertEqual(originals, {sid: file_hash(path) for sid, (_, path) in registry.sources.items()})
                self.assertFalse(list(result.path.parent.glob('.alice-*')))

    def test_karaoke_derived_route_rejects_incompatible_provenance(self):
        route, registry, target = self.fixture('k-c-plus-d')
        candidate = route.plan.candidate
        back, lead = candidate.stems
        wrong_origin = replace(lead.origin, pass_id='another-karaoke-pass')
        invalid_candidate = replace(candidate, stems=(back, replace(lead, origin=wrong_origin)))
        invalid_route = replace(route, plan=replace(route.plan, candidate=invalid_candidate))
        with patch.object(registry, 'open_artifact', side_effect=AssertionError('must not request WAVs')):
            with self.assertRaisesRegex(RouteIntegrationError, 'invalid synthetic route'):
                _run_synthetic_route(invalid_route, TrustedHost(registry), target)
        self.assert_clean(target)

    def test_karaoke_derived_route_rejects_substituted_stem_and_revoked_evidence(self):
        for reason in ('substituted stem', 'revoked'):
            with self.subTest(reason=reason):
                route, registry, target = self.fixture('k-c-plus-d')
                if reason == 'substituted stem':
                    ref, _ = registry.sources['k-D']
                    registry.sources['k-D'] = (ref, registry.sources['rr-D'][1])
                else:
                    registry.revoked.add(registry.batch[0].signature)
                with self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
                    _run_synthetic_route(route, TrustedHost(registry), target)
                self.assert_clean(target)

    def test_altered_artifact_or_revoked_evidence_cannot_publish(self):
        for reason in ('hash', 'reference', 'revoked'):
            route, registry, target = self.fixture('rr-a-minus-d')
            ref, path = registry.sources['rr-D']
            if reason == 'hash':
                with path.open('r+b') as stream:
                    stream.seek(-1, 2)
                    last = stream.read(1)
                    stream.seek(-1, 2)
                    stream.write(bytes([last[0] ^ 1]))
            elif reason == 'reference':
                registry.sources['rr-D'] = ref + 'changed', path
            else:
                registry.revoked.add(registry.batch[0].signature)
            with self.subTest(reason=reason), self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
                _run_synthetic_route(route, TrustedHost(registry), target)
            self.assertFalse(Path(target.destination).exists())

    def test_revocation_after_loading_wav_stops_before_calculation(self):
        route, registry, target = self.fixture('rr-b')
        load = _AudioSource.__init__

        def revoke_on_load(source, *args):
            load(source, *args)
            registry.revoked.add(registry.batch[0].signature)

        with patch.object(_AudioSource, '__init__', revoke_on_load):
            with self.assertRaisesRegex(RouteIntegrationError, 'authorization unavailable or stale'):
                _run_synthetic_route(route, TrustedHost(registry), target)
        self.assertFalse(Path(target.destination).exists())

    def test_execution_reads_pinned_snapshot_after_authorization(self):
        route, registry, target = self.fixture('rr-b')
        begin = _WavStaging.begin

        def change_live_input(staging):
            _, source = registry.sources['mix']
            with source.open('r+b') as stream:
                stream.seek(-64, 2)
                stream.write(struct.pack('<ff', 20, -40) * 8)
            return begin(staging)

        with patch.object(_WavStaging, 'begin', change_live_input):
            result = _run_synthetic_route(route, TrustedHost(registry), target)
        with soundfile.SoundFile(result.path) as output:
            self.assertEqual(bytes(output.buffer_read(8, dtype='float32')),
                             struct.pack('<ff', 6, -7) * 8)
        with self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
            _run_synthetic_route(route, TrustedHost(registry), target)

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
                result = _run_synthetic_route(route, TrustedHost(registry), target)
                with soundfile.SoundFile(result.path) as audio:
                    self.assertEqual(bytes(audio.buffer_read(8, dtype='float32')),
                                     struct.pack('<ff', pair[0]-1, pair[1]+1) * 8)

    def test_publication_rejects_changed_staging(self):
        route, registry, target = self.fixture('rr-b')

        def alter(path, *args):
            with path.open('r+b') as stream:
                stream.seek(-1, 2)
                stream.write(b'\x00')
            return _publish_file(path, *args)

        with patch('alice_sdv_sdi.route_integration._publish_file', side_effect=alter):
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                _run_synthetic_route(route, TrustedHost(registry), target)
        self.assert_clean(target)

    def assert_clean(self, target):
        destination = Path(target.destination)
        self.assertFalse(destination.exists())
        self.assertFalse(list(destination.parent.glob('.alice-*')))

    def test_input_limit_before_decode(self):
        route, registry, target = self.fixture('rr-b')
        with registry.sources['mix'][1].open('r+b') as file:
            file.truncate(MAX_INPUT_BYTES + 1)
        with patch('alice_sdv_sdi.route_integration._reader', side_effect=AssertionError):
            with self.assertRaisesRegex(RouteIntegrationError, 'authorization refused'):
                _run_synthetic_route(route, TrustedHost(registry), target)
        self.assert_clean(target)

    def test_write_failure_interruption_and_link_failure_roll_back(self):
        for fault in ('write', 'interrupt', 'link'):
            with self.subTest(fault=fault):
                route, registry, target = self.fixture('rr-b')
                original = _WavStaging.write

                def fail_after_write(self, start, data):
                    original(self, start, data)
                    raise KeyboardInterrupt if fault == 'interrupt' else OSError('injected write failure')

                if fault == 'link':
                    injection = patch('alice_sdv_sdi.publication.os.link', side_effect=OSError('link failure'))
                    expected = OSError
                else:
                    injection = patch.object(_WavStaging, 'write', fail_after_write)
                    expected = KeyboardInterrupt if fault == 'interrupt' else RouteIntegrationError
                with injection, self.assertRaises(expected):
                    _run_synthetic_route(route, TrustedHost(registry), target)
                self.assert_clean(target)

    def test_wrong_mix_geometry_does_not_publish(self):
        for container, rate, pair, frames in (
                ('WAV', 48000, (0.25, -0.5), 8), ('FLAC', 44100, (0.25,), 8),
                ('FLAC', 44100, (0.25, -0.5), 7)):
            with self.subTest(container=container, rate=rate, channels=len(pair), frames=frames):
                mix = io.BytesIO()
                soundfile.write(mix, [pair] * frames, rate, format=container, subtype='PCM_16')
                route, registry, target = self.fixture('rr-b', {'mix': mix.getvalue()})
                with self.assertRaisesRegex(RouteIntegrationError, 'execution refused'):
                    _run_synthetic_route(route, TrustedHost(registry), target)
                self.assertFalse(Path(target.destination).exists())

    def test_working_memory_is_bounded_through_publication(self):
        peaks = []
        for frames in (8192, 131072):
            route, registry, target = self.fixture('rr-a-minus-d', frames=frames)
            tracemalloc.start()
            try:
                result = _run_synthetic_route(route, TrustedHost(registry), target)
                peaks.append(tracemalloc.get_traced_memory()[1])
            finally:
                tracemalloc.stop()
            self.assertEqual((result.frames, result.sha256), (frames, file_hash(result.path)))
            self.assertFalse(hasattr(result, 'content'))
            self.assertFalse(list(result.path.parent.glob('.alice-*')))
        print(f'\nFull path Python traced peak, 8192/131072 frames: {peaks} bytes')
        self.assertLess(peaks[1], peaks[0] + 512 * 1024)

    @unittest.skipUnless(os.getenv("ALICE_STREAM_RSS_FRAMES"), "isolated RSS benchmark")
    def test_measure_rss_in_fresh_process(self):
        frames = int(os.getenv('ALICE_STREAM_RSS_FRAMES', '0'))
        route, registry, target = self.fixture('rr-a-minus-d', frames=frames)
        result = _run_synthetic_route(route, TrustedHost(registry), target)
        self.assertEqual(result.sha256, file_hash(result.path))
        print(f'\nframes={frames} input={frames * 8 + 58} B per WAV '
              f'ru_maxrss={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB')

    def test_public_execute_stays_closed(self):
        self.assertEqual(execute(None, None, None, None, None, None).status, 'ABSTENTION')
