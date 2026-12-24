from copy import deepcopy
import hashlib
import json
import unittest

import numpy as np

from alice_sdv_sdi.synthetic_consensus_dsp import SyntheticStem
from alice_sdv_sdi.synthetic_contract_adapter import evaluate_trial, fixture_sha256


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def seal(plan):
    plan["sha256"] = digest({k: v for k, v in plan.items()
                             if k not in ("sha256", "s06", "execution_authorized", "generation_authorized")})


def fixture(branch, *, weighted=True):
    vocal = branch == "SDI"
    route = "k-e" if vocal else "rr-b"
    role = "full_vocal_estimate" if vocal else "instrumental_estimate"
    scope = "FULL_VOCAL_ESTIMATE" if vocal else "INSTRUMENTAL_ESTIMATE"
    mix = np.array([[8., -4.], [16., 20.]])
    base = np.array([[2., 0.], [4., 8.]])
    aux = np.array([[6., -4.], [0., 12.]])
    stems = {}

    def artifact(id_, values):
        return dict(id=id_, sha256=fixture_sha256(values), immutable_ref="fixture:" + id_)

    original = artifact("mix", mix)

    def operand(id_, values, model, family, slot, native, *, principal):
        stem_role = ("vocals-full" if vocal else "instrumental" if principal else "instrumental-full")
        stems[id_] = SyntheticStem(id_, "mix", branch, model, stem_role, values)
        identity = artifact(id_, values)
        details = dict(provider="MVSEP", checkpoint="fixture-checkpoint", version="fixture-version")
        config = dict(details, model=model, family=family, effective_config_sha256=digest(model),
                      native_stem=native, path_revision="fixture-path", mode=None)
        path = "fixture:provenance:" + id_
        source = dict(artifact=identity, model_id=model, role=role, slot=slot, configuration=config,
                      provider_input=original, pass_id="pass:" + id_, provenance_ref=path,
                      interval=[0, 2], channels=["L", "R"])
        plan = dict(source_id=id_, sha256=identity["sha256"],
                    family="Reverb Removal" if principal and not vocal else family,
                    role=("vocal" if principal else "vocals") if vocal else "instrumental",
                    slot=native if principal else None,
                    declaration=dict(model_id=model, sha256=identity["sha256"], mix_sha256=original["sha256"],
                                     semantic_scope=scope, semantics_ref="fixture:semantics:" + id_),
                    provenance=dict(details, status="DECLARED", pass_id=source["pass_id"],
                                    config_sha256=config["effective_config_sha256"], provenance_ref=path,
                                    slot=native))
        return source, plan

    anchor, base_record = operand("base-" + branch, base, "mt_8" if vocal else "mt_9",
                                  "MVSEP Karaoke" if vocal else "MVSEP Reverb Removal",
                                  "E" if vocal else "B", "vocals-full" if vocal else "instrum", principal=True)
    aux_id = "aux-" + branch
    if weighted:
        adjunct, aux_record = operand(aux_id, aux, "mt_171", "BS-Roformer",
                                      "vocals" if vocal else "instrumental",
                                      "vocals" if vocal else "instrumental", principal=False)
    ids = list(stems)
    leaf = ["source:" + i for i in ids]

    def node(id_, kind, inputs, nums=None, den=None):
        return dict(id=id_, kind=kind, inputs=inputs, numerators=nums or [], denominator=den)

    steps = [node("mix", "ORIGINAL_MIX", ["mix"])]
    steps.extend(node(key, "ORIGINAL_STEM", [id_]) for key, id_ in zip(leaf, ids))
    steps.append(node("base", "BASE_RECIPE", leaf[:1], [1], 1))
    if weighted:
        steps.append(node("estimate", "WEIGHTED_ESTIMATE", ["base", leaf[1]], [3, 1], 4))
    steps.append(node("subtract", "MIX_MINUS_ESTIMATE", ["mix", "estimate" if weighted else "base"]))
    graph = dict(contract_version=2, song_id="song", run_id="run", attempt_id="attempt", engine=branch,
                 mix=original, frame_count=2, sample_rate=44100, channels=["L", "R"], base_recipe=route,
                 base=[anchor], weights=dict(base_numerator=3, denominator=4,
                                             auxiliaries=[dict(source=adjunct, numerator=1)]) if weighted else None,
                 steps=steps)
    config = dict(method="ANCHORED_LINEAR_EXPERIMENT_V1",
                  parameters=dict(base_numerator=3, auxiliary_numerator=1, denominator=4),
                  fixed_conditions={"fixture": True}) if weighted else dict(method="BASE_ONLY", parameters={})
    plan = dict(schema="alice-assisted-plan-v1", song_id="song", branch=branch, mix_sha256=original["sha256"],
                base_route=route, base=base_record, auxiliaries=[aux_record] if weighted else [],
                configuration=config, scope=dict(start_frame=0, end_frame=2, channels=["L", "R"]),
                reviewed_contrast={"review_ref": "fixture:contrast"} if weighted else None,
                steps=[dict(operation="PROPOSE_SINGLE_AUXILIARY_ESTIMATE" if weighted else "BASE_ESTIMATE",
                            operands=ids), dict(operation="SUBTRACT_ESTIMATE_FROM_MIX",
                                                operands=["ORIGINAL_MIX", "ESTIMATE"])],
                s06="NOT_VERIFIED", execution_authorized=False, generation_authorized=False)
    seal(plan)
    review = dict(decision="SELECT_FOR_REVIEW" if weighted else "ABSTAIN", base_plan=None if weighted else plan,
                  review_plans=[plan] if weighted else [], selected=plan["sha256"] if weighted else None)
    report = dict(schema="alice-assisted-evaluation-v1", song_id="song", branches={branch: review},
                  execution_authorized=False, generation_authorized=False)
    evidence = dict(domain="SYNTHETIC", plan_sha256=plan["sha256"], graph_sha256=digest(graph),
                    references={i: "fixture:evidence:" + i for i in ["mix", *ids]})
    return report, plan, graph, mix, stems, evidence


def run(case, branch, **changes):
    report, plan, graph, mix, stems, evidence = case
    return evaluate_trial(report, **(dict(branch=branch, plan_sha256=plan["sha256"], graph=graph, mix=mix,
                                         stems=stems, evidence=evidence) | changes))


class SyntheticContractTest(unittest.TestCase):
    def test_weighted_arithmetic_and_independent_provenance(self):
        sdv, sdi = fixture("SDV"), fixture("SDI")
        sdv[0]["branches"].update(sdi[0]["branches"])
        sdi[0]["branches"].update(sdv[0]["branches"])
        for branch, case, model in (("SDV", sdv, "mt_9"), ("SDI", sdi, "mt_8")):
            with self.subTest(branch=branch):
                trial = run(case, branch)
                self.assertEqual(trial.status, "CALCULABLE", trial.reason)
                self.assertEqual([x["artifact"]["id"] for x in trial.operands], ["base-" + branch, "aux-" + branch])
                self.assertEqual(trial.operands[0]["model_id"], model)
                self.assertEqual(trial.operands[1]["provenance_ref"], "fixture:provenance:aux-" + branch)
                self.assertEqual(trial.operands[1]["validation_status"], "SYNTHETIC_ONLY")
                self.assertEqual((trial.result.numerators, trial.result.denominator), ((3, 1), 4))
                np.testing.assert_array_equal(trial.result.output, [[5., -3.], [13., 11.]])
                self.assertFalse(trial.execution_authorized or trial.generation_authorized)

    def test_cross_branch_graph_and_stem_blocked(self):
        sdv, sdi = fixture("SDV"), fixture("SDI")
        self.assertEqual(run(sdv, "SDV", graph=sdi[2]).status, "BLOCKED")
        wrong = dict(sdv[4], **{"aux-SDV": sdi[4]["aux-SDI"]})
        self.assertEqual(run(sdv, "SDV", stems=wrong).status, "BLOCKED")

    def test_partial_generic_or_absent_roles(self):
        for branch, roles in (("SDV", ("instrumental", "drums", "")),
                              ("SDI", ("vocals", "lead", "backing", "dry-vocals", ""))):
            for role in roles:
                with self.subTest(branch=branch, role=role):
                    case = fixture(branch)
                    id_ = "aux-" + branch
                    stem = case[4][id_]
                    case[4][id_] = SyntheticStem(id_, stem.mix_fixture_id, branch, stem.model_id, role, stem.samples)
                    self.assertEqual(run(case, branch).status, "BLOCKED")

    def test_partial_graph_slot_cannot_masquerade_as_full_voice(self):
        case = fixture("SDI")
        source = case[2]["weights"]["auxiliaries"][0]["source"]
        source["slot"] = source["configuration"]["native_stem"] = "lead"
        case[1]["auxiliaries"][0]["provenance"]["slot"] = "lead"
        seal(case[1])
        case[5].update(plan_sha256=case[1]["sha256"], graph_sha256=digest(case[2]))
        self.assertEqual(run(case, "SDI").status, "BLOCKED")

    def test_order_and_coefficients_cannot_be_changed(self):
        for field in ("inputs", "numerators"):
            case = fixture("SDV")
            graph = case[2]
            graph["steps"][-2][field].reverse()
            case[5]["graph_sha256"] = digest(graph)
            self.assertEqual(run(case, "SDV").status, "BLOCKED")

    def test_changed_fixture_content_blocked(self):
        case = fixture("SDV")
        self.assertEqual(run(case, "SDV", mix=-case[3]).status, "BLOCKED")

    def test_missing_ambiguous_or_unrelated_evidence(self):
        case = fixture("SDV")
        for evidence in (None, case[5] | {"domain": "OPERATIONAL"},
                         case[5] | {"graph_sha256": digest("another")},
                         case[5] | {"references": {"mix": "fixture:only"}}):
            with self.subTest(evidence=evidence):
                self.assertEqual(run(case, "SDV", evidence=evidence).status, "ABSTAIN")
        case[1]["base"]["provenance"]["status"] = "PARTIAL"
        seal(case[1])
        self.assertEqual(run(case, "SDV").status, "ABSTAIN")

    def test_base_only_is_a_separate_explicit_operation(self):
        case = fixture("SDI", weighted=False)
        self.assertEqual(run(case, "SDI", plan_sha256=None).status, "ABSTAIN")
        trial = run(case, "SDI")
        self.assertEqual(trial.status, "CALCULABLE", trial.reason)
        np.testing.assert_array_equal(trial.result.output, [[6., -4.], [12., 12.]])

    def test_review_never_chooses_or_authorizes_execution(self):
        case = fixture("SDI")
        review = run(case, "SDI", plan_sha256=None)
        self.assertEqual((review.status, review.review_decision), ("PRESENT_ALTERNATIVES", "SELECT_FOR_REVIEW"))
        self.assertIsNone(review.result)
        for approval in ({"status": "INCOMPLETE"}, {"branch": "SDV", "status": "READY_FOR_HANDOFF"}):
            report = deepcopy(case[0]) | {"preflight": approval}
            trial = run((report, *case[1:]), "SDI")
            self.assertEqual(trial.provisioning_status, "HOST_NOT_CONNECTED")
            self.assertEqual(trial.execution_status, "NOT_AUTHORIZED")
            self.assertFalse(trial.execution_authorized or trial.generation_authorized)
