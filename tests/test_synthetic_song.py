from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from alice_sdv_sdi import engines as e
from alice_sdv_sdi.orchestrator import BranchInput, build_catalog
from alice_sdv_sdi.synthetic_dual_host import TrustedBranchInput
from alice_sdv_sdi.synthetic_host import HostSettings
from alice_sdv_sdi.synthetic_song import SongBranch, start_song_host
from mata.streaming import AudioInfo, Result, Status
from test_synthetic_contract_adapter import fixture
from test_synthetic_dual_host import operation, startup
import test_motor_orchestrator as routes


def artifact(ref):
    info = AudioInfo("SYNTHETIC", "FLOAT64", 64, 44100, 2, 2, 32, 64)
    return e.Artifact(ref["id"], Result(Status.COMPLETE, 2, 2, 1, sample_rate=44100,
                                        sha256=ref["sha256"], info=info))


class SongTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name, "snapshot")
        path.write_bytes(b"{}")
        self.settings = HostSettings(path, "0" * 64, path.parent)
        self.models, self.stems = [], []
        self.run_info = e.Run("run", "song", artifact(fixture("SDV")[2]["mix"]))
        for name in ("SDV", "SDI"):
            report, plan, graph, *_ = fixture(name)
            setattr(self, name.lower(), SongBranch(TrustedBranchInput(report)))
            for source, record in ((graph["base"][0], plan["base"]),
                                   (graph["weights"]["auxiliaries"][0]["source"], plan["auxiliaries"][0])):
                c = source["configuration"]
                model = e.ModelRun(source["pass_id"], self.run_info, e.Family(c["family"]),
                                   c["provider"], source["model_id"], c["checkpoint"], c["version"],
                                   c["effective_config_sha256"], 0 if source["model_id"] == "mt_8" else None)
                self.models.append(model)
                self.stems.append(e.Stem(source["slot"], e.Role(source["role"]), artifact(source["artifact"]),
                                         model, record["declaration"]["semantics_ref"]))
        self.handle = start_song_host(self.settings)

    def evaluate(self, **branches):
        result = self.handle(self.run_info, self.models, self.stems, **branches)
        for item in (result, result.sdv, result.sdi):
            if item is not None:
                self.assertFalse(item.execution_authorized or item.generation_authorized)
                if item is not result:
                    self.assertEqual(item.synthetic.status, "BLOCKED")
                    self.assertFalse(item.synthetic.execution_authorized or item.synthetic.generation_authorized)
                    trial = item.synthetic.trial
                    if trial:
                        self.assertFalse(trial.execution_authorized or trial.generation_authorized)
        return result

    def test_catalog_preview_and_omissions(self):
        self.stems.pop(0)
        self.sdi.review.report["branches"]["SDI"]["decision"] = "ABSTAIN"
        result = self.evaluate(sdv=self.sdv, sdi=self.sdi)
        self.assertTrue(any(o.recipe_id == "rr-b" and o.reason == "missing stem slot"
                            for o in result.catalog.omissions))
        self.assertEqual(len(result.catalog.sdv), 1)
        self.assertEqual(len(result.catalog.sdi), 2)
        self.assertEqual(result.sdv.decision.state, "ABSTENTION")
        self.assertEqual(result.sdv.synthetic.trial.status, "PRESENT_ALTERNATIVES")
        self.assertEqual(result.sdi.synthetic.trial.status, "ABSTAIN")

    def test_missing_contracts_and_no_request_settings(self):
        with patch.dict("sys.modules", {"alice_sdv_sdi.consensus_graph": None}):
            selected = replace(self.sdv.review, plan_sha256=fixture("SDV")[1]["sha256"])
            result = self.evaluate(sdv=SongBranch(selected))
        self.assertEqual(result.sdv.synthetic.reason, "ORIGINAL_CONTRACTS_UNAVAILABLE")
        self.assertIsNone(result.sdi)
        with self.assertRaises(TypeError):
            self.evaluate(settings=self.settings)

    def test_recommendation_never_selects(self):
        catalog = build_catalog(self.run_info, self.models, self.stems)
        base = next(a for a in catalog.sdv if a.recipe.primary)
        planning = BranchInput(synthetic_evidence=routes.OrchestratorTest.evidence(base))
        result = self.evaluate(sdv=replace(self.sdv, planning=planning))
        self.assertEqual(result.sdv.decision.state, "SYNTHETIC_BASE")
        self.assertEqual(result.sdv.synthetic.trial.status, "PRESENT_ALTERNATIVES")
        self.assertIsNone(result.sdv.synthetic.trial.result)

    def selected(self):
        host = startup.HostStartupTest()
        self.addCleanup(host.doCleanups)
        host.setUp()
        self.handle = start_song_host(host.settings)
        catalog = build_catalog(self.run_info, self.models, self.stems)
        for slot in ("sdv", "sdi"):
            inputs = operation(host.fixture, slot.upper())
            if slot == "sdi":
                base, = inputs.graph.base
                base = replace(base, configuration=replace(base.configuration, mode="0"))
                graph = replace(inputs.graph, base=(base,))
                inputs = replace(inputs, graph=graph,
                                 fixture_evidence=dict(inputs.fixture_evidence, graph_sha256=graph.sha256))
            planning = BranchInput(synthetic_evidence=routes.OrchestratorTest.evidence(*getattr(catalog, slot)))
            setattr(self, slot, SongBranch(inputs, planning))

    @unittest.skipIf(startup.original.h6 is None, "requires original contracts")
    def test_explicit_dual_and_single(self):
        self.selected()
        for slots in (("sdv", "sdi"), ("sdv",), ("sdi",)):
            result = self.evaluate(**{s: getattr(self, s) for s in slots})
            for slot in ("sdv", "sdi"):
                item = getattr(result, slot)
                if slot not in slots:
                    self.assertIsNone(item)
                    continue
                self.assertEqual(item.synthetic.reason, "NO_INVENTORY_NO_PREFLIGHT")
                self.assertEqual(item.synthetic.trial.status, "CALCULABLE")
                self.assertEqual(item.synthetic.trial.branch, slot.upper())
                self.assertEqual(set(item.candidate_ids),
                                 {a.candidate.id for a in getattr(result.catalog, slot)})

    @unittest.skipIf(startup.original.h6 is None, "requires original contracts")
    def test_crossed_plan_evidence_and_incomplete_binding(self):
        self.selected()
        for field in ("plan_sha256", "graph", "fixture_evidence"):
            review = replace(self.sdv.review, **{field: getattr(self.sdi.review, field)})
            result = self.evaluate(sdv=SongBranch(review, self.sdv.planning), sdi=self.sdi)
            self.assertFalse(result.sdv.synthetic.trial and result.sdv.synthetic.trial.result)
            self.assertEqual(result.sdi.synthetic.trial.status, "CALCULABLE")
        bad = replace(self.sdi, planning=self.sdv.planning)
        self.assertIsNone(self.evaluate(sdi=bad).sdi.synthetic.trial)
        for update in (dict(semantics_ref=None), dict(semantics_ref="different"),
                       dict(origin=replace(self.models[2], checkpoint=""))):
            saved = self.stems[2]
            self.stems[2] = replace(saved, **update)
            result = self.evaluate(sdv=self.sdv, sdi=self.sdi)
            self.assertIsNone(result.sdi.synthetic.trial)
            self.assertEqual(result.sdv.synthetic.trial.status, "CALCULABLE")
            self.stems[2] = saved
