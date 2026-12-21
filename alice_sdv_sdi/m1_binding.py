"""Bind manifest M1 declarations to host-supplied results; no audio access."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, fields
from typing import Any

from mata.streaming import AudioInfo, Result

from .input_manifest import Ingestion, _artifact, ingest


@dataclass(frozen=True, order=True)
class BindingDiagnostic:
    code: str
    source_id: str
    pass_id: str
    field: str
    message: str


@dataclass(frozen=True)
class BindingEvidence:
    source_id: str
    pass_id: str
    m1_reference: str
    sha256: str | None
    result: Result


@dataclass(frozen=True)
class Binding:
    """Only a fully matched binding exposes the ingestion and catalog."""

    ingestion: Ingestion | None
    evidence: tuple[BindingEvidence, ...]
    diagnostics: tuple[BindingDiagnostic, ...]

    @property
    def catalog(self):
        return self.ingestion.catalog if self.ingestion is not None else None


def bind_m1_results(manifest: Any, results_by_source_id: Any) -> Binding:
    """Match supplied M1 results exactly; the host must establish their provenance.

    Accept a dict of source IDs to Result or a list/tuple of (ID, Result) pairs.
    Pair sequences permit explicit duplicate detection. No result is authenticated.
    """
    try:
        snapshot = deepcopy(manifest)
    except Exception:
        return Binding(None, (), (BindingDiagnostic("invalid_manifest", "", "", "",
                                                     "manifest cannot be snapshotted"),))
    declared = ingest(snapshot)
    if declared.catalog is None:
        def diagnostic_source(issue):
            if issue.kind == "stem" and type(snapshot) is dict and type(snapshot.get("stems")) is list:
                ids = {entry["artifact"]["source_id"] for entry in snapshot["stems"]
                       if type(entry) is dict and entry.get("stem_id") == issue.record_id
                       and type(entry.get("artifact")) is dict
                       and type(entry["artifact"].get("source_id")) is str}
                if len(ids) == 1:
                    return ids.pop()
            if issue.kind == "artifact":
                return issue.record_id
            if (issue.kind == "manifest" and issue.message.startswith(("m1.", "artifact.", "source_id", "location", "m1_reference"))
                    and type(snapshot) is dict and type(snapshot.get("mix")) is dict):
                source_id = snapshot["mix"].get("source_id")
                if type(source_id) is str:
                    return source_id
            return ""

        return Binding(None, (), tuple(sorted(
            BindingDiagnostic("invalid_manifest", diagnostic_source(d), d.pass_id,
                              d.kind, f"{d.record_id}: {d.message}")
            for d in declared.rejected
        )))

    # Reuse the same M1 deserializer, including for stems omitted by the
    # catalog builder. The snapshot makes validation and comparison consistent.
    mix, _ = _artifact(snapshot["mix"])
    expected = {mix.source_id: (mix.read, "", snapshot["mix"]["m1_reference"])}
    for stem in snapshot["stems"]:
        artifact, _ = _artifact(stem["artifact"])
        expected[artifact.source_id] = (artifact.read, stem["pass_id"], stem["artifact"]["m1_reference"])

    diagnostics = []
    groups = defaultdict(list)
    if type(results_by_source_id) is dict:
        entries = tuple(results_by_source_id.items())
    elif type(results_by_source_id) in (tuple, list):
        entries = results_by_source_id
    else:
        return Binding(None, (), (BindingDiagnostic("invalid_results", "", "", "",
                                                     "expected a dict or list/tuple of source-result pairs"),))
    for entry in entries:
        if type(entry) not in (tuple, list) or len(entry) != 2:
            diagnostics.append(BindingDiagnostic("invalid_entry", "", "", "", "expected a source-result pair"))
            continue
        source_id, result = entry
        if type(source_id) is not str or not source_id.strip():
            diagnostics.append(BindingDiagnostic("invalid_source_id", "", "", "", "expected nonempty string source_id"))
            continue
        groups[source_id].append(result)

    for source_id in sorted(groups):
        pass_id = expected[source_id][1] if source_id in expected else ""
        if len(groups[source_id]) > 1:
            diagnostics.append(BindingDiagnostic("duplicate_result", source_id, pass_id, "",
                                                 "more than one result supplied for source_id"))
        if source_id not in expected:
            diagnostics.append(BindingDiagnostic("extra_result", source_id, "", "", "source_id is not declared"))
    evidence = []
    for source_id in sorted(expected):
        expected_result, pass_id, m1_reference = expected[source_id]
        actual_results = groups.get(source_id, ())
        if not actual_results:
            diagnostics.append(BindingDiagnostic("missing_result", source_id, pass_id, "",
                                                 "no M1 result supplied for source_id"))
            continue
        if len(actual_results) != 1:
            continue
        actual = actual_results[0]
        if type(actual) is not Result:
            diagnostics.append(BindingDiagnostic("invalid_type", source_id, pass_id, "result",
                                                 "expected mata.streaming.Result"))
            continue
        if actual.info is not None and type(actual.info) is not AudioInfo:
            diagnostics.append(BindingDiagnostic("invalid_type", source_id, pass_id, "info",
                                                 "expected mata.streaming.AudioInfo or None"))
        elif (actual.info is None) != (expected_result.info is None):
            diagnostics.append(BindingDiagnostic("field_mismatch", source_id, pass_id, "info",
                                                 "AudioInfo presence differs from manifest"))
        for field in fields(Result):
            if field.name == "info":
                continue
            expected_value = getattr(expected_result, field.name)
            actual_value = getattr(actual, field.name)
            if type(actual_value) is not type(expected_value) or actual_value != expected_value:
                diagnostics.append(BindingDiagnostic("field_mismatch", source_id, pass_id, field.name,
                                                     "result field differs from manifest"))
        if type(actual.info) is AudioInfo and expected_result.info is not None:
            for field in fields(AudioInfo):
                expected_value = getattr(expected_result.info, field.name)
                actual_value = getattr(actual.info, field.name)
                if type(actual_value) is not type(expected_value) or actual_value != expected_value:
                    diagnostics.append(BindingDiagnostic("field_mismatch", source_id, pass_id, "info." + field.name,
                                                         "AudioInfo field differs from manifest"))
        evidence.append(BindingEvidence(source_id, pass_id, m1_reference, expected_result.sha256, actual))

    if diagnostics:
        return Binding(None, (), tuple(sorted(diagnostics)))
    return Binding(declared, tuple(evidence), ())
