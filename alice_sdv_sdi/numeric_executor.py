"""Shared block calculation for the trusted host and isolated simulations."""
from dataclasses import dataclass
import math
import struct
from typing import Iterator, Protocol

from . import compatibility_gate as gate
from . import engines as motor
from .branch_coordinator import Authorization, BranchCoordinator, BranchPolicy
from .route_adapter import PreparedRoute, _exact, _RECIPES


@dataclass(frozen=True)
class Block:
    artifact: gate.Artifact
    start: int
    end: int
    sample_rate: int
    channels: tuple[str, str]
    # Frame-major stereo. Values must be finite built-in floats.
    frames: tuple[tuple[float, float], ...]


class ImmutableBlockSource(Protocol):
    def identity(self, source_id: str) -> gate.Artifact: ...
    def blocks(self, artifact: gate.Artifact) -> Iterator[Block]: ...


class StagingSession(Protocol):
    def write(self, start: int, frames: bytes) -> None: ...
    def finish(self) -> None: ...
    def abort(self) -> None: ...


class StagingSink(Protocol):
    def begin(self) -> StagingSession: ...


@dataclass(frozen=True)
class ExecutionReceipt:
    status: str
    reason: str
    frames: int = 0
    domain: str = "SYNTHETIC"


def execute(coordinator: BranchCoordinator, authorization: Authorization, route: PreparedRoute,
            policy: BranchPolicy, source: ImmutableBlockSource, sink: StagingSink,
            *, cancelled=None) -> ExecutionReceipt:
    """Fail closed: no operational source, authentication or execution is available."""
    return ExecutionReceipt("ABSTENTION", "operational execution is unavailable")


_FLOAT32_MAX = float.fromhex("0x1.fffffep127")


class _Invalid(Exception):
    pass


def _graph(route: PreparedRoute, *, domain="SYNTHETIC") -> dict[str, gate.Artifact]:
    """Check the exact engine graph and the adapter's translation, without recipes of our own."""
    plan, op = route.plan, route.operation
    branch = plan.recipe.engine
    if plan.recipe.id not in _RECIPES[branch]:
        raise _Invalid("unsupported recipe")
    canonical = motor.operations_for(branch, plan.candidate.origin.run, plan.candidate)
    if not _exact(plan.recipe, canonical.recipe) or not _exact(plan.operations, canonical.operations):
        raise _Invalid("plan differs from engine graph")
    for artifact in (plan.candidate.origin.run.mix, *(stem.artifact for stem in plan.candidate.stems)):
        info = artifact.read.info
        if domain == "SYNTHETIC":
            if info is None or (info.container, info.subtype, info.bits, info.storage_bits) != (
                    "SYNTHETIC", "FLOAT64", 64, 64):
                raise _Invalid("simulation requires synthetic M1 fixtures")
        elif domain != "OPERATIONAL" or info is None or info.container not in ("WAV", "FLAC"):
            raise _Invalid("file route requires M1 metadata from WAV or FLAC")
    artifacts = {op.mix.id: op.mix}
    if not _exact(op.provider_input, op.mix):
        raise _Invalid("provider input differs from Mix")
    for step in op.steps:
        for term in step.operands:
            if type(term.source) is gate.Artifact:
                previous = artifacts.get(term.source.id)
                if previous is not None and not _exact(previous, term.source):
                    raise _Invalid("conflicting source identity")
                artifacts[term.source.id] = term.source
    expected = []
    for step in plan.operations:
        terms = []
        for term in step.terms:
            if type(term.operand) is motor.Artifact:
                leaf = artifacts.get(term.operand.source_id)
                if leaf is None or leaf.sha256 != term.operand.read.sha256:
                    raise _Invalid("source differs from bound plan")
                terms.append(gate.Operand(leaf, term.sign))
            else:
                terms.append(gate.Operand(term.operand.step, term.sign))
        expected.append(gate.Step(step.step, tuple(terms)))
        if (step.start, step.end, step.sample_rate, step.channels) != (0, op.frame_count, op.sample_rate, op.channels):
            raise _Invalid("plan geometry differs from operation")
    if not _exact(tuple(expected), op.steps):
        raise _Invalid("operation differs from engine graph")
    return artifacts


class _Cursor:
    def __init__(self, source: ImmutableBlockSource, artifact: gate.Artifact, op: gate.Operation):
        self.source, self.artifact, self.op = source, artifact, op
        self.iterator = iter(source.blocks(artifact))
        self.offset = 0
        self.block = None
        self.index = 0

    def identity(self):
        if not _exact(self.source.identity(self.artifact.id), self.artifact):
            raise _Invalid("source identity changed")

    def load(self):
        if self.block is not None and self.index < len(self.block.frames):
            return
        self.identity()
        try:
            block = next(self.iterator)
        except StopIteration:
            raise _Invalid("source truncated") from None
        if (type(block) is not Block or not _exact(block.artifact, self.artifact)
                or type(block.start) is not int or type(block.end) is not int
                or block.start != self.offset or block.end <= block.start
                or block.end > self.op.frame_count or block.end - block.start > 65536
                or type(block.frames) is not tuple
                or len(block.frames) != block.end - block.start
                or not _exact(block.sample_rate, self.op.sample_rate)
                or not _exact(block.channels, self.op.channels)):
            raise _Invalid("invalid block identity, continuity or geometry")
        if any(type(frame) is not tuple or len(frame) != 2 or
               any(type(value) is not float or not math.isfinite(value) for value in frame)
               for frame in block.frames):
            raise _Invalid("invalid or non-finite stereo sample")
        self.block, self.index = block, 0

    def finish(self):
        self.identity()
        if self.offset != self.op.frame_count:
            raise _Invalid("source truncated")
        try:
            next(self.iterator)
        except StopIteration:
            self.identity()
            return
        raise _Invalid("source has extra blocks")


def _simulate(coordinator: BranchCoordinator, authorization: Authorization, route: PreparedRoute,
              policy: BranchPolicy, source: ImmutableBlockSource, sink: StagingSink,
              *, cancelled=lambda: False, float64_staging=False) -> ExecutionReceipt:
    """Internal test-only composition; never returns or creates operational authority."""
    return _execute_blocks(coordinator, authorization, route, policy, source, sink,
                           domain="SYNTHETIC", cancelled=cancelled, float64_staging=float64_staging)


def _execute_blocks(coordinator, authorization, route, policy, source, sink, *,
                    domain, cancelled=lambda: False, float64_staging=False, host=None):
    try:
        if type(coordinator) is not BranchCoordinator:
            raise _Invalid("invalid coordinator")
        if domain == "OPERATIONAL" and host is None:
            raise _Invalid("operational execution requires a trusted host")
        checked = (host.revalidate(authorization, route) if host is not None
                   else coordinator.revalidate(authorization, route, policy))
        if checked.status is not gate.Status.ADMISSIBLE or checked.authorization is None:
            raise _Invalid("authorization unavailable or stale")
        artifacts = _graph(route, domain=domain)
    except Exception as exc:
        return ExecutionReceipt("ABSTENTION", str(exc) if isinstance(exc, _Invalid) else "block execution failed",
                                domain=domain)
    return _calculate_blocks(route.operation, artifacts, source, sink, domain=domain,
                             cancelled=cancelled, float64_staging=float64_staging)


def _calculate_blocks(op, artifacts, source, sink, *, domain,
                      cancelled=lambda: False, float64_staging=True, local_coefficient=None,
                      local_estimator=None, progress=None):
    """Calculate matching sample indices and optionally report frames written to staging."""
    session = None
    try:
        if local_coefficient is not None and domain != "LOCAL":
            raise _Invalid("explicit coefficients are exclusive to the local executor")
        if local_estimator is not None and (domain != "LOCAL" or local_coefficient is not None):
            raise _Invalid("nonlinear estimators are exclusive to unweighted local steps")
        steps = tuple((step.id, tuple(
            (term.source, term.sign if local_coefficient is None else local_coefficient(term))
            for term in step.operands)) for step in op.steps)
        cursors = {key: _Cursor(source, artifact, op) for key, artifact in artifacts.items()}
        estimator_id = None
        if local_estimator is not None:
            estimator_id, estimate = local_estimator
            terms = steps[0][1]
            if (estimator_id != steps[0][0] or len(terms) != 5
                    or any(type(leaf) is not gate.Artifact or coefficient != 1 for leaf, coefficient in terms)
                    or len({leaf.id for leaf, _ in terms}) != 5):
                raise _Invalid("nonlinear consensus requires five distinct direct operands")
            estimator_cursors = tuple(cursors[leaf.id] for leaf, _ in terms)
        session = sink.begin()
        offset = 0
        while offset < op.frame_count:
            if cancelled():
                raise _Invalid("cancelled")
            for cursor in cursors.values():
                cursor.load()
            count = min(len(c.block.frames) - c.index for c in cursors.values())
            if local_estimator is not None:
                try:
                    estimates = estimate(tuple(c.block.frames[c.index:c.index + count] for c in estimator_cursors))
                except ValueError as exc:
                    raise _Invalid(str(exc)) from exc
                if len(estimates) != count or any(
                        len(pair) != 2 or not all(math.isfinite(value) for value in pair) for pair in estimates):
                    raise _Invalid("nonlinear consensus returned invalid stereo samples")
            packed = bytearray()
            for n in range(count):
                calculated = {}
                for step_id, terms in steps:
                    if estimator_id is not None and step_id == estimator_id:
                        calculated[step_id] = estimates[n]
                        continue
                    values = [0.0, 0.0]
                    for leaf, coefficient in terms:
                        if type(leaf) is gate.Artifact:
                            cursor = cursors[leaf.id]
                            frame = cursor.block.frames[cursor.index + n]
                        else:
                            frame = calculated[leaf]
                        for channel in (0, 1):
                            values[channel] += coefficient * frame[channel]
                            if not math.isfinite(values[channel]):
                                raise _Invalid("non-finite intermediate")
                    calculated[step_id] = values
                try:
                    values = calculated[op.steps[-1].id]
                    if float64_staging:
                        encoded = struct.pack("<dd", *values)
                    else:
                        if any(abs(value) > _FLOAT32_MAX for value in values):
                            raise _Invalid("result not representable in float32")
                        encoded = struct.pack("<ff", *values)
                        decoded = struct.unpack("<ff", encoded)
                        if any(not math.isfinite(out) or (original != 0.0 and out == 0.0)
                               for original, out in zip(values, decoded)):
                            raise _Invalid("result not representable in float32")
                    packed.extend(encoded)
                except (OverflowError, struct.error):
                    raise _Invalid("result not representable in float32") from None
            session.write(offset, bytes(packed))
            offset += count
            for cursor in cursors.values():
                cursor.index += count
                cursor.offset += count
            if progress is not None:
                progress(offset, op.frame_count)
        for cursor in cursors.values():
            cursor.finish()
        if cancelled():
            raise _Invalid("cancelled")
        session.finish()
        reason = "simulation only" if domain == "SYNTHETIC" else "all frames calculated"
        return ExecutionReceipt(f"{domain}_COMPLETE", reason, offset, domain)
    except BaseException as exc:
        if session is not None:
            try:
                session.abort()
            except BaseException as cleanup_error:
                if not isinstance(exc, Exception):
                    raise exc from cleanup_error
                if not isinstance(cleanup_error, Exception):
                    raise
                return ExecutionReceipt("FAILED", "block execution failed; staging cleanup failed", domain=domain)
        if not isinstance(exc, Exception):
            raise
        return ExecutionReceipt("ABSTENTION", str(exc) if isinstance(exc, _Invalid) else "block execution failed", domain=domain)
