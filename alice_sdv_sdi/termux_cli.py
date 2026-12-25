"""Generate local SDV/SDI from base recipes or an explicit experimental consensus."""
import argparse
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory, gettempdir
from time import monotonic
from uuid import uuid4

from mata.streaming import ReadFailure, Status, _reader, read_audio
from . import compatibility_gate as graph
from .audio_integrity import MAX_INPUT_BYTES
from .consensus_weights import BASES, GUIDE_ROLES, Weights, active_weights
from .engines import RECIPES
from .numeric_executor import _calculate_blocks
from .publication import _FileCommit
from .route_integration import _AudioSource, _render_file, _stage_local_consensus

_ROUTE_INPUTS = {
    "rr-b": {"B": "rr_b"},
    "rr-a-minus-d": {"A": "rr_a", "D": "rr_d"},
    "k-e": {"E": "k_e"},
    "k-c-plus-d": {"C": "k_c", "D": "k_d"},
}
_INPUTS = {"mix", *(sid for slots in _ROUTE_INPUTS.values() for sid in slots.values())}
_CONSENSUS_BRANCHES = {"sdv-consensus": "SDV", "sdi-consensus": "SDI"}
_CORE_4 = frozenset({"mt_171", "mt_4", "mt_163", "mt_189"})
_METHODS = ("weighted_mean", "median", "huber")
_SONG_FOLDER = "CodeRabbit_Audios"


@dataclass(frozen=True)
class _WeightedOperand:
    source: graph.Artifact | str
    numerator: int
    denominator: int

    def coefficient(self):
        return self.numerator / self.denominator


@dataclass(frozen=True)
class _WeightedStep:
    id: str
    operands: tuple[_WeightedOperand, ...]


@dataclass(frozen=True)
class _LocalOperation:
    song_id: str
    run_id: str
    attempt_id: str
    candidate_id: str
    recipe_revision: str
    engine: str
    frame_count: int
    steps: tuple[graph.Step | _WeightedStep, ...]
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


def _consensus_spec(data, branch, method):
    configs = data.get("consensus")
    spec = configs.get(branch) if type(configs) is dict else None
    weighted = type(spec) is dict and spec.keys() == {"base_numerator", "denominator", "guides"}
    if not weighted and (method == "weighted_mean" or type(spec) is not dict or spec.keys() != {"guides"}):
        if method != "weighted_mean":
            raise ValueError(f"{branch}: specify guides or a complete weighted consensus configuration")
        raise ValueError(f"{branch}: specify consensus base_numerator, denominator and guides")
    guides = spec["guides"]
    if type(guides) is not dict:
        raise ValueError(f"{branch}: guides must map Core-4 model IDs to weighted entries")
    missing = sorted(_CORE_4 - guides.keys())
    extra = sorted(guides.keys() - _CORE_4)
    if missing or extra:
        raise ValueError(f"{branch}: expected exactly Core-4; missing={missing}, unexpected={extra}")
    paths = {}
    terms = []
    fields = {"path", "role", "numerator"} if weighted else {"path", "role"}
    for model in sorted(_CORE_4):
        guide = guides[model]
        if type(guide) is not dict or guide.keys() != fields:
            raise ValueError(f"{branch}/{model}: guide requires " + ", ".join(sorted(fields)))
        if guide["role"] != GUIDE_ROLES[branch]:
            raise ValueError(f"{branch}/{model}: expected role {GUIDE_ROLES[branch]}")
        if weighted:
            numerator = guide["numerator"]
            if type(numerator) is not int or numerator <= 0:
                raise ValueError(f"{branch}/{model}: numerator must be a positive integer")
            terms.append((model, numerator))
        paths[f"guide:{model}"] = guide["path"]
    if not weighted:
        return None, None, paths
    weights = Weights(spec["base_numerator"], spec["denominator"], tuple(terms))
    active = active_weights(weights)
    return weights, active, paths


def _weighted_steps(branch, artifacts, weights, active):
    base_id = BASES[branch][0]
    denominator = weights.denominator
    terms = (_WeightedOperand(artifacts[base_id], weights.base_numerator, denominator), *(
        _WeightedOperand(artifacts[f"guide:{model}"], active[model], denominator)
        for model in sorted(active)))
    return (_WeightedStep("estimate-anchored-linear-v1", terms),
            _WeightedStep("mix-minus-estimate-v1", (
                _WeightedOperand(artifacts["mix"], 1, 1),
                _WeightedOperand("estimate-anchored-linear-v1", -1, 1))))


def _song_root(paths):
    root = next((parent for parent in paths["mix"].parents if parent.name == _SONG_FOLDER), None)
    if root is None:
        raise ValueError(f"mix: expected an input under the song's {_SONG_FOLDER} directory")
    for sid, path in paths.items():
        if not path.is_relative_to(root):
            raise ValueError(f"{sid}: expected an input inside the same song directory as the Mix")
    return root


def _song_title(root):
    from unicodedata import category

    title = root.parent.name
    if (not title or title in {".", ".."} or any(
            char in "/\\" or category(char) == "Cc" for char in title)
            or len(os.fsencode(title + "_[SDV].wav")) > 255):
        raise ValueError("song directory name cannot be used as an exact output title")
    return title


def _real_directory(path):
    path.mkdir(exist_ok=True, mode=0o700)
    if path.is_symlink() or not path.is_dir():
        raise ValueError(f"{path} must be a directory, not a symlink")
    return path


def _results_dir(root):
    return _real_directory(root / "Prueba_B")


def _song_dir(root):
    title = _song_title(root)
    return _real_directory(_results_dir(root) / title)


def _save_consensus(root, result, op, method, report):
    directory = _real_directory(_song_dir(root) / method)
    final = directory / f"{_song_title(root)}_[{op.engine}].wav"
    return _deliver_consensus(root, result, op, method, report, final=final)


def _write_json(stream, data):
    json.dump(data, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
    stream.flush()
    os.fsync(stream.fileno())


def _deliver_consensus(root, result, op, method, report, *, final):
    record = final.with_suffix(".json")
    for path in (final, record):
        if os.path.lexists(path):
            raise FileExistsError(f"output already exists: {path}")
    manifest = {
        "status": "COMPLETE",
        "domain": report["domain"],
        "song_id": op.song_id,
        "run_id": op.run_id,
        "branch": op.engine,
        "recipe": op.candidate_id,
        "recipe_revision": op.recipe_revision,
        "consensus_method": method,
        "inputs": {sid: {"path": str(Path(info["path"]).relative_to(root)), "sha256": info["sha256"]}
                   for sid, info in report["inputs"].items()},
        "result": {"file": final.name, "sha256": result.sha256, "frames": result.frames,
                   "sample_rate": op.sample_rate, "channels": list(op.channels)},
        "warnings": {key: report[key] for key in ("provenance", "acoustic_compatibility",
                     "acoustic_alignment", "phase_fidelity", "physical_channel_identity")},
    }
    if method == "weighted_mean":
        manifest["weights"] = {
            "denominator": op.steps[0].operands[0].denominator,
            "numerators": {term.source.id: term.numerator for term in op.steps[0].operands},
        }
    created = []
    try:
        # Copy only the closed, verified result across mounts. No audio is decoded here.
        digest = hashlib.sha256()
        with result.path.open("rb") as source, final.open("xb") as dest:
            created.append(final)
            while chunk := source.read(1024 * 1024):
                if dest.write(chunk) != len(chunk):
                    raise OSError("short WAV delivery write")
                digest.update(chunk)
            dest.flush()
            os.fsync(dest.fileno())
        if digest.hexdigest() != result.sha256:
            raise ValueError("result hash changed while saving to the song directory")
        # The manifest is written last; a run without a complete manifest is incomplete.
        with record.open("x", encoding="utf-8") as stream:
            created.append(record)
            _write_json(stream, manifest)
    except BaseException as exc:
        try:
            for path in reversed(created):
                path.unlink(missing_ok=True)
        except OSError as cleanup:
            exc.add_note(f"could not clean incomplete delivery {final}: {cleanup}")
        raise
    return final


def _inspect_consensus_input(files, sid):
    """Read format metadata and hash the encoded file; decode samples during calculation."""
    with files.open_artifact(sid) as (_, stream):
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= MAX_INPUT_BYTES:
            raise ValueError(f"{sid}: expected a nonempty regular file within {MAX_INPUT_BYTES} bytes")
        try:
            with _reader(stream, st.st_size, wav_only=sid != "mix") as (info, _, _):
                pass
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        except (OSError, ValueError, RuntimeError) as exc:
            raise ValueError(f"{sid}: {exc}") from exc
        return info, digest


def _read_job(job):
    with job.open("rb") as stream:
        raw = stream.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("job JSON exceeds 65536 bytes")
    data = json.loads(raw, object_pairs_hook=_unique)
    if type(data) is not dict or data.keys() - (_INPUTS | {"consensus"}):
        raise ValueError("job must map known input roles and optional consensus settings")
    return data


def _prepare(job, route=None, method="weighted_mean", *, song_dir=None, job_data=None):
    data = _read_job(job) if job_data is None else job_data.copy()
    branch = _CONSENSUS_BRANCHES.get(route)
    if branch is None:
        selected = _ROUTE_INPUTS if route is None else {route: _ROUTE_INPUTS[route]}
        required = {"mix", *(sid for slots in selected.values() for sid in slots.values())}
    else:
        weights, active, guides = _consensus_spec(data, branch, method)
        required = {"mix", BASES[branch][0], *guides}
        data.update(guides)
    if missing := required - data.keys():
        scope = route if route is not None else "full batch"
        raise ValueError(f"{scope}: missing required inputs: " + ", ".join(sorted(missing)))

    paths, artifacts, infos, identities = {}, {}, {}, set()
    for sid, value in data.items():
        if sid not in required:
            continue
        if type(value) is not str or not value.strip():
            raise ValueError(f"{sid}: expected a file path")
        paths[sid] = ((song_dir or job.parent) / value).resolve(strict=True)
    if branch is not None:
        root = _song_root(paths)
        if song_dir is not None and root != song_dir:
            raise ValueError("Mix must belong to the selected CodeRabbit_Audios directory")
    files = _LocalFiles(paths)
    for sid, path in paths.items():
        st = path.stat()
        if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= MAX_INPUT_BYTES:
            raise ValueError(f"{sid}: expected a nonempty regular file within {MAX_INPUT_BYTES} bytes")
        identity = st.st_dev, st.st_ino
        if identity in identities:
            raise ValueError(f"{sid}: same file assigned to more than one input")
        identities.add(identity)
        if branch is not None:
            info, digest = _inspect_consensus_input(files, sid)
        else:
            result = read_audio(path, lambda _: None)
            info, digest = result.info, result.sha256
            if result.status is not Status.COMPLETE or info is None or not digest:
                raise ValueError(f"{sid}: incomplete M1 read")
        if info.subtype not in ("PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"):
            raise ValueError(f"{sid}: unsupported subtype {info.subtype}")
        artifacts[sid] = graph.Artifact(sid, digest, str(path))
        infos[sid] = info

    mix_info = infos["mix"]
    for sid, info in infos.items():
        if (info.sample_rate, info.channels, info.frames) != (
                mix_info.sample_rate, mix_info.channels, mix_info.frames):
            raise ValueError(f"{sid}: sample rate, channels or frame count differ from Mix")

    run = uuid4().hex
    mix = artifacts["mix"]
    routes = {}
    if branch is not None:
        if method == "weighted_mean":
            revision = "local:anchored-linear-experiment:v1"
            steps = _weighted_steps(branch, artifacts, weights, active)
        else:
            revision = f"local:{method}-experiment:v1"
            estimate = f"estimate-{method}-v1"
            terms = tuple(graph.Operand(artifacts[sid], 1)
                          for sid in (BASES[branch][0], *guides))
            steps = (graph.Step(estimate, terms),
                     graph.Step("mix-minus-estimate-v1", (graph.Operand(mix, 1), graph.Operand(estimate, -1))))
        routes[route] = _LocalRoute(_LocalOperation(
            paths["mix"].stem, run, f"{run}:{route}", route, revision, branch, mix_info.frames, steps))
        return routes, paths, artifacts, infos
    for name, slots in selected.items():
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


def _report(routes, paths, artifacts, infos, method, experimental):
    report = {
        "status": "LOCAL_INPUTS_PREPARED" if experimental else "LOCAL_CHECKS_PASSED",
        "provenance": "USER_DECLARED",
        "acoustic_alignment": "NOT_VERIFIED",
        "phase_fidelity": "NOT_VERIFIED",
        "physical_channel_identity": "NOT_VERIFIED",
        "sample_index_policy": "same-length contiguous L/R frames paired by index; no shifts",
        "inputs": {sid: {"path": str(paths[sid]), "sha256": a.sha256, **asdict(infos[sid])}
                   for sid, a in artifacts.items()},
        "routes": {name: asdict(route.operation) for name, route in routes.items()},
    }
    if experimental:
        report.update(domain="EXPERIMENTAL_LOCAL", acoustic_compatibility="NOT_VERIFIED",
                      consensus_method=method)
    return report


def _scratch_directory(output, root):
    scratch = output.resolve(strict=True) if output is not None else Path(gettempdir()).resolve()
    if output is not None:
        info = scratch.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("output must be a private directory owned by the Termux user")
    if root is not None and scratch.is_relative_to(root / "Prueba_B"):
        raise ValueError("consensus scratch directory must be outside Prueba_B")
    return scratch


def _run_route(name, route, inputs, infos, files, scratch, estimator, *, root=None,
               report=None, method=None, target=None, campaign_wav=None, progress=None):
    attempt = _FileCommit()
    op = route.operation
    try:
        with ExitStack() as stack:
            private = stack.enter_context(TemporaryDirectory(prefix=".alice-", dir=scratch))
            source = _AudioSource(inputs, files, op.frame_count, stack, private, infos)

            def calculate(staging):
                return _calculate_blocks(
                    op, inputs, source, staging, domain="LOCAL",
                    local_coefficient=_WeightedOperand.coefficient
                    if root is not None and estimator is None else None,
                    local_estimator=(op.steps[0].id, estimator) if estimator is not None else None,
                    progress=progress)

            if root is None:
                result = _render_file(private, target, route, calculate, attempt, "LOCAL")
                final = result.path
            else:
                result = _stage_local_consensus(private, route, calculate)
                final = (_save_consensus(root, result, op, method, report) if campaign_wav is None
                         else _deliver_consensus(root, result, op, method, report, final=campaign_wav))
    except BaseException as exc:
        if root is None:
            attempt.reconcile(exc)
        raise
    published = {"route": name, "wav": str(final), "sha256": result.sha256, "frames": result.frames}
    if root is not None:
        published["domain"] = "EXPERIMENTAL_LOCAL"
    return published


def _progress_line(message):
    try:
        print(message, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        # A closed or unavailable progress stream must not affect audio delivery.
        pass


def _campaign_progress(completed, state, *, method=None, branch=None, detail=None, expected=6):
    context = f" | {method} / {branch}" if method is not None else ""
    extra = f" | {detail}" if detail else ""
    label = "Campaña" if expected == 6 else "Pareja"
    _progress_line(f"{label}: {completed}/{expected} resultados completados ({completed * 100 // expected}%)"
                   f"{context} | Estado: {state}{extra}")


def _wav_progress(completed, method, branch, progress=_campaign_progress):
    started = monotonic()
    last_update = None

    def report(frames, total):
        nonlocal last_update
        now = monotonic()
        if last_update is not None and frames != total and now - last_update < 1:
            return
        last_update = now
        filled = 10 * frames // total
        bar = "█" * filled + "░" * (10 - filled)
        minutes, seconds = divmod(int(now - started), 60)
        progress(completed, "PROCESANDO", method=method, branch=branch,
                 detail=f"WAV {bar} {100 * frames // total}% | Frames: {frames:,} / {total:,}"
                        f" | Tiempo: {minutes:02d}:{seconds:02d}")

    return report


def _batch_status(completed, expected, interrupted):
    if interrupted:
        return "INTERRUPTED"
    return "COMPLETE" if completed == expected else "INCOMPLETE"


def _execute_pair(job, data, root, scratch, method, directory, input_hashes, *,
                  progress, complete=0, interrupted=False):
    from .local_consensus import block_estimator

    file_title = directory.parent.name
    start_count = complete
    branches = []
    for name, branch in _CONSENSUS_BRANCHES.items():
        row = {"method": method, "branch": branch}
        if interrupted:
            row.update(status="NOT_RUN")
        else:
            try:
                progress(complete, "PREPARANDO ENTRADAS", method=method, branch=branch)
                estimator = None if method == "weighted_mean" else block_estimator(method)
                routes, paths, artifacts, infos = _prepare(
                    job, name, method, song_dir=root, job_data=data)
                hashes = {paths[sid]: artifact.sha256 for sid, artifact in artifacts.items()}
                if any(input_hashes.get(path, digest) != digest for path, digest in hashes.items()):
                    raise ValueError("input changed between runs")
                input_hashes.update(hashes)
                wav = directory / f"{file_title}_[{branch}].wav"
                progress(complete, "INICIANDO WAV", method=method, branch=branch)
                row.update(_run_route(
                    name, routes[name], artifacts, infos, _LocalFiles(paths), scratch, estimator,
                    root=root, method=method, report=_report(routes, paths, artifacts, infos, method, True),
                    campaign_wav=wav, progress=_wav_progress(complete, method, branch, progress)))
            except (OSError, ValueError, ReadFailure, RecursionError) as exc:
                row.update(status="FAILED", error=f"{type(exc).__name__}: {exc}",
                           notes=list(getattr(exc, "__notes__", ())))
                progress(complete, "FALLÓ", method=method, branch=branch,
                         detail=row["error"])
            except KeyboardInterrupt:
                interrupted = True
                row.update(status="INTERRUPTED")
                progress(complete, "INTERRUMPIDO", method=method, branch=branch)
            else:
                row.update(status="COMPLETE", manifest=str(wav.with_suffix(".json")))
                complete += 1
                progress(complete, "COMPLETADO", method=method, branch=branch)
        branches.append(row)
    completed = complete - start_count
    report = {"status": _batch_status(completed, len(_CONSENSUS_BRANCHES), interrupted),
              "method": method, "completed": completed, "expected": len(_CONSENSUS_BRANCHES),
              "results": branches}
    with (directory / "execution_report.json").open("x", encoding="utf-8") as stream:
        _write_json(stream, report)
    return report


def _batch_job(job):
    data = _read_job(job)
    if not isinstance(data.get("mix"), str) or not data["mix"].strip():
        raise ValueError("mix: expected a file path")
    return data


def _pair(job, root, scratch, method):
    data = _batch_job(job)
    directory = _song_dir(root) / method
    # Reserve the entire method before either branch can start or publish.
    directory.mkdir(mode=0o700, exist_ok=False)

    def progress(completed, state, **details):
        _campaign_progress(completed, state, expected=len(_CONSENSUS_BRANCHES), **details)

    _progress_line(f"PRUEBA B — {directory.parent.name} | {method}")
    progress(0, "INICIADA")
    report = _execute_pair(job, data, root, scratch, method, directory, {}, progress=progress)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    status = report["status"]
    progress(report["completed"], "PAREJA " + {
        "COMPLETE": "COMPLETADA", "INCOMPLETE": "INCOMPLETA", "INTERRUPTED": "INTERRUMPIDA"}[status])
    return 130 if status == "INTERRUPTED" else int(status != "COMPLETE")


def _campaign(job, root, scratch):
    data = _batch_job(job)
    file_title = _song_title(root)
    campaign = _results_dir(root) / file_title
    # A campaign reserves the exact title and never replaces an earlier delivery.
    campaign.mkdir(mode=0o700)
    outcomes = []
    input_hashes = {}
    interrupted = False
    complete = 0
    _progress_line(f"PRUEBA B — {file_title}")
    _campaign_progress(complete, "INICIADA")
    for method in _METHODS:
        directory = campaign / method
        directory.mkdir(mode=0o700)
        report = _execute_pair(job, data, root, scratch, method, directory, input_hashes,
                               progress=_campaign_progress, complete=complete, interrupted=interrupted)
        complete += report["completed"]
        interrupted = report["status"] == "INTERRUPTED"
        outcomes.extend(report["results"])
    status = _batch_status(complete, 6, interrupted)
    summary = {"status": status, "campaign": str(campaign), "completed": complete,
               "expected": 6, "results": outcomes}
    with (campaign / "campaign_summary.json").open("x", encoding="utf-8") as stream:
        _write_json(stream, summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    _campaign_progress(complete, "CAMPAÑA " + {
        "COMPLETE": "COMPLETADA", "INCOMPLETE": "INCOMPLETA", "INTERRUPTED": "INTERRUMPIDA"}[status])
    return 130 if interrupted else int(complete != 6)


def _inspect_pair(job, root, method):
    data = _batch_job(job)
    branches = {}
    for name, branch in _CONSENSUS_BRANCHES.items():
        routes, paths, artifacts, infos = _prepare(job, name, method, song_dir=root, job_data=data)
        branches[branch] = _report(routes, paths, artifacts, infos, method, True)
    print(json.dumps({"status": "LOCAL_INPUTS_PREPARED", "method": method, "branches": branches},
                     ensure_ascii=False), flush=True)
    return 0


def _campaign_job(song_dir):
    named = song_dir / f"{song_dir.parent.name}.json"
    legacy = song_dir / "trabajo.json"
    for candidate in (named, legacy):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f'No se encontró la configuración de Prueba B. Se esperaba "{named}" o "{legacy}". '
        "También puedes indicar la ruta con --job."
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "run", "pair", "campaign"))
    parser.add_argument("--job", type=Path, help="JSON mapping of input roles to paths")
    parser.add_argument("--song-dir", type=Path,
                        help="CodeRabbit_Audios directory for consensus "
                             "(<song directory name>.json, then trabajo.json)")
    parser.add_argument("--route", choices=(*_ROUTE_INPUTS, *_CONSENSUS_BRANCHES), action="append",
                        help="select a legacy route (Prueba B: use pair or campaign to deliver SDV + SDI)")
    parser.add_argument("--method", choices=_METHODS, help="consensus method (default: weighted_mean)")
    parser.add_argument("--output", type=Path,
                        help="private output for base recipes; optional scratch directory for consensus")
    args = parser.parse_args(argv)
    if args.route is not None and len(args.route) != 1:
        parser.error("select one recipe per invocation")
    selected_route = args.route[0] if args.route else None
    campaign = args.mode == "campaign"
    pair = args.mode == "pair"
    inspect_pair = args.mode in {"prepare", "check"} and args.song_dir is not None and not args.route
    if pair and (args.song_dir is None or args.route or args.method is None):
        parser.error("pair requires --song-dir and --method and selects both branches")
    if campaign and (args.song_dir is None or args.route or args.method):
        parser.error("campaign requires --song-dir and selects both branches and all methods")
    if (not (campaign or pair or inspect_pair) and args.song_dir is not None
            and selected_route not in _CONSENSUS_BRANCHES):
        parser.error("--song-dir requires sdv-consensus or sdi-consensus")
    if args.job is None and args.song_dir is None:
        parser.error("--job is required unless --song-dir is supplied")
    if args.mode == "run" and args.output is None and selected_route not in _CONSENSUS_BRANCHES:
        parser.error("--output is required for base recipes")
    if args.method is not None and not (pair or inspect_pair) and selected_route not in _CONSENSUS_BRANCHES:
        parser.error("--method requires pair, paired prepare/check, or a consensus route")
    method = args.method or "weighted_mean"
    try:
        song_dir = None
        if args.song_dir is not None:
            song_dir = args.song_dir.resolve(strict=True)
            if song_dir.name != _SONG_FOLDER or not song_dir.is_dir():
                raise ValueError("--song-dir must identify the song's CodeRabbit_Audios directory")
        job = args.job
        if campaign or pair or inspect_pair:
            if job is None:
                job = _campaign_job(song_dir)
            if inspect_pair:
                return _inspect_pair(job, song_dir, method)
            scratch = _scratch_directory(args.output, song_dir)
            return _campaign(job, song_dir, scratch) if campaign else _pair(job, song_dir, scratch, method)
        if job is None:
            job = _campaign_job(song_dir) if args.mode == "run" else song_dir / "trabajo.json"
        estimator = None
        if args.mode == "run" and method != "weighted_mean":
            from .local_consensus import block_estimator

            estimator = block_estimator(method)
        routes, paths, artifacts, infos = _prepare(job, selected_route, method, song_dir=song_dir)
        experimental = bool(routes.keys() & _CONSENSUS_BRANCHES.keys())
        report = _report(routes, paths, artifacts, infos, method, experimental)
        print(json.dumps(report, ensure_ascii=False), flush=True)
        if args.mode != "run":
            return 0

        root = _song_root(paths) if experimental else None
        scratch = _scratch_directory(args.output, root)
        targets = {} if experimental else {
            name: scratch / f"{route.operation.engine}_{name}.wav" for name, route in routes.items()}
        for target in targets.values():
            if os.path.lexists(target):
                raise FileExistsError(f"output already exists: {target}")

        files = _LocalFiles(paths)
        for name, route in routes.items():
            inputs = artifacts if experimental else {
                sid: artifacts[sid] for sid in ("mix", *_ROUTE_INPUTS[name].values())}
            published = _run_route(name, route, inputs, infos, files, scratch, estimator,
                                   root=root, report=report, method=method, target=targets.get(name))
            print(json.dumps(published), flush=True)
        return 0
    except (OSError, ValueError, ReadFailure, RecursionError) as exc:
        if campaign or pair:
            _progress_line("Estado: " + ("CAMPAÑA FALLIDA" if campaign else "PAREJA FALLIDA"))
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    except KeyboardInterrupt as exc:
        if campaign or pair:
            _progress_line("Estado: " + ("CAMPAÑA INTERRUMPIDA" if campaign else "PAREJA INTERRUMPIDA"))
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
