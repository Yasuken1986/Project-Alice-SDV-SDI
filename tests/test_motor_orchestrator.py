"""Song orchestration over synthetic metadata and evidence; no audio I/O."""

from dataclasses import replace
from hashlib import sha256
import unittest

from alice_sdv_sdi.engines import (
    Artifact, Engine, Family, Finding, MATAReference, ModelRun, Policy, Role,
    Run, Stem, SyntheticEvidence,
)
from alice_sdv_sdi.orchestrator import (
    BranchInput, DerivationReference, build_catalog, orchestrate, policy_for,
)
from mata.streaming import AudioInfo, Result, Status


class OrchestratorTest(unittest.TestCase):
    def setUp(self):
        self.run = Run("run-1", "song-1", self.artifact("original"))
        self.rr = self.model(Family.REVERB_REMOVAL, "rr")
        self.k = self.model(Family.KARAOKE, "k")

    def artifact(self, ref):
        info = AudioInfo("SYNTHETIC", "FLOAT64", 64, 44100, 2, 2, 32, 64)
        return Artifact(ref, Result(Status.COMPLETE, 2, 2, 1, sample_rate=44100,
                                    sha256=sha256(ref.encode()).hexdigest(), info=info))

    def model(self, family, pass_id):
        return ModelRun(pass_id, self.run, family, "fixture-provider", "fixture-model", "cp", "v1",
                        "a" * 64, 0 if family is Family.KARAOKE else None)

    def stem(self, origin, slot, role, reference="fixture-confirmed semantic"):
        return Stem(slot, role, self.artifact(origin.pass_id + "/" + slot), origin, reference)

    @staticmethod
    def evidence(*plans):
        return tuple(SyntheticEvidence(op, "isolated fixture", Finding.SUPPORTED,
                                       Finding.SUPPORTED, Finding.SUPPORTED, Finding.SUPPORTED)
                     for plan in plans for op in plan.operations)

    def base_catalog(self, extra=()):
        b = self.stem(self.rr, "B", Role.INSTRUMENTAL)
        e = self.stem(self.k, "E", Role.VOCAL)
        return build_catalog(self.run, [self.rr, self.k], [b, e, *extra])

    def test_exact_rr_and_karaoke_base_routes(self):
        catalog = self.base_catalog()
        sdv, = catalog.sdv
        sdi, = catalog.sdi
        self.assertEqual(sdv.candidate.recipe_id, "rr-b")
        self.assertEqual(sdi.candidate.recipe_id, "k-e")
        for plan in (sdv, sdi):
            final, = plan.operations
            self.assertEqual(final.terms[0].operand, self.run.mix)
            self.assertEqual(final.terms[1].operand, plan.candidate.stems[0].artifact)
            self.assertEqual(tuple(term.sign for term in final.terms), (1, -1))

    def test_all_complement_families_register_both_roles(self):
        for family in (Family.BS_ROFORMER, Family.MEL_BAND, Family.BS_POLARFORMER, Family.SUBROFORMER):
            with self.subTest(family=family):
                origin = self.model(family, family.value)
                instrumental = self.stem(origin, "native-1", Role.INSTRUMENTAL)
                vocal = self.stem(origin, "native-2", Role.VOCAL)
                catalog = build_catalog(self.run, [origin], [instrumental, vocal])
                self.assertEqual([p.candidate.stems for p in catalog.sdv], [(instrumental,)])
                self.assertEqual([p.candidate.stems for p in catalog.sdi], [(vocal,)])

    def test_derivation_dependencies_and_exact_semantic_reference(self):
        a = self.stem(self.rr, "A", Role.RR_RESTORED)
        d = self.stem(self.rr, "D", Role.RR_DRY)
        e = self.stem(self.rr, "E", Role.VOCAL)
        ref = DerivationReference(self.rr, "rr-a-minus-d", (a, d), "fixture A/D assessment")
        remainder_ref = DerivationReference(self.rr, "rr-m-minus-e", (e,), "fixture M/E assessment")
        catalog = build_catalog(self.run, [self.rr], [e, d, a], derivations=[ref, remainder_ref])
        plans = {item.candidate.recipe_id: item for item in catalog.sdv}
        derivation = plans["rr-a-minus-d"]
        self.assertEqual(derivation.candidate.stems, (a, d))
        self.assertEqual(derivation.candidate.estimate_semantics_ref, ref.reference)
        inner, final = derivation.operations
        self.assertEqual(tuple((t.slot, t.sign, t.operand) for t in inner.terms),
                         (("A", 1, a.artifact), ("D", -1, d.artifact)))
        self.assertEqual(final.terms[-1].operand, inner)
        remainder = plans["rr-m-minus-e"]
        self.assertEqual(remainder.operations[0].terms[0].operand, self.run.mix)
        changed = replace(d, artifact=self.artifact("other-D"))
        omitted = build_catalog(self.run, [self.rr], [a, changed], derivations=[ref])
        self.assertFalse(omitted.sdv)
        self.assertTrue(any(item.reason == "missing derived semantic reference" for item in omitted.omissions))

    def test_full_catalog_uses_only_the_nine_existing_recipes(self):
        def stems_for(origin, roles):
            return {slot: self.stem(origin, slot, role) for slot, role in roles.items()}

        rr = stems_for(self.rr, {"A": Role.RR_RESTORED, "B": Role.INSTRUMENTAL,
                                "C": Role.RR_REVERB, "D": Role.RR_DRY, "E": Role.VOCAL})
        k = stems_for(self.k, {"A": Role.K_BACK_INSTRUM, "B": Role.INSTRUMENTAL,
                              "C": Role.K_BACK, "D": Role.K_LEAD, "E": Role.VOCAL})
        refs = [DerivationReference(origin, recipe, tuple(stems[slot] for slot in slots), "fixture")
                for origin, stems, combinations in (
                    (self.rr, rr, (("rr-a-minus-d", "AD"), ("rr-m-minus-e", "E"), ("rr-d-plus-c", "DC"))),
                    (self.k, k, (("k-a-minus-c", "AC"), ("k-c-plus-d", "CD"))),
                ) for recipe, slots in combinations]
        catalog = build_catalog(self.run, [self.rr, self.k], [*rr.values(), *k.values()], derivations=refs)
        self.assertEqual({p.candidate.recipe_id for p in catalog.sdv},
                         {"rr-b", "rr-a-minus-d", "rr-m-minus-e", "k-b", "k-a-minus-c"})
        self.assertEqual({p.candidate.recipe_id for p in catalog.sdi},
                         {"rr-e", "rr-d-plus-c", "k-e", "k-c-plus-d"})
        self.assertEqual(len({p.candidate.id for p in catalog.sdv + catalog.sdi}), 9)
        self.assertFalse(catalog.omissions)

    def test_incomplete_foreign_pass_and_foreign_family_cannot_fill_slots(self):
        a = self.stem(self.rr, "A", Role.RR_RESTORED)
        for foreign in (replace(self.rr, pass_id="different"),
                        replace(self.rr, config_sha256="b" * 64),
                        replace(self.rr, checkpoint="other-checkpoint"),
                        replace(self.rr, run=replace(self.run, run_id="other-run")), self.k):
            with self.subTest(foreign=foreign):
                d = self.stem(foreign, "D", Role.RR_DRY)
                catalog = build_catalog(self.run, [self.rr, foreign], [a, d])
                self.assertFalse(catalog.sdv)
                self.assertTrue(any(item.origin == self.rr and item.recipe_id == "rr-a-minus-d"
                                    and item.slot == "D" and item.reason == "missing stem slot"
                                    for item in catalog.omissions))

    def test_invalid_semantics_and_ambiguous_slots_are_not_candidates(self):
        wrong = self.stem(self.rr, "B", Role.VOCAL)
        unconfirmed = self.stem(self.k, "E", Role.VOCAL, None)
        catalog = build_catalog(self.run, [self.rr, self.k], [wrong, unconfirmed])
        self.assertFalse(catalog.sdv or catalog.sdi)
        reasons = {item.reason for item in catalog.omissions}
        self.assertIn("stem semantics do not match the family recipe", reasons)
        self.assertIn("missing stem or derived estimate semantics reference", reasons)
        b = replace(wrong, role=Role.INSTRUMENTAL)
        ambiguous = build_catalog(self.run, [self.rr], [b, replace(b, artifact=self.artifact("other-B"))])
        self.assertFalse(ambiguous.sdv)
        self.assertTrue(any(item.reason == "ambiguous stem slot" for item in ambiguous.omissions))

    def test_karaoke_boolean_does_not_alias_integer_model_run(self):
        valid = self.k
        invalid = replace(valid, add_opt2=False)
        stem = self.stem(valid, "E", Role.VOCAL)
        forward = build_catalog(self.run, [valid, invalid], [stem])
        reverse = build_catalog(self.run, [invalid, valid], [stem])
        self.assertEqual(forward, reverse)
        self.assertEqual([p.candidate.recipe_id for p in forward.sdi], ["k-e"])
        self.assertTrue(any("add_opt2" in item.reason for item in forward.omissions))

    def test_karaoke_stem_origin_must_itself_pass_type_validation(self):
        invalid = replace(self.k, add_opt2=False)
        bad_stem = self.stem(invalid, "E", Role.VOCAL)
        catalog = build_catalog(self.run, [self.k], [bad_stem])
        self.assertFalse(catalog.sdi)
        self.assertTrue(any("add_opt2" in item.reason and item.slot == "E" for item in catalog.omissions))
        self.assertEqual(orchestrate(catalog).sdi.state, "ABSTENTION")

    def test_role_enum_does_not_alias_its_string(self):
        good = self.stem(self.rr, "B", Role.INSTRUMENTAL)
        bad = replace(good, role=Role.INSTRUMENTAL.value)
        forward = build_catalog(self.run, [self.rr], [good, bad])
        reverse = build_catalog(self.run, [self.rr], [bad, good])
        self.assertEqual(forward, reverse)
        self.assertEqual([p.candidate.stems for p in forward.sdv], [(good,)])
        self.assertTrue(any("Role" in item.reason and item.slot == "B" for item in forward.omissions))
        self.assertFalse(build_catalog(self.run, [self.rr], [bad]).sdv)

    def test_malformed_declarations_are_diagnosed_before_comparison(self):
        good = self.stem(self.rr, "B", Role.INSTRUMENTAL)
        invalid_family = replace(self.rr, family=Family.REVERB_REMOVAL.value)
        invalid_run = replace(self.rr, run=replace(self.run, run_id=[]))
        invalid_artifact = replace(good, artifact=replace(good.artifact, read=replace(
            good.artifact.read, completed_frames=True)))
        models = [None, invalid_family, invalid_run, self.rr]
        stems = [{"slot": "B"}, invalid_artifact, replace(good, slot=[])]
        catalog = build_catalog(self.run, models, stems)
        self.assertEqual(catalog, build_catalog(self.run, reversed(models), reversed(stems)))
        self.assertFalse(catalog.sdv or catalog.sdi)
        for field in ("ModelRun", "Family", "run_id", "Stem", "completed_frames", "slot"):
            self.assertTrue(any(field in item.reason for item in catalog.omissions), field)

    def test_deterministic_ids_duplicates_and_artifact_changes(self):
        b = self.stem(self.rr, "B", Role.INSTRUMENTAL)
        e = self.stem(self.k, "E", Role.VOCAL)
        catalog = build_catalog(self.run, [self.rr, self.k], [b, e])
        self.assertEqual(catalog, build_catalog(self.run, [self.k, self.rr, self.rr], [e, b, b]))
        changed = build_catalog(self.run, [self.rr], [replace(b, artifact=self.artifact("other-B"))])
        self.assertNotEqual(changed.sdv[0].candidate.id, catalog.sdv[0].candidate.id)

    def test_independent_decisions_and_abstention_by_default(self):
        catalog = self.base_catalog()
        empty = orchestrate(build_catalog(self.run, [self.rr, self.k], ()))
        self.assertEqual((empty.sdv.state, empty.sdi.state), ("ABSTENTION", "ABSTENTION"))
        only_sdv = orchestrate(catalog, sdv=BranchInput(synthetic_evidence=self.evidence(*catalog.sdv)))
        self.assertEqual((only_sdv.sdv.state, only_sdv.sdi.state), ("SYNTHETIC_BASE", "ABSTENTION"))
        only_sdi = orchestrate(catalog, sdi=BranchInput(synthetic_evidence=self.evidence(*catalog.sdi)))
        self.assertEqual((only_sdi.sdv.state, only_sdi.sdi.state), ("ABSTENTION", "SYNTHETIC_BASE"))
        observed = orchestrate(catalog, sdi=BranchInput(mata=(MATAReference("lag", "M2", "verified"),)))
        self.assertEqual(observed.sdi.state, "ABSTENTION")

    def test_policy_order_and_no_fallback_outside_policy(self):
        catalog = self.base_catalog([self.stem(self.k, "B", Role.INSTRUMENTAL)])
        plans = {item.candidate.recipe_id: item for item in catalog.sdv}
        base, alternative = plans["rr-b"], plans["k-b"]
        evidence = self.evidence(base, alternative)
        self.assertEqual(orchestrate(catalog, sdv=BranchInput(synthetic_evidence=evidence)).sdv.state,
                         "REVIEW_REQUIRED")
        self.assertEqual(orchestrate(catalog, sdv=BranchInput(
            synthetic_evidence=self.evidence(alternative))).sdv.state, "REVIEW_REQUIRED")
        preferred = policy_for(catalog, Engine.SDV, [alternative.candidate.id, base.candidate.id], "fixture")
        chosen = orchestrate(catalog, sdv=BranchInput(preferred, evidence))
        self.assertEqual(chosen.sdv.selected.candidate, alternative.candidate)
        self.assertEqual(chosen.sdi.state, "ABSTENTION")
        restricted = policy_for(catalog, Engine.SDV, [alternative.candidate.id], "fixture")
        exhausted = orchestrate(catalog, sdv=BranchInput(restricted, self.evidence(base)))
        self.assertEqual(exhausted.sdv.state, "REVIEW_REQUIRED")
        self.assertIsNone(exhausted.sdv.selected)
        invalid = Policy(Engine.SDV, self.run, (catalog.sdi[0].candidate,), "fixture")
        decision = orchestrate(catalog, sdv=BranchInput(invalid, evidence))
        self.assertEqual(decision.sdv.state, "REVIEW_REQUIRED")
        self.assertIsNone(decision.sdv.selected)
        with self.assertRaises(ValueError):
            policy_for(catalog, Engine.SDV, [catalog.sdi[0].candidate.id], "fixture")
