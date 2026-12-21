"""Only synthetic M1 records, represented as previously supplied declarations."""
from copy import deepcopy
import hashlib
import json
import unittest

from alice_sdv_sdi.engines import Engine, Finding, SyntheticEvidence
from alice_sdv_sdi.input_manifest import ingest
from alice_sdv_sdi.orchestrator import BranchInput, orchestrate
from mata.streaming import Status


def fixture_artifact(name):
    digest = hashlib.sha256(name.encode()).hexdigest()
    return {
        "source_id": name, "location": "fixture:" + name, "sha256": digest, "m1_reference": "fixture:m1:" + name,
        "m1": {"status": "complete", "expected_frames": 8, "completed_frames": 8,
               "completed_blocks": 1, "affected_block": None, "affected_start": None, "affected_end": None,
               "reason": None, "sample_rate": 44100, "sha256": digest,
               "info": {"container": "SYNTHETIC", "subtype": "FLOAT64", "bits": 64, "sample_rate": 44100,
                        "channels": 2, "frames": 8, "size_bytes": 128, "storage_bits": 64,
                        "numeric_type": "float64"}}
    }


def fixture_pass(pid, family, option=None):
    config = {"model_mode": "fixture", "parameter": 2}
    canonical = json.dumps(config, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return {"pass_id": pid, "mix_source_id": "mix", "provider": "fixture", "family": family,
            "model": "fixture-model", "checkpoint": "fixture-cp", "version": "fixture-v1",
            "configuration": config, "configuration_sha256": hashlib.sha256(canonical.encode("ascii")).hexdigest(),
            "add_opt2": option}


def fixture_stem(pid, slot, role):
    sid = pid + "-" + slot
    return {"stem_id": sid, "pass_id": pid, "origin_pass_id": pid, "slot": slot, "role": role,
            "semantics_ref": "fixture:semantic:" + sid, "artifact": fixture_artifact(sid)}


def fixture_manifest():
    return {"schema_version": 1, "song_id": "song", "run_id": "run", "mix": fixture_artifact("mix"),
            "passes": [fixture_pass("rr", "MVSEP Reverb Removal"), fixture_pass("k", "MVSEP Karaoke", 0)],
            "stems": [fixture_stem("rr", "B", "instrumental_estimate"),
                      fixture_stem("k", "E", "full_vocal_estimate")],
            "derivations": []}


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture_manifest()

    def assert_rejected(self, data, fragment, pass_id=None):
        result = ingest(data)
        self.assertIsNone(result.catalog)
        self.assertFalse(result.accepted)
        self.assertTrue(any(fragment in issue.message and (pass_id is None or issue.pass_id == pass_id)
                            for issue in result.rejected), result.rejected)
        return result

    def test_two_bases_and_m1_metadata_are_preserved(self):
        result = ingest(self.manifest)
        self.assertFalse(result.rejected)
        self.assertEqual(result.accepted, ("mix:mix", "pass:k", "pass:rr", "stem:k-E", "stem:rr-B"))
        self.assertEqual(result.catalog.run.mix.read.status, Status.COMPLETE)
        self.assertEqual(result.catalog.run.mix.read.info.storage_bits, 64)
        self.assertEqual([x.candidate.recipe_id for x in result.catalog.sdv], ["rr-b"])
        self.assertEqual([x.candidate.recipe_id for x in result.catalog.sdi], ["k-e"])
        self.assertEqual((orchestrate(result.catalog).sdv.state, orchestrate(result.catalog).sdi.state),
                         ("ABSTENTION", "ABSTENTION"))
        self.assertEqual(len(result.sources), 3)
        sdv = result.catalog.sdv[0]
        evidence = tuple(SyntheticEvidence(op, "fixture", *(Finding.SUPPORTED,) * 4)
                         for op in sdv.operations)
        result_decision = orchestrate(result.catalog, sdv=BranchInput(synthetic_evidence=evidence))
        self.assertEqual(result_decision.sdv.state, "SYNTHETIC_BASE")
        self.assertEqual(result_decision.sdi.state, "ABSTENTION")

    def test_multi_pass_all_complement_families_and_order_independence(self):
        for index, family in enumerate(("BS-Roformer", "Mel-Band RoFormer", "BS PolarFormer", "SubRoformer")):
            pid = "comp" + str(index)
            self.manifest["passes"].append(fixture_pass(pid, family))
            self.manifest["stems"].extend((fixture_stem(pid, "i", "instrumental_estimate"),
                                            fixture_stem(pid, "v", "full_vocal_estimate")))
        self.manifest["passes"].append(fixture_pass("rr2", "MVSEP Reverb Removal"))
        self.manifest["stems"].append(fixture_stem("rr2", "B", "instrumental_estimate"))
        result = ingest(self.manifest)
        self.assertFalse(result.rejected)
        self.assertEqual((len(result.catalog.sdv), len(result.catalog.sdi)), (6, 5))
        rev = deepcopy(self.manifest)
        rev["passes"].reverse()
        rev["stems"].reverse()
        self.assertEqual(result, ingest(rev))

    def test_derived_recipe_uses_exact_stems_and_semantic_reference(self):
        self.manifest["stems"].extend((fixture_stem("rr", "A", "rr_restored_instrumental_plus_lead"),
                                        fixture_stem("rr", "D", "rr_dry_voice")))
        self.manifest["derivations"] = [{"derivation_id": "derive", "pass_id": "rr",
            "recipe_id": "rr-a-minus-d", "stem_ids": ["rr-A", "rr-D"], "semantics_ref": "fixture:derived"}]
        result = ingest(self.manifest)
        self.assertIn("rr-a-minus-d", {a.candidate.recipe_id for a in result.catalog.sdv})
        reversed_manifest = deepcopy(self.manifest)
        reversed_manifest["derivations"][0]["stem_ids"].reverse()
        self.assertEqual(result, ingest(reversed_manifest))
        no_semantics = deepcopy(self.manifest)
        no_semantics["derivations"][0]["semantics_ref"] = ""
        self.assert_rejected(no_semantics, "semantics_ref", "rr")
        self.manifest["derivations"][0]["stem_ids"][1] = "unknown"
        self.assert_rejected(self.manifest, "stem_id is missing", "rr")
        self.manifest["derivations"][0]["stem_ids"][1] = "k-E"
        self.assert_rejected(self.manifest, "declared pass", "rr")

    def test_missing_and_duplicate_stems(self):
        self.manifest["stems"] = [self.manifest["stems"][0]]
        result = ingest(self.manifest)
        self.assertEqual(len(result.catalog.sdi), 0)
        self.assertTrue(any(o.slot == "E" and o.origin.pass_id == "k" for o in result.catalog.omissions))
        self.manifest["stems"].append(deepcopy(self.manifest["stems"][0]))
        self.assert_rejected(self.manifest, "duplicate stem_id", "rr")
        self.manifest["stems"][-1]["stem_id"] = "other-id"
        self.manifest["stems"][-1]["artifact"] = fixture_artifact("other-source")
        self.assert_rejected(self.manifest, "duplicate slot", "rr")

    def test_pass_and_artifact_references(self):
        self.manifest["stems"][0]["pass_id"] = "missing"
        self.assert_rejected(self.manifest, "pass_id is missing", "missing")
        self.manifest = fixture_manifest()
        self.manifest["stems"][0]["origin_pass_id"] = "k"
        self.assert_rejected(self.manifest, "origin_pass_id", "rr")
        self.manifest = fixture_manifest()
        self.manifest["stems"][0]["artifact"]["source_id"] = "mix"
        self.assert_rejected(self.manifest, "duplicate source_id")

    def test_configuration_and_hash_contradictions(self):
        self.manifest["passes"][1]["configuration"]["parameter"] = 3
        self.assert_rejected(self.manifest, "does not match canonical configuration", "k")
        self.manifest = fixture_manifest()
        self.manifest["passes"].append(deepcopy(self.manifest["passes"][1]))
        self.manifest["passes"][-1]["model"] = "other"
        self.assert_rejected(self.manifest, "duplicate pass_id", "k")
        self.manifest = fixture_manifest()
        self.manifest["stems"][0]["artifact"]["m1"]["sha256"] = "a" * 64
        self.assert_rejected(self.manifest, "differs from m1.sha256", "rr")

    def test_invalid_versions_types_and_missing_metadata(self):
        for change, expected in (
            (lambda m: m.update(schema_version=True), "schema_version"),
            (lambda m: m.update(schema_version=2), "schema_version"),
            (lambda m: m["passes"][1].update(add_opt2=False), "add_opt2"),
            (lambda m: m["stems"][0].update(role="not-a-role"), "unknown role"),
            (lambda m: m["stems"][0].update(semantics_ref=""), "semantics_ref"),
            (lambda m: m["mix"].update(m1_reference=""), "m1_reference"),
            (lambda m: m["mix"]["m1"].update(completed_frames=True), "completed_frames"),
            (lambda m: m["mix"].update(sha256="incomplete"), "SHA-256"),
            (lambda m: m["mix"]["m1"].pop("affected_start"), "expected exactly"),
        ):
            with self.subTest(expected=expected):
                data = fixture_manifest()
                change(data)
                self.assert_rejected(data, expected)

    def test_diagnostics_are_deterministic_and_preserve_pass_id(self):
        self.manifest["passes"][1]["add_opt2"] = False
        self.manifest["stems"][0]["semantics_ref"] = ""
        first = self.assert_rejected(self.manifest, "add_opt2", "k")
        self.assertTrue(any(issue.pass_id == "rr" and "semantics_ref" in issue.message for issue in first.rejected))
        permuted = deepcopy(self.manifest)
        permuted["passes"].reverse()
        permuted["stems"].reverse()
        self.assertEqual(first, ingest(permuted))

    def test_incomplete_m1_is_retained_without_fabricating_complete(self):
        self.manifest["stems"][0]["artifact"]["m1"].update(status="incomplete", completed_frames=4,
                                                              reason="fixture interrupted")
        result = ingest(self.manifest)
        self.assertFalse(result.rejected)
        self.assertEqual(result.catalog.sdv, ())
        self.assertTrue(any("complete, hashed read" in issue.reason for issue in result.catalog.omissions))
        self.assertEqual(orchestrate(result.catalog).sdv.state, "ABSTENTION")
