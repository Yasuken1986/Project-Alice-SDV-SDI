"""Internal synthetic composition. There is no file or public execution entry point."""
import hashlib
import io
import math
import struct
from tempfile import TemporaryFile

from mata.streaming import Block as MataBlock, _inspect_wav, _reader

from . import compatibility_gate as gate, wav_adapter as wav
from .numeric_executor import Block, _graph, _simulate
from .publication import BranchTarget, SyntheticOutput, SyntheticStore, publish
from .route_adapter import PreparedRoute
from .trusted_host import TrustedHost


class RouteIntegrationError(ValueError):
    pass


MAX_INPUT_BYTES = 100_000_000
BLOCK_FRAMES = 4096


class _AudioSource:
    def __init__(self, artifacts, registry, frames):
        self._entries = {}
        self._frames = frames
        for sid, artifact in artifacts.items():
            ref, raw = registry.artifact(sid)
            if type(raw) is not bytes or not 0 < len(raw) <= MAX_INPUT_BYTES:
                raise RouteIntegrationError(f'input exceeds 100 MB or is empty/invalid: {sid}')
            if (type(ref) is not str or ref != artifact.immutable_ref
                    or hashlib.sha256(raw).hexdigest() != artifact.sha256):
                raise RouteIntegrationError(f'audio identity mismatch: {sid}')
            self._entries[sid] = (artifact, raw)

    def identity(self, source_id):
        return self._entries[source_id][0]

    def blocks(self, artifact):
        raw = self._entries[artifact.id][1]
        with io.BytesIO(raw) as stream, _reader(stream, len(raw), wav_only=False) as (info, read, verify):
            if info.frames != self._frames or (info.channels, info.sample_rate) != (2, wav.RATE):
                raise RouteIntegrationError('audio geometry differs from plan')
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
    """Final synthetic WAV writer: receives float64 and rounds only on write."""
    def __init__(self, stream, frames):
        self.stream = stream
        self.frames = frames
        self.digest = hashlib.sha256()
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
        self.digest.update(encoded)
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

    def header(self):
        if self.offset is None:
            raise RouteIntegrationError('WAV staging is not closed')
        self.stream.seek(0)
        return self.stream.read(self.offset)

    def output(self):
        if self.offset is None:
            raise RouteIntegrationError('WAV staging is not closed')
        self.stream.seek(self.offset)
        return tuple((start, self.stream.read(min(BLOCK_FRAMES, self.frames - start) * wav.FRAME_BYTES))
                     for start in range(0, self.frames, BLOCK_FRAMES))


def _run_synthetic_route(route: PreparedRoute, host: TrustedHost,
                         target: BranchTarget, store: SyntheticStore):
    """Execute only an accredited synthetic plan assembled by the host.

    WAV or FLAC bytes come from the configured host registry. This seam is for generated
    fixtures in a trusted process, not for user file paths or real audio.
    """
    if type(route) is not PreparedRoute or type(host) is not TrustedHost:
        raise RouteIntegrationError('prepared route and trusted host required')
    if route.plan.recipe.id == 'k-c-plus-d':
        raise RouteIntegrationError('k-c-plus-d disabled: actual Karaoke stem signs not confirmed')
    if (type(target) is not BranchTarget or target.branch != route.operation.engine
            or type(store) is not SyntheticStore):
        raise RouteIntegrationError('matching branch and synthetic publication store required')
    # Reject non-synthetic plans before requesting any artifact bytes.
    try:
        artifacts = _graph(route)
    except Exception as exc:
        raise RouteIntegrationError('invalid synthetic route') from exc
    outcome = host.authorize(route)
    if outcome.status is not gate.Status.ADMISSIBLE or outcome.authorization is None:
        raise RouteIntegrationError(f'authorization refused: {outcome.status.value}')
    op = route.operation
    source = _AudioSource(artifacts, host._registry, op.frame_count)
    with TemporaryFile(mode='w+b') as stream:
        staging = _WavStaging(stream, op.frame_count)
        receipt = _simulate(host._coordinator, outcome.authorization, route,
                            outcome.authorization.policy, source, staging,
                            float64_staging=True)
        if receipt.status != 'SYNTHETIC_COMPLETE':
            raise RouteIntegrationError(f'execution refused: {receipt.reason}')
        blocks = staging.output()
        digest = staging.digest.hexdigest()
        header = staging.header()
        wav_digest = staging.wav_digest.hexdigest()
    ref = f'{op.run_id}:{op.attempt_id}:{op.candidate_id}'
    return publish(SyntheticOutput(receipt, ref, ref, ref, route, blocks, digest,
                                   wav_header=header, expected_wav_sha256=wav_digest), target, store)
