"""Prepare, check and run the four accredited routes from a local shell."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import stat
import sys

from mata.streaming import ReadFailure, Status, read_audio
from . import compatibility_gate as gate
from .engines import Engine
from .file_host_registry import FileRegistry, object_fields, parse_json, read_json
from .m1_binding import bind_m1_results
from .publication import BranchTarget, _FileCommit
from .route_adapter import HostRoute, HostSource, PreparedRoute, prepare
from .route_integration import run_accredited_route
from .trusted_host import MAX_INPUT_BYTES, TrustedHost, _encode

_ROUTES = {
    "rr-b": Engine.SDV, "rr-a-minus-d": Engine.SDV,
    "k-e": Engine.SDI, "k-c-plus-d": Engine.SDI,
}


def _text(value, name):
    if type(value) is not str or not value.strip():
        raise ValueError(f"{name}: expected a nonempty string")
    return value


def load_job(path):
    job = object_fields(parse_json(read_json(path)),
                        "manifest routes", "job")
    manifest = object_fields(job["manifest"], "schema_version song_id run_id mix passes stems derivations",
                             "manifest")
    specs = object_fields(job["routes"], " ".join(_ROUTES), "routes")
    attempts = set()
    for name, spec in specs.items():
        object_fields(spec, "attempt_id pass_id path_revision", name)
        for key, value in spec.items():
            _text(value, f"{name}.{key}")
        attempts.add(spec["attempt_id"])
    if len(attempts) != len(_ROUTES):
        raise ValueError("attempt_id must be distinct for each route")
    stems = manifest["stems"]
    if type(stems) is not list or len(stems) != 6:
        raise ValueError("exactly six stem declarations are required")
    declarations = [manifest["mix"], *(item["artifact"] for item in stems)]
    sources, results = {}, {}
    identities, references = set(), set()
    for artifact in declarations:
        object_fields(artifact, "source_id location path m1_reference", "job source")
        sid = _text(artifact["source_id"], "source_id")
        ref = _text(artifact["location"], "location")
        local = Path(_text(artifact["path"], "path"))
        if not local.is_absolute():
            local = path.resolve().parent / local
        local = local.resolve(strict=True)
        info = local.stat()
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_INPUT_BYTES:
            raise ValueError(f"{sid}: expected a nonempty regular file within {MAX_INPUT_BYTES} bytes")
        identity = info.st_dev, info.st_ino
        if sid in sources or identity in identities or ref in references:
            raise ValueError(f"{sid}: duplicated source ID, file or immutable reference")
        identities.add(identity)
        references.add(ref)
        result = read_audio(local, lambda _: None)
        if result.status is not Status.COMPLETE or result.info is None or not result.sha256:
            raise ValueError(f"{sid}: incomplete M1 read")
        if result.info.subtype not in ("PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"):
            raise ValueError(f"{sid}: unsupported input subtype {result.info.subtype}")
        sources[sid] = (ref, local)
        results[sid] = result
        del artifact["path"]
        artifact.update(sha256=result.sha256, m1=asdict(result))
        artifact["m1"]["status"] = result.status.value

    binding = bind_m1_results(manifest, results)
    if binding.catalog is None:
        raise ValueError(f"manifest or M1 binding rejected: {binding.diagnostics}")
    run = binding.catalog.run
    source_refs = {ref.source_id: HostSource(ref, ref.location) for ref in binding.ingestion.sources}
    mix = source_refs[run.mix.source_id]
    routes = {}
    used = {run.mix.source_id}
    for name, branch in _ROUTES.items():
        spec = specs[name]
        plans = binding.catalog.sdv if branch is Engine.SDV else binding.catalog.sdi
        matches = [p for p in plans if p.candidate.recipe_id == name
                   and p.candidate.origin.pass_id == spec["pass_id"]]
        if len(matches) != 1:
            raise ValueError(f"{name}: expected one candidate for pass {spec['pass_id']}")
        c = matches[0].candidate
        origin = c.origin
        stems = {stem.artifact.source_id for stem in c.stems}
        used.update(stems)
        config = gate.Configuration(
            origin.provider, origin.family.value, origin.model, origin.checkpoint,
            origin.version, origin.config_sha256, spec["path_revision"],
            ",".join(stem.slot for stem in c.stems),
            str(origin.add_opt2) if origin.add_opt2 is not None else None,
        )
        host_route = HostRoute(c.id, run.song_id, run.run_id, origin.pass_id, name, config,
                               gate.Artifact(mix.declaration.source_id, mix.declaration.sha256, mix.immutable_ref),
                               (mix, *(source_refs[sid] for sid in sorted(stems))))
        route = prepare(binding, branch, c, spec["attempt_id"], {c.id: host_route})
        if not isinstance(route, PreparedRoute):
            raise ValueError(f"{name}: {route.field}: {route.message}")
        routes[name] = route
    if used != sources.keys():
        raise ValueError("the four routes must use the Mix and the six declared stems")
    return routes, sources, results


def _check(routes, host, registry):
    allowed = True
    for name, route in routes.items():
        outcome = host.authorize(route)
        allowed_here = outcome.status is gate.Status.ADMISSIBLE and outcome.authorization is not None
        allowed &= allowed_here
        missing = ([
            {"step": c.step_id, "property": c.property.value, "finding": c.finding.value,
             "reason": c.reason}
            for c in outcome.decision.criteria if c.finding is not gate.Finding.ACCREDITED
        ] if outcome.decision else [])
        print(json.dumps({"route": name, "attempt_id": route.operation.attempt_id,
                          "status": outcome.status.value, "reason": registry.problem or outcome.reason,
                          "criteria_not_accredited": missing}, ensure_ascii=False), flush=True)
    return allowed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "run"))
    parser.add_argument("--job", type=Path, required=True, help="input declarations with paths and pass provenance")
    parser.add_argument("--registry", type=Path, help="private snapshot independently supplied by the host")
    parser.add_argument("--output", type=Path, help="existing private output directory for run")
    args = parser.parse_args(argv)
    if args.mode != "prepare" and args.registry is None:
        parser.error("--registry is required for check and run")
    if args.mode == "run" and args.output is None:
        parser.error("--output is required for run")
    try:
        routes, sources, results = load_job(args.job)
        if args.mode == "prepare":
            print(json.dumps({"operations": {name: _encode(r.operation) for name, r in routes.items()},
                              "m1": {sid: asdict(result) for sid, result in results.items()}},
                             ensure_ascii=False, indent=2))
            return 0
        registry = FileRegistry(args.registry, routes.values(), sources)
        host = TrustedHost(registry)
        if not _check(routes, host, registry):
            return 2
        if args.mode == "check":
            return 0

        output = args.output.resolve(strict=True)
        info = output.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("output must be a private directory owned by the Termux user")
        targets = {name: output / f"{branch.value}_{name}.wav" for name, branch in _ROUTES.items()}
        for target in targets.values():
            if os.path.lexists(target):
                raise FileExistsError(f"output already exists: {target}")

        for name, route in routes.items():
            attempt = _FileCommit()
            try:
                result = run_accredited_route(
                    route, host, BranchTarget(_ROUTES[name].value, str(targets[name])), attempt=attempt)
            except (Exception, KeyboardInterrupt) as exc:
                print(f"{name}: {exc or type(exc).__name__}", file=sys.stderr)
                if registry.problem:
                    print(registry.problem, file=sys.stderr)
                confirmed = attempt.confirmed_result()
                if confirmed is not None:
                    print(f"{name}: already published {confirmed.path}; SHA-256 {confirmed.sha256}", file=sys.stderr)
                for note in getattr(exc, "__notes__", ()):
                    print(note, file=sys.stderr)
                return 130 if isinstance(exc, KeyboardInterrupt) else 1
            print(json.dumps({"route": name, "wav": str(result.path),
                              "sha256": result.sha256, "frames": result.frames}), flush=True)
        return 0
    except (OSError, ValueError, ReadFailure, KeyError, TypeError, RecursionError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
