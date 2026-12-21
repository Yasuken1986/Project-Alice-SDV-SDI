"""Bindings use synthetic host Result/AudioInfo objects; no file reads."""
from dataclasses import fields, replace
import hashlib
import unittest

from alice_sdv_sdi.input_manifest import ingest
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.orchestrator import orchestrate
from mata.streaming import AudioInfo, Result, Status
from test_input_manifest import fixture_manifest, fixture_stem


def host_result(name, *, status=Status.COMPLETE):
    info = AudioInfo("SYNTHETIC", "FLOAT64", 64, 44100, 2, 8, 128, 64, "float64")
    return Result(status=status, expected_frames=8,
                  completed_frames=8 if status is Status.COMPLETE else 4, completed_blocks=1,
                  reason=None if status is Status.COMPLETE else "synthetic interruption",
                  sample_rate=44100, sha256=hashlib.sha256(name.encode()).hexdigest(), info=info)


class BindingTest(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture_manifest()
        self.results = {name: host_result(name) for name in ("mix", "rr-B", "k-E")}

    def assert_blocked(self, result, code, source_id, field=None, pass_id=None):
        self.assertIsNone(result.catalog)
        self.assertIsNone(result.ingestion)
        self.assertFalse(result.evidence)
        self.assertTrue(any(d.code == code and d.source_id == source_id
                            and (field is None or d.field == field)
                            and (pass_id is None or d.pass_id == pass_id)
                            for d in result.diagnostics), result.diagnostics)

    def test_full_match_preserves_ingest_and_source_evidence(self):
        result = bind_m1_results(self.manifest, self.results)
        self.assertEqual(result.ingestion, ingest(self.manifest))
        self.assertEqual(result.catalog, ingest(self.manifest).catalog)
        self.assertFalse(result.diagnostics)
        self.assertEqual([e.source_id for e in result.evidence], ["k-E", "mix", "rr-B"])
        self.assertEqual([e.pass_id for e in result.evidence], ["k", "", "rr"])
        for evidence in result.evidence:
            self.assertIs(evidence.result, self.results[evidence.source_id])
            self.assertEqual(evidence.sha256, evidence.result.sha256)
        decisions = orchestrate(result.catalog)
        self.assertEqual((decisions.sdv.state, decisions.sdi.state), ("ABSTENTION", "ABSTENTION"))

    def test_missing_extra_and_duplicate_entries_fail_atomically(self):
        missing = dict(self.results)
        missing.pop("rr-B")
        self.assert_blocked(bind_m1_results(self.manifest, missing), "missing_result", "rr-B", pass_id="rr")
        extra = [*self.results.items(), ("extra", host_result("extra"))]
        self.assert_blocked(bind_m1_results(self.manifest, extra), "extra_result", "extra")
        duplicate = [*self.results.items(), ("rr-B", self.results["rr-B"])]
        self.assert_blocked(bind_m1_results(self.manifest, duplicate), "duplicate_result", "rr-B", pass_id="rr")

    def test_all_m1_result_fields_compared_independently(self):
        changes = {"status": Status.FAILED, "expected_frames": 9, "completed_frames": 7,
                   "completed_blocks": 2, "affected_block": 0, "affected_start": 0, "affected_end": 1,
                   "reason": "synthetic", "sample_rate": 48000, "sha256": "a" * 64}
        self.assertEqual(set(changes) | {"info"}, {field.name for field in fields(Result)})
        for field, value in changes.items():
            with self.subTest(field=field):
                host = dict(self.results, **{"rr-B": replace(self.results["rr-B"], **{field: value})})
                self.assert_blocked(bind_m1_results(self.manifest, host), "field_mismatch",
                                    "rr-B", field=field, pass_id="rr")
        type_mismatch = dict(self.results, **{"rr-B": replace(self.results["rr-B"], completed_blocks=True)})
        self.assert_blocked(bind_m1_results(self.manifest, type_mismatch), "field_mismatch",
                            "rr-B", field="completed_blocks")
        enum_as_string = dict(self.results, **{"rr-B": replace(self.results["rr-B"], status="complete")})
        self.assert_blocked(bind_m1_results(self.manifest, enum_as_string), "field_mismatch", "rr-B", field="status")

    def test_each_audioinfo_field_compared(self):
        changes = {"container": "other", "subtype": "other", "bits": 32, "sample_rate": 48000,
                   "channels": 1, "frames": 9, "size_bytes": 256, "storage_bits": 32, "numeric_type": "float32"}
        self.assertEqual(set(changes), {field.name for field in fields(AudioInfo)})
        for field, value in changes.items():
            with self.subTest(field=field):
                original = self.results["k-E"]
                altered = replace(original, info=replace(original.info, **{field: value}))
                host = dict(self.results, **{"k-E": altered})
                self.assert_blocked(bind_m1_results(self.manifest, host), "field_mismatch", "k-E",
                                    field="info." + field, pass_id="k")

    def test_types_must_be_real_mata_objects(self):
        self.assert_blocked(bind_m1_results(self.manifest, dict(self.results, mix={})),
                            "invalid_type", "mix", field="result")
        actual = replace(self.results["mix"], info={"container": "SYNTHETIC"})
        self.assert_blocked(bind_m1_results(self.manifest, dict(self.results, mix=actual)),
                            "invalid_type", "mix", field="info")
        self.assertEqual(bind_m1_results(self.manifest, None).diagnostics[0].code, "invalid_results")

    def test_noncomplete_statuses_preserved_when_they_match(self):
        for status in (Status.INCOMPLETE, Status.FAILED, Status.INTERRUPTED, Status.UNKNOWN):
            with self.subTest(status=status):
                manifest = fixture_manifest()
                manifest["stems"][0]["artifact"]["m1"].update(
                    status=status.value, completed_frames=4, reason="synthetic interruption")
                host = dict(self.results, **{"rr-B": host_result("rr-B", status=status)})
                result = bind_m1_results(manifest, host)
                self.assertFalse(result.diagnostics)
                self.assertIs(next(e.result.status for e in result.evidence if e.source_id == "rr-B"), status)
                self.assertFalse(result.catalog.sdv)
                self.assertEqual(orchestrate(result.catalog).sdv.state, "ABSTENTION")

    def test_invalid_manifest_is_rejected_before_results(self):
        self.manifest["stems"][0]["origin_pass_id"] = "other"
        result = bind_m1_results(self.manifest, {})
        self.assert_blocked(result, "invalid_manifest", "rr-B", pass_id="rr")
        self.assertTrue(all(d.code == "invalid_manifest" for d in result.diagnostics))

    def test_invalid_stem_reports_distinct_source_id_and_pass(self):
        self.manifest["stems"][0]["stem_id"] = "declared-stem"
        self.manifest["stems"][0]["semantics_ref"] = ""
        result = bind_m1_results(self.manifest, {})
        self.assert_blocked(result, "invalid_manifest", "rr-B", pass_id="rr")
        self.assertIn("declared-stem", result.diagnostics[0].message)

    def test_deterministic_diagnostics_and_success(self):
        pairs = list(self.results.items())
        self.assertEqual(bind_m1_results(self.manifest, pairs),
                         bind_m1_results(self.manifest, list(reversed(pairs))))
        invalid = [("extra", host_result("extra")), ("rr-B", host_result("rr-B")),
                   ("rr-B", host_result("rr-B")), ("", host_result("mix")), ("k-E", None)]
        a = bind_m1_results(self.manifest, invalid)
        b = bind_m1_results(self.manifest, list(reversed(invalid)))
        self.assertEqual(a, b)
        self.assertIsNone(a.catalog)
        self.assertEqual({d.code for d in a.diagnostics},
                         {"duplicate_result", "extra_result", "invalid_source_id", "invalid_type", "missing_result"})

    def test_checks_every_stem_even_when_no_candidate_uses_it(self):
        stem = fixture_stem("rr", "unused", "instrumental_estimate")
        self.manifest["stems"].append(stem)
        self.assert_blocked(bind_m1_results(self.manifest, self.results), "missing_result", "rr-unused", pass_id="rr")
        host = dict(self.results, **{"rr-unused": host_result("rr-unused")})
        result = bind_m1_results(self.manifest, host)
        self.assertIsNotNone(result.catalog)
        self.assertEqual(len(result.evidence), 4)
