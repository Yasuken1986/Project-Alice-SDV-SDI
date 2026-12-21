"""One atomic commit, under private host-controlled directories."""
import errno
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def _android():
    if sys.platform == 'android' or hasattr(sys, 'getandroidapilevel'):
        return True
    # Termux may identify as Linux in sys.platform.
    import sysconfig
    return 'android' in (sysconfig.get_config_var('HOST_GNU_TYPE') or '')


def _native_rename():
    """Bind the Bionic API 30 libc declaration, not an architecture-specific syscall."""
    try:
        import ctypes as c
        libc = c.CDLL('libc.so', use_errno=True)
        if c.sizeof(c.c_int) != 4 or c.sizeof(c.c_uint) != 4:
            raise OSError('unsupported C integer ABI')
        rename = libc.renameat2
        rename.argtypes = (c.c_int, c.c_char_p, c.c_int, c.c_char_p, c.c_uint)
        rename.restype = c.c_int
    except (ImportError, AttributeError, OSError) as exc:
        raise OSError(errno.ENOSYS, 'native renameat2 unavailable') from exc

    def move(source, target):
        old, new = os.fsencode(source), os.fsencode(target)
        if not old.startswith(b'/') or not new.startswith(b'/') or b'\0' in old or b'\0' in new:
            raise ValueError('absolute paths without NUL required')
        # Absolute paths ignore both dirfds. RENAME_NOREPLACE = 1 << 0.
        c.set_errno(0)
        if rename(-1, old, -1, new, 1) != 0:
            code = c.get_errno() or errno.EIO
            raise OSError(code, f'renameat2: {os.strerror(code)}', target)
    return move


def _probe(move, directory):
    # Never probe with the real destination. Verify collision semantics on this mount.
    with TemporaryDirectory(dir=directory) as scratch:
        source, occupied = Path(scratch) / 'source', Path(scratch) / 'occupied'
        source_marker, occupied_marker = b'alice-origin', b'alice-occupied'
        source.write_bytes(source_marker)
        occupied.write_bytes(occupied_marker)
        original = source.stat()
        prior = occupied.stat()
        try:
            move(source, occupied)
        except FileExistsError:
            try:
                intact = (os.path.samestat(prior, occupied.lstat())
                          and occupied.read_bytes() == occupied_marker
                          and os.path.samestat(original, source.lstat())
                          and source.read_bytes() == source_marker)
            except OSError as exc:
                raise OSError(errno.EIO, 'unable to verify collision files') from exc
            if not intact:
                raise OSError(errno.EIO, 'collision changed probe files')
        else:
            raise OSError(errno.EOPNOTSUPP, 'RENAME_NOREPLACE not enforced')
        free = Path(scratch) / 'free'
        move(source, free)
        if os.path.lexists(source) or not os.path.samestat(original, free.lstat()) or free.read_bytes() != source_marker:
            raise OSError(errno.EIO, 'renameat2 probe failed')


def commit(pending, destination):
    link = getattr(os, 'link', None)
    if callable(link):
        link(pending, destination, follow_symlinks=False)
        return
    if not _android():
        raise OSError(errno.ENOSYS, 'no supported atomic publication primitive')
    move = _native_rename()
    _probe(move, pending.parent)
    move(pending, destination)
