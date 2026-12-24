"""Exercise Prueba B delivery on shared storage with opaque, non-audio bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
from uuid import uuid4

from alice_sdv_sdi.termux_cli import _deliver_consensus


PAYLOAD = b"PRUEBA DE ALMACENAMIENTO FICTICIA: NO ES AUDIO NI UN RESULTADO SDV/SDI.\n"


def _identity(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"se encontró un enlace simbólico en la ruta de trabajo: {path}")
    return info.st_dev, info.st_ino


def _snapshot(root):
    """Record metadata, without opening existing files or following symlinks."""
    entries = {}

    def visit(directory):
        with os.scandir(directory) as contents:
            for entry in contents:
                path = Path(entry.path)
                info = entry.stat(follow_symlinks=False)
                key = str(path.relative_to(root))
                directory_entry = stat.S_ISDIR(info.st_mode)
                entries[key] = (info.st_dev, info.st_ino, info.st_mode,
                                None if directory_entry else info.st_size,
                                None if directory_entry else info.st_mtime_ns)
                if directory_entry:
                    visit(path)

    visit(root)
    return entries


def _read_created(path, identity):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode)
                or (info.st_dev, info.st_ino) != identity or info.st_size > 65536):
            raise RuntimeError(f"archivo de prueba reemplazado o demasiado grande: {path}")
        return stream.read(65537)


def _cleanup_run(results, run, identity, expected_files):
    if _identity(results) != identity:
        raise RuntimeError("Prueba_B cambió durante la prueba; limpieza detenida")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent_fd = os.open(results, flags)
    try:
        parent = os.fstat(parent_fd)
        if (parent.st_dev, parent.st_ino) != identity:
            raise RuntimeError("Prueba_B cambió; limpieza detenida")
        run_fd = os.open(run.name, flags, dir_fd=parent_fd)
        try:
            info = os.fstat(run_fd)
            if (info.st_dev, info.st_ino) != expected_files["directory"]:
                raise RuntimeError(f"la carpeta cambió; revisar manualmente: {run}")
            names = set(os.listdir(run_fd))
            if names != {"SDV.wav", "SDV.json"}:
                raise RuntimeError(f"archivos inesperados; revisar manualmente: {run}")
            for name in names:
                info = os.stat(name, dir_fd=run_fd, follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode) or (info.st_dev, info.st_ino) != expected_files[name]:
                    raise RuntimeError(f"archivo reemplazado; limpieza detenida: {run / name}")
            # Remove only the verified names through the already-open directory.
            for name in ("SDV.json", "SDV.wav"):
                os.unlink(name, dir_fd=run_fd)
        finally:
            os.close(run_fd)
        current = os.stat(run.name, dir_fd=parent_fd, follow_symlinks=False)
        if (current.st_dev, current.st_ino) != expected_files["directory"]:
            raise RuntimeError(f"la carpeta cambió; revisar manualmente: {run}")
        os.rmdir(run.name, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def run_smoke(raw_root):
    supplied = Path(raw_root)
    if supplied.is_symlink() or not supplied.is_dir():
        raise ValueError("la raíz debe ser un directorio existente, no un enlace simbólico")
    root = supplied.resolve(strict=True)
    if root.name != "CodeRabbit_Audios":
        raise ValueError("la raíz debe llamarse CodeRabbit_Audios")
    root_identity = _identity(root)
    before = _snapshot(root)
    results = root / "Prueba_B"
    existed = os.path.lexists(results)
    if existed and (results.is_symlink() or not results.is_dir()):
        raise ValueError("Prueba_B no es un directorio real; no se modificará")
    created_results = False
    result_identity = None
    run = None
    owned = False
    expected_files = None
    failure = None
    run_id = "storage-smoke-" + uuid4().hex
    op = SimpleNamespace(engine="SDV", run_id=run_id, song_id="STORAGE_SMOKE_NOT_AUDIO",
                         candidate_id="STORAGE_SMOKE", recipe_revision="storage-smoke-v1",
                         sample_rate=44100, channels=("L", "R"))
    report = {"domain": "STORAGE_SMOKE_NOT_AUDIO", "inputs": {},
              "provenance": "FICTITIOUS", "acoustic_compatibility": "NOT_APPLICABLE",
              "acoustic_alignment": "NOT_APPLICABLE", "phase_fidelity": "NOT_APPLICABLE",
              "physical_channel_identity": "NOT_APPLICABLE"}
    print(f"Prueba_B ya existía: {'sí' if existed else 'no'}")
    try:
        if not existed:
            results.mkdir(mode=0o700)  # exclusive: fail if another process created it
            created_results = True
        result_identity = _identity(results)
        run = results / f"SDV_median_{run_id}"
        if os.path.lexists(run):
            raise FileExistsError(f"identificador de prueba ocupado: {run}")
        if _identity(root) != root_identity or _identity(results) != result_identity:
            raise RuntimeError("la ruta de trabajo cambió; prueba detenida")
        with tempfile.NamedTemporaryFile(prefix="prueba-b-storage-", mode="w+b") as source:
            source.write(PAYLOAD)
            source.flush()
            fake = SimpleNamespace(path=Path(source.name),
                                   sha256=hashlib.sha256(PAYLOAD).hexdigest(), frames=0)
            run.mkdir(mode=0o700)
            try:
                delivered = _deliver_consensus(root, fake, op, "median", report, final=run / "SDV.wav")
            except BaseException:
                if not any(run.iterdir()):
                    run.rmdir()
                raise
            owned = True
            if delivered != run / "SDV.wav":
                raise RuntimeError("la ruta devuelta no coincide con la ejecución")
            if _identity(root) != root_identity or _identity(results) != result_identity:
                raise RuntimeError("la ruta de trabajo cambió; prueba detenida")
            expected_files = {"directory": _identity(run)}
            for name in ("SDV.wav", "SDV.json"):
                path = run / name
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode):
                    raise RuntimeError(f"archivo inesperado: {path}")
                expected_files[name] = (info.st_dev, info.st_ino)
            data = _read_created(delivered, expected_files["SDV.wav"])
            manifest = json.loads(_read_created(run / "SDV.json", expected_files["SDV.json"]))
            digest = hashlib.sha256(data).hexdigest()
            if (data != PAYLOAD or digest != fake.sha256
                    or manifest["result"]["sha256"] != digest
                    or manifest["result"]["file"] != "SDV.wav"
                    or manifest["run_id"] != run_id):
                raise RuntimeError("contenido, SHA-256 o manifiesto no coinciden")
            print(f"Contenido y SHA-256 verificados: {digest}")
    except BaseException as exc:
        failure = exc
    finally:
        try:
            if _identity(root) != root_identity:
                raise RuntimeError("la raíz cambió; limpieza detenida")
            if owned:
                if expected_files is None:
                    raise RuntimeError(f"identidad de los archivos desconocida; revisar manualmente: {run}")
                _cleanup_run(results, run, result_identity, expected_files)
            elif run is not None and os.path.lexists(run):
                # An error/collision may have left an entry of unknown ownership.
                raise RuntimeError(f"entrada de propiedad no confirmada; revisar manualmente: {run}")
            if created_results:
                if _identity(results) != result_identity:
                    raise RuntimeError("Prueba_B cambió; no se eliminará")
                try:
                    results.rmdir()  # succeeds only when empty
                except OSError:
                    if not any(results.iterdir()):
                        raise
                    print("Prueba_B se conserva porque contiene otros archivos.", file=sys.stderr)
            after = _snapshot(root)
            added = after.keys() - before.keys()
            removed = before.keys() - after.keys()
            modified = {name for name in before.keys() & after.keys() if before[name] != after[name]}
            if added or modified or removed:
                raise RuntimeError(
                    f"cambios entre snapshots: {len(added)} entradas añadidas, "
                    f"{len(modified)} modificadas y {len(removed)} desaparecidas; revisar la carpeta"
                )
            print(f"Metadatos de {len(before)} entradas previas conservados.")
        except BaseException as cleanup:
            if failure is not None:
                failure.add_note(f"limpieza/verificación incompleta: {cleanup}")
            else:
                failure = cleanup
    if failure is not None:
        raise failure
    print("PASS: entrega y limpieza de archivo ficticio; NO es una prueba de audio.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="carpeta CodeRabbit_Audios de la canción")
    args = parser.parse_args()
    try:
        run_smoke(args.root)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
