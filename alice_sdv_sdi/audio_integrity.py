"""Read-only streamed hashing and byte-exact snapshots."""
import hashlib
import os
import stat

from .route_adapter import _exact


MAX_INPUT_BYTES = 100_000_000
IO_CHUNK = 256 * 1024


def _verify_file(registry, artifact, snapshot=None):
    """Hash the bytes of one opened file; optionally pin those exact bytes on disk."""
    with registry.open_artifact(artifact.id) as (ref, stream):
        try:
            import fcntl

            descriptor = stream.fileno()
            flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
            read_only = (flags & os.O_ACCMODE) == os.O_RDONLY
        except (ImportError, AttributeError, OSError, TypeError, ValueError) as exc:
            raise ValueError('cannot determine artifact descriptor access mode') from exc
        if not read_only:
            raise ValueError('artifact descriptor must be read-only')
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_INPUT_BYTES:
            raise ValueError('expected nonempty input file within 100 MB')
        if not _exact(ref, artifact.immutable_ref):
            raise ValueError('artifact reference mismatch')
        stream.seek(0)
        digest = hashlib.sha256()
        remaining = info.st_size
        while remaining:
            chunk = stream.read(min(remaining, IO_CHUNK))
            if not chunk:
                raise ValueError('truncated input artifact')
            remaining -= len(chunk)
            digest.update(chunk)
            if snapshot is not None and snapshot.write(chunk) != len(chunk):
                raise OSError('short input snapshot write')
        if stream.read(1) or digest.hexdigest() != artifact.sha256:
            raise ValueError('artifact length or hash mismatch')
        return info.st_size
