"""Generate local SDV/SDI from base recipes or an explicit experimental consensus."""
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
from . import compatibility_gate as graph
from .audio_integrity import MAX_INPUT_BYTES
from .consensus_weights import BASES, GUIDE_ROLES, Weights, active_weights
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
_CONSENSUS_BRANCHES = {"sdv-consensus": "SDV", "sdi-consensus": "SDI"}
_CORE_4 = frozenset({"mt_171", "mt_4", "mt_163", "mt_189"})
_METHODS = ("weighted_mean", "median", "huber")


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


def _prepare(job, route=None, method="weighted_mean"):
    with job.open("rb") as stream:
        raw = stream.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("job JSON exceeds 65536 bytes")
    data = json.loads(raw, object_pairs_hook=_unique)
    branch = _CONSENSUS_BRANCHES.get(route)
    if type(data) is not dict or data.keys() - (_INPUTS | {"consensus"}):
        raise ValueError("job must map known input roles and optional consensus settings")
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "run"))
    parser.add_argument("--job", type=Path, required=True, help="JSON mapping of input roles to paths")
    parser.add_argument("--route", choices=(*_ROUTE_INPUTS, *_CONSENSUS_BRANCHES), action="append",
                        help="select one recipe or experimental consensus (default: four base routes)")
    parser.add_argument("--method", choices=_METHODS, help="consensus method (default: weighted_mean)")
    parser.add_argument("--output", type=Path, help="existing private output directory for run")
    args = parser.parse_args(argv)
    if args.route is not None and len(args.route) != 1:
        parser.error("select one recipe per invocation")
    if args.mode == "run" and args.output is None:
        parser.error("--output is required for run")
    selected_route = args.route[0] if args.route else None
    if args.method is not None and selected_route not in _CONSENSUS_BRANCHES:
        parser.error("--method requires sdv-consensus or sdi-consensus")
    method = args.method or "weighted_mean"
    try:
        estimator = None
        if args.mode == "run" and method != "weighted_mean":
            from .local_consensus import block_estimator

            estimator = block_estimator(method)
        routes, paths, artifacts, infos = _prepare(args.job, selected_route, method)
        experimental = bool(routes.keys() & _CONSENSUS_BRANCHES.keys())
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
        if experimental:
            report.update(domain="EXPERIMENTAL_LOCAL", acoustic_compatibility="NOT_VERIFIED",
                          consensus_method=method)
        print(json.dumps(report, ensure_ascii=False), flush=True)
        if args.mode != "run":
            return 0

        output = args.output.resolve(strict=True)
        info = output.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("output must be a private directory owned by the Termux user")
        suffix = f"_{method}" if estimator is not None else ""
        targets = {name: output / f"{route.operation.engine}_{name}{suffix}.wav" for name, route in routes.items()}
        for target in targets.values():
            if os.path.lexists(target):
                raise FileExistsError(f"output already exists: {target}")

        files = _LocalFiles(paths)
        for name, route in routes.items():
            attempt = _FileCommit()
            op = route.operation
            inputs = artifacts if experimental else {
                sid: artifacts[sid] for sid in ("mix", *_ROUTE_INPUTS[name].values())}
            try:
                with ExitStack() as stack:
                    private = stack.enter_context(TemporaryDirectory(prefix=".alice-", dir=output))
                    source = _AudioSource(inputs, files, op.frame_count, stack, private, infos)
                    result = _render_file(
                        private, targets[name], route,
                        lambda staging: _calculate_blocks(
                            op, inputs, source, staging, domain="LOCAL",
                            local_coefficient=_WeightedOperand.coefficient
                            if experimental and estimator is None else None,
                            local_estimator=(op.steps[0].id, estimator) if estimator is not None else None),
                        attempt, "LOCAL",
                    )
            except BaseException as exc:
                attempt.reconcile(exc)
                raise
            published = {"route": name, "wav": str(result.path),
                         "sha256": result.sha256, "frames": result.frames}
            if experimental:
                published["domain"] = "EXPERIMENTAL_LOCAL"
            print(json.dumps(published), flush=True)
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
