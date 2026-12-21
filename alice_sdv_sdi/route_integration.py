"""Internal synthetic composition. There is no file or public execution entry point."""
import hashlib
import struct

from . import compatibility_gate as gate, wav_adapter as wav
from .numeric_executor import Block, _graph, _simulate
from .publication import BranchTarget, SyntheticOutput, SyntheticStore, publish
from .route_adapter import PreparedRoute
from .trusted_host import TrustedHost


class RouteIntegrationError(ValueError):
    pass


class _WavSource:
    def __init__(self, artifacts, registry, frames):
        self._entries = {}
        for sid, artifact in artifacts.items():
            ref, raw = registry.artifact(sid)
            if (type(ref) is not str or ref != artifact.immutable_ref or type(raw) is not bytes
                    or not 0 < len(raw) <= wav.MAX_WAV_BYTES
                    or hashlib.sha256(raw).hexdigest() != artifact.sha256):
                raise RouteIntegrationError(f'WAV identity mismatch: {sid}')
            data, _ = wav._decode(raw, frames)
            self._entries[sid] = (artifact, data)

    def identity(self, source_id):
        return self._entries[source_id][0]

    def blocks(self, artifact):
        data = self._entries[artifact.id][1]
        for offset in range(0, len(data), 4096 * wav.FRAME_BYTES):
            chunk = data[offset:offset + 4096 * wav.FRAME_BYTES]
            start = offset // wav.FRAME_BYTES
            frames = tuple(struct.iter_unpack('<ff', chunk))
            yield Block(artifact, start, start + len(frames), wav.RATE, ('L', 'R'), frames)


class _Staging:
    def __init__(self):
        self._pending = []
        self.closed = None

    def begin(self):
        return self

    def write(self, start, data):
        self._pending.append((start, data))

    def finish(self):
        self.closed = tuple(self._pending)
        self._pending.clear()

    def abort(self):
        self._pending.clear()
        self.closed = None


def _run_synthetic_route(route: PreparedRoute, host: TrustedHost,
                         target: BranchTarget, store: SyntheticStore):
    """Execute only an accredited synthetic plan assembled by the host.

    WAV bytes come from the configured host registry. This seam is for generated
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
    source = _WavSource(artifacts, host._registry, op.frame_count)
    staging = _Staging()
    # The executor revalidates against the same live service before calculation.
    receipt = _simulate(host._coordinator, outcome.authorization, route,
                        outcome.authorization.policy, source, staging)
    if receipt.status != 'SYNTHETIC_COMPLETE' or staging.closed is None:
        raise RouteIntegrationError(f'execution refused: {receipt.reason}')
    digest = hashlib.sha256()
    for _, block in staging.closed:
        digest.update(block)
    ref = f'{op.run_id}:{op.attempt_id}:{op.candidate_id}'
    return publish(SyntheticOutput(receipt, ref, ref, ref, route, staging.closed,
                                   digest.hexdigest()), target, store)
