"""Local SDV/SDI from seven explicitly selected audio files."""
import argparse
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from mata.streaming import ReadFailure, Status, read_audio
from . import _atomic_publish, compatibility_gate as graph
from .audio_integrity import MAX_INPUT_BYTES
from .engines import RECIPES
from .numeric_executor import _calculate_blocks
from .publication import _FileCommit
from .route_integration import _AudioSource, _render_file

_ROUTE_INPUTS = {
    "rr-b": {"B": "rr_b"},
    "rr-a-minus-d": {"A": "rr_a", "D": "rr_d"},
    "k-e": {"E": "k_e"},
    "k-c-plus-d": {"C": "k_c", "D": "k_d"},
}
_INPUTS = {"mix", *(sid for slots in _ROUTE_INPUTS.values() for sid in slots.values())}


@dataclass(frozen=True)
class _LocalOperation:
    song_id: str
    run_id: str
    attempt_id: str
    candidate_id: str
    recipe_revision: str
    engine: str
    frame_count: int
    steps: tuple[graph.Step, ...]
    sample_rate: int = 44100
    channels: tuple[str, str] = ("L", "R")


@dataclass(frozen=True)
class _LocalRoute:
    operation: _LocalOperation


class _LocalFiles:
    def __init__(self, paths):
        self.paths = paths

    @contextmanager
    def open_artifact(self, source_id):
        path = self.paths[source_id]
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(path, flags), "rb") as stream:
            yield str(path), stream


def _unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate input key: {key}")
        data[key] = value
    return data


def _prepare(job):
    with job.open("rb") as stream:
        raw = stream.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("job JSON exceeds 65536 bytes")
    data = json.loads(raw, object_pairs_hook=_unique)
    if type(data) is not dict or data.keys() != _INPUTS:
        raise ValueError("job must contain exactly: " + ", ".join(sorted(_INPUTS)))

    paths, artifacts, infos, identities = {}, {}, {}, set()
    for sid, value in data.items():
        if type(value) is not str or not value.strip():
            raise ValueError(f"{sid}: expected a file path")
        path = (job.parent / value).resolve(strict=True)
        st = path.stat()
        if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= MAX_INPUT_BYTES:
            raise ValueError(f"{sid}: expected a nonempty regular file within {MAX_INPUT_BYTES} bytes")
        identity = st.st_dev, st.st_ino
        if identity in identities:
            raise ValueError(f"{sid}: same file assigned to more than one input")
        identities.add(identity)
        result = read_audio(path, lambda _: None)
        info = result.info
        if result.status is not Status.COMPLETE or info is None or not result.sha256:
            raise ValueError(f"{sid}: incomplete M1 read")
        if info.subtype not in ("PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"):
            raise ValueError(f"{sid}: unsupported subtype {info.subtype}")
        paths[sid] = path
        artifacts[sid] = graph.Artifact(sid, result.sha256, str(path))
        infos[sid] = info

    mix_info = infos["mix"]
    for sid, info in infos.items():
        if (info.sample_rate, info.channels, info.frames) != (
                mix_info.sample_rate, mix_info.channels, mix_info.frames):
            raise ValueError(f"{sid}: sample rate, channels or frame count differ from Mix")

    run = uuid4().hex
    mix = artifacts["mix"]
    routes = {}
    for name, slots in _ROUTE_INPUTS.items():
        recipe = next(r for r in RECIPES if r.id == name)
        terms = tuple(graph.Operand(artifacts[slots[slot]], sign)
                      for slot, sign, _ in recipe.terms)
        nodes = (graph.Step("estimate-v1", terms),) if len(terms) > 1 else ()
        estimate = "estimate-v1" if nodes else terms[0].source
        steps = (*nodes, graph.Step("mix-minus-estimate-v1",
                                   (graph.Operand(mix, 1), graph.Operand(estimate, -1))))
        routes[name] = _LocalRoute(_LocalOperation(
            paths["mix"].stem, run, f"{run}:{name}", name, f"engines:v1:{name}",
            recipe.engine.value, mix_info.frames, steps))
    return routes, paths, artifacts, infos


_EMULATED_STORAGE = Path("/storage/emulated")


def _output_directory(path):
    output = path.resolve(strict=True)
    info = output.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("output must be an existing directory")
    if _atomic_publish._android() and output.is_relative_to(_EMULATED_STORAGE):
        parts = output.relative_to(_EMULATED_STORAGE).parts
        if len(parts) >= 2 and parts[0].isascii() and parts[0].isdecimal():
            return output, True
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("output must be a private directory or an Android shared storage directory")
    return output, False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "run"))
    parser.add_argument("--job", type=Path, required=True, help="JSON mapping of input roles to paths")
    parser.add_argument("--output", type=Path, help="existing private or Android shared output directory for run")
    args = parser.parse_args(argv)
    if args.mode == "run" and args.output is None:
        parser.error("--output is required for run")
    try:
        routes, paths, artifacts, infos = _prepare(args.job)
        report = {
            "status": "LOCAL_CHECKS_PASSED",
            "provenance": "USER_DECLARED",
            "acoustic_alignment": "NOT_VERIFIED",
            "phase_fidelity": "NOT_VERIFIED",
            "physical_channel_identity": "NOT_VERIFIED",
            "sample_index_policy": "same-length contiguous L/R frames paired by index; no shifts",
            "inputs": {sid: {"path": str(paths[sid]), "sha256": a.sha256, **asdict(infos[sid])}
                       for sid, a in artifacts.items()},
            "routes": {name: asdict(route.operation) for name, route in routes.items()},
        }
        print(json.dumps(report, ensure_ascii=False), flush=True)
        if args.mode != "run":
            return 0

        output, shared = _output_directory(args.output)
        targets = {name: output / f"{route.operation.engine}_{name}.wav" for name, route in routes.items()}
        for target in targets.values():
            if os.path.lexists(target):
                raise FileExistsError(f"output already exists: {target}")

        atomic_move = None
        if shared:
            try:
                atomic_move = _atomic_publish._native_rename()
                _atomic_publish._probe(atomic_move, output)
            except OSError as exc:
                exc.add_note(f"Cannot publish safely in {output}; check storage permissions "
                             "or select a private Termux output directory")
                raise

        files = _LocalFiles(paths)
        for name, route in routes.items():
            attempt = _FileCommit()
            op = route.operation
            inputs = {sid: artifacts[sid] for sid in ("mix", *_ROUTE_INPUTS[name].values())}
            try:
                with ExitStack() as stack:
                    private = stack.enter_context(TemporaryDirectory(
                        prefix=".alice-", dir=Path.home() if shared else output))
                    delivery = (Path(stack.enter_context(TemporaryDirectory(
                        prefix=".alice-delivery-", dir=output))) if shared else None)
                    source = _AudioSource(inputs, files, op.frame_count, stack, private, infos)
                    result = _render_file(
                        private, targets[name], route,
                        lambda staging: _calculate_blocks(op, inputs, source, staging, domain="LOCAL"),
                        attempt, "LOCAL", delivery=delivery, atomic_move=atomic_move,
                    )
            except BaseException as exc:
                attempt.reconcile(exc)
                raise
            print(json.dumps({"route": name, "wav": str(result.path),
                              "sha256": result.sha256, "frames": result.frames}), flush=True)
        return 0
    except (OSError, ValueError, ReadFailure, RecursionError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    except KeyboardInterrupt as exc:
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
