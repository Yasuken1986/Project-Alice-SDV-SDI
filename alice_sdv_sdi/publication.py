"""Synthetic publication in memory or on disk. No operational authority."""
from dataclasses import dataclass
import errno
import hashlib
import math
import os
from pathlib import Path
import re
import struct
import threading

from . import _atomic_publish
from .numeric_executor import ExecutionReceipt
from .route_adapter import PreparedRoute
from .wav_adapter import _header
from mata.streaming import _inspect_wav


@dataclass(frozen=True)
class SyntheticOutput:
    """Associations and expected digest are supplied by the trusted test composition."""
    receipt: ExecutionReceipt
    receipt_ref: str
    source_id: str
    evidence_ref: str
    route: PreparedRoute
    blocks: tuple[tuple[int, bytes], ...]
    expected_sha256: str
    wav_header: bytes | None = None
    expected_wav_sha256: str | None = None


@dataclass(frozen=True)
class BranchTarget:
    branch: str
    destination: str


@dataclass(frozen=True)
class PublishedArtifact:
    destination: str
    song_id: str
    run_id: str
    attempt_id: str
    branch: str
    candidate_id: str
    recipe_revision: str
    receipt_ref: str
    receipt: ExecutionReceipt
    source_id: str
    evidence_ref: str
    sha256: str
    frames: int
    content: bytes
    verification: str = 'VERIFIED_SYNTHETIC'
    status: str = 'PUBLISHED_SYNTHETIC'
    domain: str = 'SYNTHETIC'
    wav_header: bytes | None = None
    wav_sha256: str | None = None

    @property
    def wav_bytes(self) -> bytes | None:
        return None if self.wav_header is None else self.wav_header + self.content


@dataclass(frozen=True)
class PublicationFailure:
    reason: str
    cleanup: str
    destination: str | None = None
    song_id: str | None = None
    run_id: str | None = None
    attempt_id: str | None = None
    branch: str | None = None
    receipt_ref: str | None = None
    source_id: str | None = None
    candidate_id: str | None = None
    recipe_revision: str | None = None
    evidence_ref: str | None = None
    cleanup_reason: str | None = None
    status: str = 'FAILED_SYNTHETIC'
    domain: str = 'SYNTHETIC'


class _Failure(Exception):
    pass


def _text(value):
    return type(value) is str and bool(value.strip())


class SyntheticStore:
    """In-memory only. Fault flags are test controls, never an external adapter."""
    def __init__(self, *, faults=()):
        self._lock = threading.Lock()
        self._reservations = {}
        self._published = {}
        self._failures = []
        self.faults = frozenset(faults)

    def _fault(self, phase):
        if 'interrupt:' + phase in self.faults:
            raise KeyboardInterrupt('synthetic interruption: ' + phase)
        if phase in self.faults:
            raise _Failure('synthetic failure: ' + phase)

    def _reserve(self, destination, branch, attempt_id):
        with self._lock:
            if destination in self._published or destination in self._reservations:
                raise _Failure('destination occupied or reserved')
            token = (object(), branch, attempt_id)
            self._reservations[destination] = token
            return token

    def _cleanup(self, destination, token):
        self._fault('cleanup')
        with self._lock:
            if self._reservations.get(destination) is token:
                del self._reservations[destination]
            published = self._published.get(destination)
            if published is not None and published[0] is token:
                del self._published[destination]

    def _commit(self, destination, token, artifact):
        # A single critical section commits the immutable record and its bytes.
        with self._lock:
            if self._reservations.get(destination) is not token or destination in self._published:
                raise _Failure('reservation lost or destination occupied')
            self._fault('commit')
            self._published[destination] = (token, artifact)
            del self._reservations[destination]

    def _record_failure(self, failure):
        with self._lock:
            self._failures.append(failure)

    def get(self, destination):
        with self._lock:
            record = self._published.get(destination)
            return record[1] if record is not None else None

    def failures(self):
        with self._lock:
            return tuple(self._failures)


def _scope(output, target, reason, cleanup, cleanup_reason):
    op = output.route.operation if type(output) is SyntheticOutput and type(output.route) is PreparedRoute else None
    return PublicationFailure(reason, cleanup,
        target.destination if type(target) is BranchTarget and _text(target.destination) else None,
        getattr(op, 'song_id', None), getattr(op, 'run_id', None), getattr(op, 'attempt_id', None),
        getattr(op, 'engine', None), getattr(output, 'receipt_ref', None), getattr(output, 'source_id', None),
        getattr(op, 'candidate_id', None), getattr(op, 'recipe_revision', None), getattr(output, 'evidence_ref', None),
        cleanup_reason)


def publish(output: SyntheticOutput, target: BranchTarget, store: SyntheticStore):
    """Publish in a synthetic memory store. Context provenance is declared, not authenticated."""
    token = None
    try:
        if type(store) is not SyntheticStore:
            raise _Failure('synthetic memory store required')
        if (type(output) is not SyntheticOutput or type(output.receipt) is not ExecutionReceipt
                or type(output.receipt.domain) is not str or output.receipt.domain != 'SYNTHETIC'
                or type(output.receipt.status) is not str or output.receipt.status != 'SYNTHETIC_COMPLETE'
                or type(output.route) is not PreparedRoute):
            raise _Failure('complete synthetic execution receipt and route required')
        op = output.route.operation
        plan = output.route.plan
        origin = plan.candidate.origin
        if (op.candidate_id != plan.candidate.id or op.provider_pass_id != origin.pass_id
                or op.run_id != origin.run.run_id or op.song_id != origin.run.song_id
                or plan.recipe is None or plan.recipe.id != plan.candidate.recipe_id
                or op.recipe_revision != 'engines:v1:' + plan.recipe.id
                or op.engine != plan.recipe.engine.value):
            raise _Failure('route operation and plan provenance differ')
        if (type(target) is not BranchTarget or not _text(target.destination)
                or target.branch not in ('SDV', 'SDI') or type(target.branch) is not str
                or target.branch != op.engine or type(op.engine) is not str):
            raise _Failure('target branch does not match the route')
        if (not all(_text(v) for v in (output.receipt_ref, output.source_id, output.evidence_ref,
                                      op.song_id, op.run_id, op.attempt_id, op.candidate_id, op.recipe_revision))
                or type(op.frame_count) is not int or op.frame_count <= 0
                or type(output.receipt.frames) is not int or output.receipt.frames != op.frame_count
                or type(op.sample_rate) is not int or op.sample_rate != 44100
                or type(op.channels) is not tuple or op.channels != ('L', 'R')
                or type(output.blocks) is not tuple or type(output.expected_sha256) is not str
                or re.fullmatch(r'[0-9a-f]{64}', output.expected_sha256) is None):
            raise _Failure('invalid synthetic provenance or geometry')
        token = store._reserve(target.destination, target.branch, op.attempt_id)
        temporary = bytearray()
        offset = 0
        for block in output.blocks:
            store._fault('write')
            if (type(block) is not tuple or len(block) != 2 or type(block[0]) is not int
                    or block[0] != offset or type(block[1]) is not bytes
                    or not block[1] or len(block[1]) % 8):
                raise _Failure('invalid or discontinuous synthetic blocks')
            offset += len(block[1]) // 8
            if offset > op.frame_count:
                raise _Failure('synthetic coverage exceeds receipt')
            temporary.extend(block[1])
        store._fault('verify')
        if offset != op.frame_count or any(not math.isfinite(v) for pair in struct.iter_unpack('<ff', temporary) for v in pair):
            raise _Failure('synthetic coverage or numerical integrity failed')
        store._fault('hash')
        digest = hashlib.sha256(temporary).hexdigest()
        if digest != output.expected_sha256:
            raise _Failure('synthetic content hash mismatch')
        store._fault('close')
        closed = bytes(temporary)
        if len(closed) != op.frame_count * 8 or hashlib.sha256(closed).hexdigest() != digest:
            raise _Failure('synthetic closure verification failed')
        wav_digest = None
        if output.wav_header is not None or output.expected_wav_sha256 is not None:
            if type(output.wav_header) is not bytes or output.wav_header != _header(len(closed)):
                raise _Failure('invalid synthetic WAV header')
            container_hash = hashlib.sha256(output.wav_header)
            container_hash.update(closed)
            wav_digest = container_hash.hexdigest()
            if wav_digest != output.expected_wav_sha256:
                raise _Failure('synthetic WAV hash mismatch')
        store._fault('record')
        artifact = PublishedArtifact(target.destination, op.song_id, op.run_id, op.attempt_id, op.engine,
                                     op.candidate_id, op.recipe_revision, output.receipt_ref, output.receipt,
                                     output.source_id, output.evidence_ref, digest, offset, closed,
                                     wav_header=output.wav_header, wav_sha256=wav_digest)
        store._commit(target.destination, token, artifact)
        token = None
        return artifact
    except BaseException as exc:
        cleanup = 'NOT_NEEDED'
        cleanup_error = None
        if token is not None:
            try:
                store._cleanup(target.destination, token)
                cleanup = 'CLEANED'
            except BaseException as error:
                cleanup, cleanup_error = 'FAILED', error
        cleanup_reason = (f'{type(cleanup_error).__name__}: {cleanup_error}' if cleanup_error else None)
        failure = _scope(output, target, str(exc) if isinstance(exc, _Failure) else type(exc).__name__, cleanup,
                         cleanup_reason)
        if type(store) is SyntheticStore:
            store._record_failure(failure)
        if not isinstance(exc, Exception):
            if cleanup_error is not None:
                raise exc from cleanup_error
            raise
        if cleanup_error is not None and not isinstance(cleanup_error, Exception):
            raise cleanup_error from exc
        return failure


@dataclass(frozen=True)
class PublishedFile:
    """Metadata for a closed WAV; contains no audio samples."""
    path: Path
    branch: str
    song_id: str
    run_id: str
    candidate_id: str
    attempt_id: str
    recipe_revision: str
    frames: int
    sha256: str
    domain: str


@dataclass(frozen=True)
class PublishedSyntheticFile(PublishedFile):
    domain: str = 'SYNTHETIC'


def _file_destination(target):
    if not _text(target.destination):
        raise ValueError('WAV destination required')
    path = Path(target.destination)
    if not path.is_absolute() or path.suffix.lower() != '.wav':
        raise ValueError('an absolute WAV destination is required')
    return path.parent.resolve(strict=True) / path.name


class _FileCommit:
    """In-process reconciliation data recorded before entering the atomic primitive."""

    def __init__(self):
        self.started = None

    def confirmed_result(self):
        """Return verified metadata, or None if publication cannot be confirmed."""
        if self.started is None:
            return None
        result, verified = self.started
        try:
            # Do not read another writer's file under the private-directory contract.
            if os.path.samestat(verified, result.path.lstat()):
                with result.path.open('rb') as stream:
                    if (os.path.samestat(verified, os.fstat(stream.fileno()))
                            and hashlib.file_digest(stream, 'sha256').hexdigest() == result.sha256):
                        return result
        except BaseException:
            # Reconciliation must not replace an exception already in flight.
            pass
        return None

    def reconcile(self, exc):
        if self.started is None:
            return None
        confirmed = self.confirmed_result()
        result, _ = self.started

        def note():
            if confirmed is not None:
                state = 'published'
            else:
                reason = {
                    errno.EEXIST: 'destination occupied',
                    errno.EXDEV: 'different mounts',
                    errno.EPERM: 'permission denied',
                    errno.EACCES: 'permission denied',
                    errno.ENOSYS: 'primitive unavailable',
                    errno.EINVAL: 'unsupported flags',
                    errno.EOPNOTSUPP: 'unsupported operation',
                }.get(getattr(exc, 'errno', None), 'destination not verified')
                state = f'not published or unconfirmed: {reason}'
            return f'{state}; attempt={result.attempt_id}; reconcile {result.path} SHA-256={result.sha256}'

        _add_note_best_effort(exc, note)
        return confirmed


def _add_note_best_effort(exc, build_note):
    try:
        exc.add_note(build_note())
    except BaseException:
        pass


def _verify_pending_wav(pending, route, receipt, expected_digest, domain):
    """Validate the closed WAV and its execution receipt without publishing it."""
    op = route.operation
    if (domain not in ('SYNTHETIC', 'OPERATIONAL', 'LOCAL') or type(receipt) is not ExecutionReceipt
            or receipt.domain != domain or receipt.status != f'{domain}_COMPLETE'
            or receipt.frames != op.frame_count):
        raise ValueError('complete execution receipt for this domain required')
    with pending.open('rb') as stream:
        verified = os.fstat(stream.fileno())
        _, info = _inspect_wav(stream, verified.st_size)
        if (info.subtype, info.bits, info.channels, info.sample_rate, info.frames) != (
                'FLOAT', 32, 2, op.sample_rate, op.frame_count):
            raise ValueError('invalid staged WAV geometry or encoding')
        stream.seek(0)
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != expected_digest:
        raise ValueError('staged WAV hash mismatch')
    return verified, digest


def _publish_file(pending, destination, route, receipt, expected_digest, attempt=None, domain='SYNTHETIC'):
    """Validate closed staging by chunks and commit without replacing a name."""
    op = route.operation
    verified, digest = _verify_pending_wav(pending, route, receipt, expected_digest, domain)
    result_type = PublishedSyntheticFile if domain == 'SYNTHETIC' else PublishedFile
    result = result_type(destination, op.engine, op.song_id, op.run_id, op.candidate_id,
                         op.attempt_id, op.recipe_revision, op.frame_count, digest, domain)
    # The only commit point: destination readers see either no new name or a closed WAV.
    if not os.path.samestat(verified, pending.lstat()):
        raise ValueError('verified staging was replaced')
    journal = attempt if attempt is not None else _FileCommit()
    journal.started = (result, verified)
    try:
        _atomic_publish.commit(pending, destination)
    except BaseException as exc:
        if attempt is None:
            journal.reconcile(exc)
        raise
    return result
