"""Move two explicitly identified Prueba B runs without decoding audio."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from alice_sdv_sdi._atomic_publish import _android, _native_rename, _probe, commit
from alice_sdv_sdi.termux_cli import _METHODS, _song_title


def _present(path, kind):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if not kind(info.st_mode):
        raise ValueError(f"unexpected file type: {path}")
    return True


def _locate(source, target):
    old = _present(source, stat.S_ISREG)
    new = _present(target, stat.S_ISREG)
    if old and new and not source.samefile(target):
        raise FileExistsError(f"destination already exists: {target}")
    if not (old or new):
        raise FileNotFoundError(f"missing both {source} and {target}")
    return source if old else target


def _sha(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _move(source, target, publish):
    if _locate(source, target) == target:
        return
    if not os.path.lexists(target):
        publish(source, target)
    # With hard-link publication both names may exist, including after an interruption.
    if os.path.lexists(source):
        if not source.samefile(target):
            raise FileExistsError(f"destination already exists: {target}")
        source.unlink()


def migrate(root, method, sdv_run, sdi_run):
    root = Path(root).resolve(strict=True)
    if root.name != "CodeRabbit_Audios" or not root.is_dir() or method not in _METHODS:
        raise ValueError("expected a CodeRabbit_Audios directory and a supported method")
    title = _song_title(root)
    results = root / "Prueba_B"
    song, directory = results / title, results / title / method
    for path in (results, song, directory):
        _present(path, stat.S_ISDIR)
    moves = []
    for branch, run_id in (("SDV", sdv_run), ("SDI", sdi_run)):
        if not re.fullmatch(r"[0-9a-f]{32}", run_id):
            raise ValueError(f"invalid {branch} run ID")
        legacy = results / f"{branch}_{method}_{run_id}"
        if _present(legacy, stat.S_ISDIR) and set(os.listdir(legacy)) - {f"{branch}.wav", "manifest.json"}:
            raise ValueError(f"unexpected entries in {legacy}")
        wav, record = legacy / f"{branch}.wav", legacy / "manifest.json"
        final = directory / f"{title}_[{branch}].wav"
        manifest = final.with_suffix(".json")
        current_wav, current_record = _locate(wav, final), _locate(record, manifest)
        data = json.loads(current_record.read_bytes())
        digest = _sha(current_wav)
        if (data.get("status"), data.get("run_id"), data.get("branch"), data.get("consensus_method"),
                data.get("result", {}).get("file"), data.get("result", {}).get("sha256")) != (
                "COMPLETE", run_id, branch, method, wav.name, digest):
            raise ValueError(f"manifest identity or SHA-256 mismatch: {current_record}")
        moves.append((branch, legacy, wav, record, final, manifest, digest, _sha(current_record)))
    # Validate both runs and all four destinations before moving any file.
    song.mkdir(exist_ok=True, mode=0o700)
    directory.mkdir(exist_ok=True, mode=0o700)
    publish = commit
    if _android() and any(os.path.lexists(source) for _, _, wav, record, *_ in moves
                          for source in (wav, record)):
        # Android shared storage can lack hard links even when Python exposes os.link.
        publish = _native_rename()
        _probe(publish, directory)
    output = {}
    for branch, legacy, wav, record, final, manifest, digest, manifest_digest in moves:
        _move(wav, final, publish)
        if _sha(final) != digest:
            raise ValueError(f"published SHA-256 mismatch: {final}")
        _move(record, manifest, publish)
        if _sha(manifest) != manifest_digest:
            raise ValueError(f"published manifest changed: {manifest}")
        if os.path.lexists(legacy):
            legacy.rmdir()
        output[branch] = {"wav": str(final), "manifest": str(manifest),
                          "sha256_before": digest, "sha256_after": _sha(final)}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--song-dir", required=True, type=Path)
    parser.add_argument("--method", required=True, choices=_METHODS)
    parser.add_argument("--sdv-run", required=True)
    parser.add_argument("--sdi-run", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(migrate(args.song_dir, args.method, args.sdv_run, args.sdi_run),
                         ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        parser.exit(1, f"{type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
