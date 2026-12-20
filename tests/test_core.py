from dataclasses import replace
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from alice_sdv_sdi.audio import (
    freeze_pair, inspect_wav, output_names, plan_cleanup, residual, results_directory, sha256, write_wav,
)
from alice_sdv_sdi.discovery import discover
from alice_sdv_sdi.selection import (
    Branch, Candidate, EvidenceKind, FusionState, Model, Rule, SemanticStatus, SongProfile, base_catalog,
    check_fusion, diagnose, select_sdi, select_sdv, validate_candidate, write_decision,
)


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        candidate_path = Path(self.temp.name) / "synthetic.wav"
        write_wav(candidate_path, [(0.0, 0.0)])
        self.path = str(candidate_path)
        self.digest = sha256(candidate_path)
        self.catalog = base_catalog()
        self.v = Candidate("v", "mvsep-reverb-removal", Branch.SDV, "source", "wav-float32-44100-stereo", "vocal", True, True, self.path, self.digest)
        self.i = Candidate("i", "mvsep-karaoke", Branch.SDI, "source", "wav-float32-44100-stereo", "instrumental", True, True, self.path, self.digest)
        self.alt_model = Model("alt", "Other", Branch.SDV, "vocal", checkpoint="audited",
                               output_semantics="vocal", evidence=("listening evidence",))
        self.catalog.register(self.alt_model)
        self.alt = Candidate("a", "alt", Branch.SDV, "source", "wav-float32-44100-stereo", "vocal", True, True, self.path, self.digest)
        self.profile = SongProfile("profile", density="dense", genre="metal")
        self.identity = dict(execution_id="run-1", song_id="song", config_id="config-v1")
        self.rule = Rule("rule", "1", Branch.SDV, "a", "alt", "audited", {"density": "dense"}, True, "audited listening", EvidenceKind.AUDITORY)

    def test_catalog_extensible_and_unknown_checkpoints(self):
        self.assertEqual(self.catalog.get("mvsep-karaoke").checkpoint, None)
        self.assertEqual([m.id for m in self.catalog.for_branch(Branch.SDI)], ["mvsep-karaoke"])
        with self.assertRaises(ValueError):
            self.catalog.register(self.alt_model)

    def test_independent_selection_and_validated_rule(self):
        candidates = (self.v, self.i, self.alt)
        vocal = select_sdv(self.profile, self.catalog, candidates, (self.rule,), **self.identity)
        instrumental = select_sdi(self.profile, self.catalog, candidates, (self.rule,), **self.identity)
        self.assertEqual((vocal.status, vocal.selected_candidate), ("SELECCION_UNICA", "a"))
        self.assertEqual((instrumental.status, instrumental.selected_candidate), ("FALLBACK_BASE", "i"))
        self.assertEqual([c["id"] for c in instrumental.considered], ["i"])

    def test_unvalidated_conflict_disagreement_and_missing_base(self):
        unsupported = Rule("not-valid", "1", Branch.SDV, "a", "alt", "audited", {"density": "dense"}, False, None)
        result = select_sdv(self.profile, self.catalog, (self.v, self.alt), (unsupported,), **self.identity)
        self.assertEqual(result.selected_candidate, "v")
        other_model = Model("other-model", "Other", Branch.SDV, "vocal", checkpoint="known")
        self.catalog.register(other_model)
        other = Candidate("other", "other-model", Branch.SDV, "source", "wav-float32-44100-stereo", "vocal", True, True, self.path, self.digest)
        conflicting = Rule("other", "1", Branch.SDV, "other", "other-model", "known", {"density": "dense"}, True, "review", EvidenceKind.AUDITORY)
        self.assertEqual(select_sdv(self.profile, self.catalog, (self.v, self.alt, other),
                                    (self.rule, conflicting), **self.identity).status, "FALLBACK_BASE")
        uncertain = SongProfile("p2", density="dense", disagreement=("voice disagreement",))
        self.assertEqual(select_sdv(uncertain, self.catalog, (self.v, self.alt),
                                    (self.rule,), **self.identity).selected_candidate, "v")
        self.assertEqual(select_sdv(self.profile, self.catalog, (self.alt,), (),
                                    **self.identity).status, "REQUIERE_REVISION")
        stale = Rule("stale", "1", Branch.SDV, "a", "alt", "old-checkpoint",
                     {"density": "dense"}, True, "old evidence", EvidenceKind.AUDITORY)
        self.assertEqual(select_sdv(self.profile, self.catalog, (self.v, self.alt),
                                    (stale,), **self.identity).selected_candidate, "v")

    def test_decision_json_is_reproducible_and_complete(self):
        decision = select_sdv(self.profile, self.catalog, (self.alt, self.v), (self.rule,), **self.identity)
        reordered = select_sdv(self.profile, self.catalog, (self.v, self.alt), (self.rule,), **self.identity)
        self.assertEqual(decision.to_json(), reordered.to_json())
        data = json.loads(decision.to_json())
        self.assertEqual(data["profile"]["density"], "dense")
        self.assertEqual(data["considered"][0]["model"]["checkpoint"], "audited")
        self.assertEqual(data["evaluated_rules"][0]["evidence"], "audited listening")
        record = Path(self.temp.name) / "decision.json"
        write_decision(record, decision)
        self.assertEqual(json.loads(record.read_text()), data)
        with self.assertRaises(FileExistsError):
            write_decision(record, decision)

    def test_disagreement_does_not_choose_or_measure_quality(self):
        self.assertEqual(diagnose({"a": {"tails": "long"}}).state, "NOT_AVAILABLE")
        report = diagnose({"a": {"tails": "long"}, "b": {"tails": "short"}})
        self.assertEqual(len(report.differences), 1)
        self.assertIn("no identifica", report.warnings[-1])
        self.assertEqual(diagnose({"a": {"tails": None}, "b": {"tails": "short"}}).state, "INCOMPLETE")

    def test_m1_and_s06_are_distinct_and_fail_closed(self):
        self.assertTrue(validate_candidate(self.v, self.catalog).valid)
        all_checks = {name: "yes" for name in ("semantics", "representation", "scale",
                      "relative_phase", "polarity", "residual_delay", "local_stability")}
        self.assertEqual(check_fusion("complex", (self.v, self.i), self.catalog, all_checks).state, FusionState.C)
        self.assertEqual(check_fusion("complex", (self.v, self.alt), self.catalog, {}).state, FusionState.C)
        self.assertEqual(check_fusion("complex", (self.v, self.alt), self.catalog, all_checks).state, FusionState.C)
        self.assertEqual(check_fusion("complex", (self.v, self.alt), self.catalog, all_checks, evidence_provenance="verified report").state, FusionState.A)
        all_checks["residual_delay"] = "correctable"
        pending = check_fusion("complex", (self.v, self.alt), self.catalog, all_checks, "bounded transform", evidence_provenance="verified report")
        self.assertEqual(pending.state, FusionState.C)
        second_checks = dict(all_checks, residual_delay="yes")
        rechecked = check_fusion("complex", (self.v, self.alt), self.catalog, all_checks,
                                 "bounded transform", evidence_provenance="initial report",
                                 rechecked_controls=second_checks, recheck_provenance="second report")
        self.assertEqual(rechecked.state, FusionState.B)
        self.assertEqual(dict(rechecked.rechecked_controls)["residual_delay"], "yes")
        self.assertEqual(rechecked.recheck_provenance, "second report")
        all_checks["residual_delay"] = "unknown"
        self.assertEqual(check_fusion("complex", (self.v, self.alt), self.catalog, all_checks).state, FusionState.C)


    def test_rule_requires_auditory_evidence_and_matching_semantic_scope(self):
        rule = replace(self.rule, component="stem", required_semantics="vocal")
        declared = replace(self.alt, component="stem", semantic_status=SemanticStatus.DECLARED)
        confirmed = replace(declared, semantic_status=SemanticStatus.CONFIRMED, semantic_evidence="review-1")
        for candidate, evaluated_rule in (
            (declared, rule),
            (replace(declared, semantic_status=SemanticStatus.UNKNOWN), rule),
            (replace(confirmed, component="other"), rule),
            (confirmed, replace(rule, evidence_kind=EvidenceKind.SYNTHETIC)),
            (confirmed, replace(rule, evidence_kind=EvidenceKind.DOCUMENTED)),
            (confirmed, replace(rule, evidence_kind=EvidenceKind.HYPOTHESIS)),
        ):
            with self.subTest(candidate=candidate, kind=evaluated_rule.evidence_kind):
                result = select_sdv(self.profile, self.catalog, (self.v, candidate),
                                    (evaluated_rule,), **self.identity)
                self.assertEqual(result.selected_candidate, "v")
                self.assertEqual(result.evaluated_rules[0]["component"], "stem")
        result = select_sdv(self.profile, self.catalog, (self.v, confirmed), (rule,), **self.identity)
        self.assertEqual(result.selected_candidate, "a")
        self.assertEqual(result.evaluated_rules[0]["evidence_kind"], EvidenceKind.AUDITORY)


class DiscoveryTests(unittest.TestCase):
    def test_manifest_and_configurable_discovery_with_unknown_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "new-layout").mkdir()
            file = root / "new-layout" / "vocals.wav"
            file.touch()
            extra = root / "undocumented.wav"
            extra.touch()
            declared = root / "project.json"
            declared.write_text(json.dumps({"version": 1, "files": [
                {"path": "new-layout/vocals.wav", "family": "new-family",
                 "component": "one", "semantics": "vocal"},
                {"path": "undocumented.wav"},
            ]}))
            one, two = discover(root, manifest=Path("project.json"), patterns=("*.bin",))
            self.assertEqual((one.family, one.checkpoint, one.component), ("new-family", None, "one"))
            self.assertEqual((one.semantic_status, two.semantic_status),
                             (SemanticStatus.DECLARED, SemanticStatus.UNKNOWN))
            discovered, = discover(root, manifest=Path("missing.json"), patterns=("new-layout/*",))
            self.assertEqual(discovered.path, file)
            self.assertIsNone(discovered.semantics)
            self.assertEqual(discovered.semantic_status, SemanticStatus.UNKNOWN)
            declared.write_text(json.dumps({"version": 99}))
            self.assertEqual(discover(root, manifest=declared, patterns=("new-layout/*",)), (discovered,))


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "mix.wav"
        self.results = results_directory(self.root)
        self.results.mkdir()
        self.v = self.results / "voice.wav"
        self.i = self.results / "music.wav"
        self.r = self.results / "residual.wav"
        write_wav(self.source, [(2.0, -2.0), (0.5, 0.25)])
        write_wav(self.v, [(0.5, -0.5), (0.25, 0.0)])
        write_wav(self.i, [(0.25, -0.25), (0.0, 0.125)])

    def frozen(self):
        return freeze_pair(self.v, self.i, song_root=self.root, original_paths=(self.source,))

    def test_float_wav_contract_and_no_clipping(self):
        info = inspect_wav(self.source)
        self.assertEqual((info.sample_rate, info.channels, info.frames), (44100, 2, 2))
        with self.source.open("rb") as f:
            f.seek(info.data_offset)
            self.assertEqual(struct.unpack("<ff", f.read(8)), (2.0, -2.0))
        self.assertEqual(output_names(Path("canción.wav"))["SDV"], "canción_(SDV).wav")
        self.assertEqual(results_directory(self.root), self.root / "Resultados_SDV-SDI")
        invalid = self.root / "invalid.wav"
        invalid.write_bytes(b"RIFF" + b"\0" * 40)
        with self.assertRaises(ValueError):
            inspect_wav(invalid)

    def test_reject_integer_mono_and_wrong_rate(self):
        for offset, value in ((20, 1), (22, 1), (24, 48000)):
            altered = bytearray(self.source.read_bytes())
            if offset == 24:
                struct.pack_into("<I", altered, offset, value)
            else:
                struct.pack_into("<H", altered, offset, value)
            wrong = self.root / f"wrong-{offset}.wav"
            wrong.write_bytes(altered)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                inspect_wav(wrong)

    def test_residual_requires_freeze_and_preserves_final_hashes(self):
        pair = self.frozen()
        before = (sha256(self.v), sha256(self.i))
        with self.assertRaises(ValueError):
            residual(self.source, pair, self.r)
        info = residual(self.source, pair, self.r, alignment_verified=True)
        with self.r.open("rb") as f:
            f.seek(info.data_offset)
            self.assertEqual(struct.unpack("<ff", f.read(8)), (1.25, -1.25))
        self.assertEqual(before, (sha256(self.v), sha256(self.i)))
        with self.assertRaises(FileExistsError):
            write_wav(self.v, [(0.0, 0.0)])

    def test_freeze_is_pairwise_on_invalid_file_and_permission_failure(self):
        mode = self.v.stat().st_mode
        original = sha256(self.source)
        wrong = self.results / "broken.wav"
        wrong.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            freeze_pair(self.v, wrong, song_root=self.root, original_paths=(self.source,))
        self.assertEqual(self.v.stat().st_mode, mode)
        real_chmod = os.chmod

        def fail_on_sdi(path, permissions):
            if path == self.i:
                raise OSError("second final could not be protected")
            real_chmod(path, permissions)

        with patch("alice_sdv_sdi.audio.os.chmod", side_effect=fail_on_sdi), self.assertRaises(OSError):
            self.frozen()
        self.assertEqual(self.v.stat().st_mode, mode)
        self.assertEqual(sha256(self.source), original)
        pair = self.frozen()
        self.assertEqual(pair.sdv.digest, sha256(self.v))
        self.assertEqual(pair.sdi.digest, sha256(self.i))
        with self.assertRaises(ValueError):
            residual(self.source, pair, self.root / "outside.wav", alignment_verified=True)

    def test_reject_changed_final_and_alias_to_original(self):
        with self.assertRaises(ValueError):
            freeze_pair(self.source, self.i, song_root=self.root, original_paths=(self.source,))
        pair = self.frozen()
        os.chmod(self.v, 0o600)
        with self.v.open("ab") as f:
            f.write(b"changed")
        with self.assertRaises(ValueError):
            residual(self.source, pair, self.r, alignment_verified=True)

    def test_cleanup_is_read_only_and_blocks_unverified_or_original(self):
        scratch = self.root / "scratch.tmp"
        scratch.write_text("temporary")
        metadata = self.root / "run.json"
        metadata.write_text("{}")
        blocked = plan_cleanup([scratch], pair=None, metadata_path=metadata,
                               source_paths=[self.source], run_root=self.root)
        self.assertFalse(blocked.permitted)
        pair = self.frozen()
        metadata.write_text(json.dumps({"retained": {str(self.v.resolve()): sha256(self.v),
                                                    str(self.i.resolve()): sha256(self.i)},
                                        "temporary": {str(scratch.resolve()): sha256(scratch)}}))
        allowed = plan_cleanup([scratch], pair=pair, metadata_path=metadata,
                               source_paths=[self.source], run_root=self.root)
        self.assertTrue(allowed.permitted)
        self.assertTrue(scratch.exists())
        protected = plan_cleanup([self.source], pair=pair, metadata_path=metadata,
                                 source_paths=[self.source], run_root=self.root)
        self.assertFalse(protected.permitted)
        metadata.write_text("{}")
        self.assertFalse(plan_cleanup([scratch], pair=pair, metadata_path=metadata,
                                      source_paths=[self.source], run_root=self.root).permitted)

    def test_candidate_file_integrity_is_verified(self):
        candidate = Candidate("v", "mvsep-reverb-removal", Branch.SDV, "source",
                              "wav-float32-44100-stereo", "vocal", True, True,
                              str(self.v), sha256(self.v))
        self.assertTrue(validate_candidate(candidate, base_catalog()).valid)
        with self.v.open("ab") as f:
            f.write(b"changed")
        self.assertFalse(validate_candidate(candidate, base_catalog()).valid)


if __name__ == "__main__":
    unittest.main()
