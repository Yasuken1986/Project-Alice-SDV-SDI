"""File-backed composition for the trusted host and isolated fixtures."""
from __future__ import annotations

import hashlib
from contextlib import ExitStack
from dataclasses import dataclass
import math
import os
import struct
from tempfile import TemporaryFile, TemporaryDirectory
from pathlib import Path

from mata.streaming import Block as MataBlock, _inspect_wav, _reader

from . import compatibility_gate as gate, wav_adapter as wav
from .numeric_executor import Block, _execute_blocks, _graph
from .publication import (BranchTarget, _FileCommit, _add_note_best_effort,
                          _file_destination, _publish_file, _verify_pending_wav, PublishedFile)
from .route_adapter import PreparedRoute
from .audio_integrity import _verify_file


class RouteIntegrationError(ValueError):
    pass


BLOCK_FRAMES = 4096


class _AudioSource:
    def __init__(self, artifacts, registry, frames, stack, directory, expected_info=None):
        self._entries = {}
        self._frames = frames
        self._expected_info = expected_info
        for sid, artifact in artifacts.items():
            snapshot = stack.enter_context(TemporaryFile(mode='w+b', dir=directory))
            size = _verify_file(registry, artifact, snapshot)
            snapshot.flush()
            self._entries[sid] = (artifact, snapshot, size)

    def identity(self, source_id):
        return self._entries[source_id][0]

    def blocks(self, artifact):
        _, stream, size = self._entries[artifact.id]
        with _reader(stream, size, wav_only=False) as (info, read, verify):
            if info.frames != self._frames or (info.channels, info.sample_rate) != (2, wav.RATE):
                raise RouteIntegrationError('audio geometry differs from plan')
            if self._expected_info is not None and info != self._expected_info[artifact.id]:
                raise RouteIntegrationError('decoded input metadata differs from prepared metadata')
            if info.subtype not in ('PCM_16', 'PCM_24', 'PCM_32', 'FLOAT', 'DOUBLE'):
                raise RouteIntegrationError('unsupported input sample format')
            for start in range(0, info.frames, BLOCK_FRAMES):
                count = min(BLOCK_FRAMES, info.frames - start)
                data = read(count)
                if len(data) != count * info.frame_bytes:
                    raise RouteIntegrationError('truncated audio block')
                frames = tuple(MataBlock(start // BLOCK_FRAMES, start, count, wav.RATE,
                                         data, info=info).frames())
                yield Block(artifact, start, start + count, wav.RATE, ('L', 'R'), frames)
            verify()


class _WavStaging:
    """Final WAV writer: receives float64 and rounds only on write."""
    def __init__(self, stream, frames):
        self.stream = stream
        self.frames = frames
        self.wav_digest = hashlib.sha256()
        self.position = 0
        self.offset = None

    def begin(self):
        header = wav._header(self.frames * wav.FRAME_BYTES)
        if self.stream.write(header) != len(header):
            raise OSError('short WAV header write')
        self.wav_digest.update(header)
        return self

    def write(self, start, data):
        if start != self.position:
            raise RouteIntegrationError('discontinuous WAV staging')
        encoded = bytearray()
        for pair in struct.iter_unpack('<dd', data):
            rounded = struct.pack('<ff', *pair)
            if any(not math.isfinite(out) or (original != 0.0 and out == 0.0)
                   for original, out in zip(pair, struct.unpack('<ff', rounded))):
                raise RouteIntegrationError('result not representable in float32')
            encoded.extend(rounded)
        if self.stream.write(encoded) != len(encoded):
            raise OSError('short WAV write')
        self.wav_digest.update(encoded)
        self.position += len(encoded) // wav.FRAME_BYTES

    def finish(self):
        self.stream.flush()
        offset, info = _inspect_wav(self.stream, self.stream.seek(0, 2))
        if (info.subtype, info.bits, info.channels, info.sample_rate, info.frames, self.position) != (
                'FLOAT', 32, 2, wav.RATE, self.frames, self.frames):
            raise RouteIntegrationError('written WAV has unexpected format or length')
        self.offset = offset

    def abort(self):
        self.offset = None
        self.stream.seek(0)
        self.stream.truncate()


def _run_synthetic_route(route: PreparedRoute, host: TrustedHost, target: BranchTarget, *, attempt=None):
    """Publish a fixture; retain a fresh caller-owned attempt to reconcile at return."""
    return _run_file_route(route, host, target, attempt, domain='SYNTHETIC')


def run_accredited_route(route: PreparedRoute, host: TrustedHost, target: BranchTarget, *,
                         attempt=None) -> PublishedFile:
    """Host-only composition for a prepared, independently accredited file route."""
    return _run_file_route(route, host, target, attempt, domain='OPERATIONAL')


def _run_file_route(route, host, target, attempt, *, domain):
    from .trusted_host import TrustedHost

    if attempt is None:
        attempt = _FileCommit()
    elif type(attempt) is not _FileCommit or attempt.started is not None:
        raise RouteIntegrationError('fresh publication attempt required')
    if type(route) is not PreparedRoute or type(host) is not TrustedHost:
        raise RouteIntegrationError('prepared route and trusted host required')
    if type(target) is not BranchTarget or target.branch != route.operation.engine:
        raise RouteIntegrationError('matching publication target required')
    if not callable(getattr(host._registry, 'open_artifact', None)):
        raise RouteIntegrationError('streaming host registry required')
    destination = _file_destination(target)
    try:
        artifacts = _graph(route, domain=domain)
    except Exception as exc:
        raise RouteIntegrationError(f'invalid {domain.lower()} route: {exc}') from exc
    outcome = host.authorize(route)
    if outcome.status is not gate.Status.ADMISSIBLE or outcome.authorization is None:
        raise RouteIntegrationError(f'authorization refused: {outcome.status.value}')
    try:
        with ExitStack() as stack:
            result = _stage(route, host, destination, artifacts, outcome, stack, attempt, domain)
        return result
    except BaseException as exc:
        attempt.reconcile(exc)
        raise


def _stage(route, host, destination, artifacts, outcome, stack, attempt, domain):
    op = route.operation
    private = stack.enter_context(TemporaryDirectory(prefix='.alice-', dir=destination.parent))
    try:
        expected_info = None
        if domain == 'OPERATIONAL':
            candidate = route.plan.candidate
            inputs = (candidate.origin.run.mix, *(stem.artifact for stem in candidate.stems))
            expected_info = {artifact.source_id: artifact.read.info for artifact in inputs}
        source = _AudioSource(artifacts, host._registry, op.frame_count, stack, private, expected_info)
    except (OSError, ValueError) as exc:
        raise RouteIntegrationError('unable to pin verified inputs') from exc
    def calculate(staging):
        return _execute_blocks(host._coordinator, outcome.authorization, route,
                               outcome.authorization.policy, source, staging,
                               domain=domain, float64_staging=True,
                               host=host if domain == 'OPERATIONAL' else None)

    return _render_file(private, destination, route, calculate, attempt, domain)


def _write_pending_wav(private, route, calculate, domain):
    pending = Path(private) / 'result.wav'
    with pending.open('x+b') as stream:
        staging = _WavStaging(stream, route.operation.frame_count)
        receipt = calculate(staging)
        if receipt.status != f'{domain}_COMPLETE':
            raise RouteIntegrationError(f'execution refused: {receipt.reason}')
        # Keep the OS cause visible outside the simulation's generic failure receipt.
        try:
            os.fsync(stream.fileno())
        except OSError as exc:
            _add_note_best_effort(exc, lambda: 'not published: WAV synchronization failed')
            raise
    return pending, receipt, staging.wav_digest.hexdigest()


def _render_file(private, destination, route, calculate, attempt, domain):
    pending, receipt, digest = _write_pending_wav(private, route, calculate, domain)
    return _publish_file(pending, destination, route, receipt, digest, attempt, domain)


@dataclass(frozen=True)
class _StagedWav:
    path: Path
    sha256: str
    frames: int


def _stage_local_consensus(private, route, calculate):
    """Return a verified private WAV for delivery, without an intermediate publish."""
    pending, receipt, digest = _write_pending_wav(private, route, calculate, "LOCAL")
    _verify_pending_wav(pending, route, receipt, digest, "LOCAL")
    return _StagedWav(pending, digest, receipt.frames)
