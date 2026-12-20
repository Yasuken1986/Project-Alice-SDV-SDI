"""Explicit float WAV contracts, frozen snapshots, diagnostic residual, and cleanup planning."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
import math
from pathlib import Path
import re
import struct
import stat
from typing import Iterable


RATE = 44100
CHANNELS = 2
_HEADER = struct.Struct("<4sI4s4sIHHIIHH4sI")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class WavInfo:
    frames: int
    sample_rate: int
    channels: int
    data_offset: int
    data_size: int


def inspect_wav(path: Path) -> WavInfo:
    """Verify RIFF/WAVE IEEE-float32, stereo, 44.1 kHz and complete chunks."""
    with Path(path).open("rb") as f:
        header = f.read(12)
        if len(header) != 12:
            raise ValueError("truncated RIFF")
        riff, size, wave = struct.unpack("<4sI4s", header)
        if riff != b"RIFF" or wave != b"WAVE" or size + 8 != Path(path).stat().st_size:
            raise ValueError("invalid RIFF size or signature")
        fmt = data = None
        while f.tell() < size + 8:
            chunk_header = f.read(8)
            if len(chunk_header) != 8:
                raise ValueError("truncated chunk")
            chunk_id, length = struct.unpack("<4sI", chunk_header)
            start = f.tell()
            if start + length + (length % 2) > size + 8:
                raise ValueError("chunk beyond RIFF")
            if chunk_id == b"fmt ":
                if fmt is not None or length < 16:
                    raise ValueError("invalid format chunk")
                fmt = struct.unpack("<HHIIHH", f.read(16))
            elif chunk_id == b"data":
                if data is not None:
                    raise ValueError("multiple data chunks")
                data = (start, length)
            f.seek(start + length + (length % 2))
        if fmt is None or data is None:
            raise ValueError("format or data missing")
        encoding, channels, rate, byte_rate, align, bits = fmt
        if (encoding, channels, rate, byte_rate, align, bits) != (3, CHANNELS, RATE, RATE * 8, 8, 32):
            raise ValueError("expected IEEE float32, 44.1 kHz, stereo")
        if data[1] == 0 or data[1] % 8:
            raise ValueError("partial stereo frame")
        f.seek(data[0])
        remaining = data[1]
        while remaining:
            chunk = f.read(min(65536, remaining))
            if not chunk or len(chunk) % 4:
                raise ValueError("unreadable float samples")
            if any(not math.isfinite(sample[0]) for sample in struct.iter_unpack("<f", chunk)):
                raise ValueError("non-finite sample")
            remaining -= len(chunk)
        return WavInfo(data[1] // 8, rate, channels, data[0], data[1])


def results_directory(input_directory: Path) -> Path:
    """Resolve the user-supplied input directory without creating or deleting files."""
    directory = Path(input_directory).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("input path must be a directory")
    results = directory / "Resultados_SDV-SDI"
    if results.is_symlink() or (results.exists() and not results.is_dir()):
        raise ValueError("results directory must be a real directory inside the song root")
    return results


def output_names(input_path: Path) -> dict[str, str]:
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(input_path).stem)
    if not title or title in {".", ".."}:
        raise ValueError("invalid title")
    return {b: f"{title}_({b}).wav" for b in ("SDV", "SDI", "Residual")}


def write_wav(path: Path, frames: Iterable[tuple[float, float]]) -> WavInfo:
    """Create a new WAV exclusively. Failed writes are retained for recovery."""
    path = Path(path)
    with path.open("xb") as f:
        f.write(_HEADER.pack(b"RIFF", 36, b"WAVE", b"fmt ", 16, 3, 2, RATE,
                             RATE * 8, 8, 32, b"data", 0))
        size = 0
        for left, right in frames:
            if not math.isfinite(left) or not math.isfinite(right):
                raise ValueError("non-finite sample")
            f.write(struct.pack("<ff", left, right))
            size += 8
            if size > 0xFFFFFFFF - 36:
                raise ValueError("RIFF size exceeded")
        f.seek(0)
        f.write(_HEADER.pack(b"RIFF", 36 + size, b"WAVE", b"fmt ", 16, 3, 2,
                             RATE, RATE * 8, 8, 32, b"data", size))
        f.flush()
    return inspect_wav(path)


@dataclass(frozen=True)
class FrozenFile:
    path: Path
    digest: str
    info: WavInfo


@dataclass(frozen=True)
class FrozenPair:
    sdv: FrozenFile
    sdi: FrozenFile
    song_root: Path


def _snapshot(path: Path) -> FrozenFile:
    path = Path(path).resolve(strict=True)
    before = sha256(path)
    info = inspect_wav(path)
    if sha256(path) != before:
        raise ValueError("file changed during verification")
    return FrozenFile(path, before, info)


def freeze_pair(sdv_path: Path, sdi_path: Path, *, song_root: Path,
                original_paths: Iterable[Path]) -> FrozenPair:
    """Return both verified hashes together, or fail without closing the pair."""
    root = Path(song_root).resolve(strict=True)
    results = results_directory(root)
    originals = tuple(Path(p).resolve(strict=True) for p in original_paths)
    if not originals:
        raise ValueError("original inventory required")
    finals = tuple(Path(p) for p in (sdv_path, sdi_path))
    for path in finals:
        if path.is_symlink() or results not in path.resolve(strict=True).parents or not path.is_file():
            raise ValueError("final must be a regular file inside the song results")
        if path.stat().st_nlink != 1 or any(os.path.samefile(path, source) for source in originals):
            raise ValueError("final must not alias another file")

    sdv, sdi = (_snapshot(path) for path in finals)
    if sdv.path == sdi.path or sdv.info.frames != sdi.info.frames:
        raise ValueError("finals must be distinct with equal frame counts")

    changed = []
    try:
        for final in (sdv, sdi):
            mode = stat.S_IMODE(final.path.stat().st_mode)
            if mode & 0o222:
                os.chmod(final.path, mode & ~0o222)
                changed.append((final, mode))
        _verify(sdv)
        _verify(sdi)
    except (OSError, ValueError) as exc:
        for final, mode in reversed(changed):
            try:
                if final.path.stat().st_nlink == 1 and sha256(final.path) == final.digest:
                    os.chmod(final.path, mode)
            except OSError as rollback_error:
                exc.add_note(f"Could not restore permissions: {rollback_error}")
        raise
    return FrozenPair(sdv, sdi, root)


def _verify(frozen: FrozenFile) -> None:
    if (frozen.path.is_symlink() or frozen.path.stat().st_nlink != 1
            or sha256(frozen.path) != frozen.digest or inspect_wav(frozen.path) != frozen.info):
        raise ValueError("frozen final changed")


def _samples(stream, info: WavInfo):
    stream.seek(info.data_offset)
    for _ in range(info.frames):
        raw = stream.read(8)
        if len(raw) != 8:
            raise ValueError("truncated data")
        left, right = struct.unpack("<ff", raw)
        if not math.isfinite(left) or not math.isfinite(right):
            raise ValueError("non-finite sample")
        yield left, right


def residual(mix_path: Path, pair: FrozenPair, out_path: Path, *, alignment_verified: bool = False) -> WavInfo:
    """Write diagnostic R after freeze; alignment_verified is an external attestation."""
    if not alignment_verified:
        raise ValueError("caller must attest alignment; it is not checked automatically")
    _verify(pair.sdv)
    _verify(pair.sdi)
    mix_path, out_path = Path(mix_path).resolve(strict=True), Path(out_path).resolve()
    if results_directory(pair.song_root) not in out_path.parents:
        raise ValueError("residual must stay inside the song results")
    if out_path in {mix_path, pair.sdv.path, pair.sdi.path}:
        raise ValueError("cannot overwrite source or final")
    mix_info = inspect_wav(mix_path)
    if mix_info.frames != pair.sdv.info.frames:
        raise ValueError("incompatible frame count")
    mix_hash = sha256(mix_path)
    with mix_path.open("rb") as mix, pair.sdv.path.open("rb") as sdv, pair.sdi.path.open("rb") as sdi:
        def calculate():
            for x, v, i in zip(_samples(mix, mix_info), _samples(sdv, pair.sdv.info), _samples(sdi, pair.sdi.info), strict=True):
                yield x[0] - (v[0] + i[0]), x[1] - (v[1] + i[1])
        result = write_wav(out_path, calculate())
    _verify(pair.sdv)
    _verify(pair.sdi)
    if sha256(mix_path) != mix_hash:
        raise ValueError("mix changed while calculating residual")
    return result


@dataclass(frozen=True)
class CleanupPlan:
    permitted: bool
    paths: tuple[Path, ...]
    reasons: tuple[str, ...]


def plan_cleanup(temporary_paths: Iterable[Path], *, pair: FrozenPair | None,
                 metadata_path: Path, source_paths: Iterable[Path], run_root: Path,
                 residual_path: Path | None = None) -> CleanupPlan:
    """Read-only plan; only regular temporary files of this run may be listed."""
    paths = tuple(Path(p).resolve() for p in temporary_paths)
    sources = tuple(Path(p).resolve(strict=True) for p in source_paths)
    metadata_path = Path(metadata_path).resolve(strict=True)
    root = Path(run_root).resolve(strict=True)
    reasons = []
    protected = list(sources) + [metadata_path]
    if not sources:
        reasons.append("source inventory required")
    if pair is None:
        reasons.append("both frozen finals required")
    else:
        try:
            _verify(pair.sdv)
            _verify(pair.sdi)
            protected.extend([pair.sdv.path, pair.sdi.path])
            if residual_path is not None:
                residual_file = Path(residual_path).resolve(strict=True)
                inspect_wav(residual_file)
                protected.append(residual_file)
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            recorded = metadata["retained"]
            temporary = metadata["temporary"]
            if not isinstance(temporary, dict):
                raise ValueError("temporary inventory must be a mapping")
            if not isinstance(recorded, dict):
                raise ValueError("retained must be a mapping")
            for item in paths:
                if not item.is_file() or temporary.get(str(item)) != sha256(item):
                    raise ValueError("temporary path or hash missing from inventory")
            for item in [pair.sdv.path, pair.sdi.path] + ([residual_file] if residual_path is not None else []):
                if recorded.get(str(item)) != sha256(item):
                    raise ValueError("retained path or hash missing from metadata")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            reasons.append(f"verification failed: {exc}")
    for item in paths:
        if not item.is_file() or root not in item.parents:
            reasons.append(f"not a run-owned regular file: {item}")
        for target in protected:
            if item == target or item in target.parents or target in item.parents:
                reasons.append(f"overlaps protected path: {item}")
            elif item.exists() and target.exists() and os.path.samefile(item, target):
                reasons.append(f"same file as protected path: {item}")
    if len(paths) != len(set(paths)):
        reasons.append("duplicate temporary path")
    return CleanupPlan(not reasons, paths if not reasons else (), tuple(reasons))
