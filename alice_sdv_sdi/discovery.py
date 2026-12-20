"""Discover file references without inferring model identity or signal meaning."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Iterable

from .selection import SemanticStatus


@dataclass(frozen=True)
class DiscoveredFile:
    path: Path
    family: str | None = None
    checkpoint: str | None = None
    component: str | None = None
    semantics: str | None = None
    semantic_status: SemanticStatus = SemanticStatus.UNKNOWN
    source: Path | None = None


def discover(song_root: Path, *, manifest: Path | None = None,
             patterns: Iterable[str] = ()) -> tuple[DiscoveredFile, ...]:
    """Prefer an explicit version-1 manifest; otherwise use caller-supplied glob patterns.

    Manifest: {"version": 1, "files": [{"path": "relative/file.wav", ...}]}.
    Optional keys are family, checkpoint, component and semantics. A manifest
    declares meaning; confirmation requires evidence outside discovery.
    """
    root = Path(song_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("song root must be a directory")

    def local_file(relative: str | Path) -> Path:
        path = (root / relative).resolve(strict=True)
        if root not in path.parents or not path.is_file():
            raise ValueError("file must be inside the song root")
        return path

    if manifest is not None and (root / manifest).exists():
        source = local_file(manifest)
        data = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid manifest")
        if data.get("version") == 1 and isinstance(data.get("files"), list):
            found = {}
            for record in data["files"]:
                if not isinstance(record, dict) or not isinstance(record.get("path"), str):
                    raise ValueError("invalid file entry")
                path = local_file(record["path"])
                fields = [record.get(key) for key in ("family", "checkpoint", "component", "semantics")]
                if any(value is not None and not isinstance(value, str) for value in fields):
                    raise ValueError("manifest metadata must be text or null")
                family, checkpoint, component, semantics = [
                    value.strip() if value and value.strip().casefold() not in {"", "unknown"} else None
                    for value in fields
                ]
                if path in found:
                    raise ValueError("duplicate manifest file")
                found[path] = DiscoveredFile(path, family, checkpoint, component, semantics,
                                             SemanticStatus.DECLARED if semantics else SemanticStatus.UNKNOWN,
                                             source)
            return tuple(found[path] for path in sorted(found))
    return tuple(DiscoveredFile(path) for path in sorted({
        local_file(path) for pattern in patterns for path in root.glob(pattern) if path.is_file()
    }))
