"""Synthetic metadata and operation graphs only."""
from dataclasses import replace
import unittest

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.engines import Engine
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.route_adapter import HostRoute, HostSource, PreparedRoute, prepare
from test_input_manifest import fixture_manifest, fixture_stem
from test_m1_binding import host_result


class RouteAdapterTest(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture_manifest()
        for p, slot, role in (
            ("rr", "A", "rr_restored_instrumental_plus_lead"), ("rr", "D", "rr_dry_voice"),
            ("k", "C", "karaoke_backing_voice"), ("k", "D", "karaoke_lead_voice"),
            ("rr", "E", "full_vocal_estimate"),
        ):
            self.manifest["stems"].append(fixture_stem(p, slot, role))
        self.manifest["derivations"] = [
            {"derivation_id": "ad", "pass_id": "rr", "recipe_id": "rr-a-minus-d",
             "stem_ids": ["rr-A", "rr-D"], "semantics_ref": "fixture:ad"},
            {"derivation_id": "cd", "pass_id": "k", "recipe_id": "k-c-plus-d",
             "stem_ids": ["k-C", "k-D"], "semantics_ref": "fixture:cd"},
        ]
        self.results = {sid: host_result(sid)
                        for sid in ("mix", "rr-B", "rr-A", "rr-D", "k-E", "k-C", "k-D", "rr-E")}
        self.binding = bind_m1_results(self.manifest, self.results)
        self.assertFalse(self.binding.diagnostics)

    def fixture(self, recipe="rr-b", binding=None):
        binding = self.binding if binding is None else binding
        plan = next(p for p in binding.catalog.sdv + binding.catalog.sdi if p.candidate.recipe_id == recipe)
        c, origin = plan.candidate, plan.candidate.origin
        ids = {origin.run.mix.source_id, *(s.artifact.source_id for s in c.stems)}
        sources = tuple(HostSource(s, s.location)
                        for s in binding.ingestion.sources if s.source_id in ids)
        mix = next(s for s in sources if s.declaration.source_id == "mix")
        config = gate.Configuration(origin.provider, origin.family.value, origin.model,
                                    origin.checkpoint, origin.version, origin.config_sha256, "host:v1",
                                    ",".join(s.slot for s in c.stems),
                                    "0" if origin.add_opt2 is not None else None)
        host = HostRoute(c.id, origin.run.song_id, origin.run.run_id, origin.pass_id, c.recipe_id,
                         config, gate.Artifact("mix", mix.declaration.sha256, mix.immutable_ref), sources)
        return plan, host

    def invoke(self, plan, host, *, binding=None, candidate=None, branch=None):
        return prepare(self.binding if binding is None else binding, branch or plan.recipe.engine,
                       candidate or plan.candidate, "attempt-1", {host.candidate_id: host})

    def test_four_exact_graphs_remain_unauthorized(self):
        for recipe, derived, final in (
            ("rr-b", (), "rr-B"),
            ("rr-a-minus-d", (("rr-A", 1), ("rr-D", -1)), "estimate-v1"),
            ("k-e", (), "k-E"),
            ("k-c-plus-d", (("k-C", 1), ("k-D", 1)), "estimate-v1"),
        ):
            with self.subTest(recipe=recipe):
                plan, host = self.fixture(recipe)
                result = self.invoke(plan, host)
                self.assertIsInstance(result, PreparedRoute)
                self.assertIs(result.plan, plan)
                op = result.operation

                def operand(sid, sign):
                    source = gate.Artifact(sid, self.results[sid].sha256, f"fixture:{sid}")
                    return gate.Operand(source, sign)

                final_operand = gate.Operand(final, -1) if derived else operand(final, -1)
                steps = (gate.Step("mix-minus-estimate-v1", (operand("mix", 1), final_operand)),)
                if derived:
                    steps = (gate.Step("estimate-v1", tuple(operand(sid, sign) for sid, sign in derived)),) + steps
                self.assertEqual(op.steps, steps)
                self.assertEqual(op.candidate_id, plan.candidate.id)
                self.assertEqual(op.recipe_revision, f"engines:v1:{recipe}")
                self.assertEqual(op.provider_pass_id, host.pass_id)
                self.assertEqual(op.configuration, host.configuration)
                self.assertEqual(op.attempt_id, "attempt-1")
                self.assertEqual((op.frame_count, op.sample_rate, op.channels), (8, 44100, ("L", "R")))
                decision = gate.evaluate(op)
                self.assertIs(decision.status, gate.Status.ABSTENTION)
                self.assertIn("no operational verifier configured", decision.reason)

    def test_host_scope_configuration_and_references_are_required(self):
        plan, host = self.fixture("k-e")
        changes = [(replace(host, **{name: "wrong"}), name) for name in
                   ("pass_id", "recipe_id", "song_id", "run_id")]
        changes += [(replace(host, configuration=replace(host.configuration, **{name: "wrong"})),
                     "configuration." + name) for name in
                    ("provider", "family", "model", "checkpoint", "version", "mode",
                     "effective_config_sha256", "native_stem")]
        changes.append((replace(host, configuration=replace(host.configuration, path_revision="")),
                        "configuration.path_revision"))
        for changed, field in changes:
            with self.subTest(field=field):
                self.assertEqual(self.invoke(plan, changed).field, field)
        self.assertEqual(prepare(self.binding, Engine.SDI, plan.candidate, "attempt", {}).code,
                         "missing_host_route")
        for key, value in (("sha256", "0" * 64), ("location", "wrong"), ("m1_reference", "wrong")):
            ref = host.sources[0]
            wrong = replace(ref, declaration=replace(ref.declaration, **{key: value}))
            self.assertEqual(self.invoke(plan, replace(host, sources=(wrong, *host.sources[1:]))).code,
                             "host_source_mismatch")
        changed_ref = replace(host.sources[0], immutable_ref="fixture:substitute")
        self.assertEqual(self.invoke(plan, replace(host, sources=(changed_ref, *host.sources[1:]))).code,
                         "host_source_mismatch")
        self.assertEqual(self.invoke(plan, replace(host, sources=())).code, "source_reference_count")
    def test_provider_input_must_match_bound_mix_exactly(self):
        plan, host = self.fixture()
        accepted = self.invoke(plan, host)
        self.assertIsInstance(accepted, PreparedRoute)
        self.assertEqual(accepted.operation.provider_input, accepted.operation.mix)

        for provider_input in (
            replace(host.provider_input, sha256="0" * 64),
            replace(host.provider_input, id="another-id"),
            replace(host.provider_input, immutable_ref="fixture:another-ref"),
            gate.Artifact("transformed-input", "0" * 64, "fixture:transformed-input"),
            gate.Artifact("rr-B", self.results["rr-B"].sha256, "fixture:rr-B"),
        ):
            with self.subTest(provider_input=provider_input):
                result = self.invoke(plan, replace(host, provider_input=provider_input))
                self.assertNotIsInstance(result, PreparedRoute)
                self.assertEqual((result.code, result.field), ("provider_input_mismatch", "provider_input"))

    def test_mixed_pass_and_substituted_candidates_are_rejected(self):
        plan, host = self.fixture("rr-a-minus-d")
        c = plan.candidate
        a, d = c.stems
        changed_d = (
            replace(d, origin=replace(d.origin, pass_id="wrong")),
            replace(d, artifact=replace(d.artifact, read=replace(d.artifact.read, sha256="0" * 64))),
        )
        for altered in changed_d:
            self.assertEqual(self.invoke(plan, host, candidate=replace(c, stems=(a, altered))).code,
                             "candidate_mismatch")
        self.assertEqual(self.invoke(plan, host, branch=Engine.SDI).code, "wrong_branch")
        outside, host_outside = self.fixture("rr-e")
        self.assertEqual(self.invoke(outside, host_outside).code, "unsupported_recipe")

    def test_catalog_tampering_cannot_change_sign_order_or_dependency(self):
        plan, host = self.fixture("rr-a-minus-d")
        internal, final = plan.operations
        a, d = internal.terms
        mix_term, estimate = final.terms
        for operations in (
            (replace(internal, terms=(a, replace(d, sign=1))), final),
            (replace(internal, terms=(d, a)), final),
            (internal, replace(final, terms=(mix_term, replace(estimate, operand=d.operand)))),
        ):
            changed = replace(plan, operations=operations)
            catalog = replace(self.binding.catalog, sdv=tuple(
                changed if p == plan else p for p in self.binding.catalog.sdv))
            binding = replace(self.binding, ingestion=replace(self.binding.ingestion, catalog=catalog))
            self.assertEqual(self.invoke(plan, host, binding=binding).code, "plan_mismatch")

    def test_incomplete_stem_blocks_only_its_branch_after_global_binding(self):
        from dataclasses import asdict
        from mata.streaming import Status

        plan, host = self.fixture("rr-b")
        incomplete = replace(self.results["rr-B"], status=Status.INCOMPLETE, completed_frames=4,
                             reason="fixture", sha256=None)
        declared = next(s for s in self.manifest["stems"] if s["stem_id"] == "rr-B")["artifact"]
        declared["m1"] = dict(asdict(incomplete), status=incomplete.status.value)
        binding = bind_m1_results(self.manifest, dict(self.results, **{"rr-B": incomplete}))
        self.assertFalse(binding.diagnostics)
        self.assertTrue(any(o.recipe_id == "rr-b" for o in binding.catalog.omissions))
        # The rejected route never enters the bound catalog.
        self.assertEqual(self.invoke(plan, host, binding=binding).code, "candidate_mismatch")
        other, other_host = self.fixture("k-e", binding)
        self.assertIsInstance(self.invoke(other, other_host, binding=binding), PreparedRoute)

    def test_diagnostic_independent_of_record_order(self):
        plan, host = self.fixture()
        duplicated = replace(host, sources=host.sources + host.sources[:1])
        first = self.invoke(plan, duplicated)
        second = self.invoke(plan, replace(duplicated, sources=tuple(reversed(duplicated.sources))))
        self.assertEqual(first, second)
        self.assertEqual(first.code, "source_reference_count")
