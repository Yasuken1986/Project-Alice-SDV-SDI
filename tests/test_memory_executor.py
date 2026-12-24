"""Check the memory calculation without creating operational evidence or opening files."""

from dataclasses import replace
import math
import struct
import unittest
from unittest.mock import patch

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.branch_coordinator import Authorization, BranchCoordinator, BranchPolicy
from alice_sdv_sdi.m1_binding import bind_m1_results
from alice_sdv_sdi.memory_executor import _render, execute_in_memory
from alice_sdv_sdi.numeric_executor import Block, _graph
import test_numeric_executor as arrays
import test_route_adapter as routes


class MemoryExecutorTest(unittest.TestCase):
    def setUp(self):
        self.fixture = routes.RouteAdapterTest()
        self.fixture.setUp()

    def route(self, name, binding=None):
        plan, host = self.fixture.fixture(name, binding)
        return self.fixture.invoke(plan, host, binding=binding)

    def render(self, route, source):
        return _render(route, _graph(route), source, domain="SYNTHETIC")

    def test_split_stereo_routes_preserve_order_and_geometry(self):
        for name, channels in (
            ("rr-b", (9., 28.)),
            ("rr-a-minus-d", (11., 31.)),
            ("k-e", (6., 25.)),
            ("k-c-plus-d", (-1., 17.)),
        ):
            with self.subTest(recipe=name):
                route = self.route(name)
                count = route.operation.frame_count
                contiguous = arrays.MemorySource(route.operation)
                split = arrays.MemorySource(route.operation)
                split.chunks.update({key: chunks for key, chunks in
                                     zip(split.artifacts, ((3, 2, 3), (2, 1, 5), (8,)))})
                first = self.render(route, contiguous)
                self.assertEqual(first, self.render(route, split))
                self.assertEqual((first.receipt.status, first.receipt.frames), ("SYNTHETIC_COMPLETE", count))
                expected = tuple((channels[0] - i, channels[1] - i) if name == "k-c-plus-d"
                                 else (channels[0] + i, channels[1] + i) if name == "rr-a-minus-d"
                                 else channels for i in range(count))
                self.assertEqual(tuple(struct.iter_unpack("<ff", first.pcm_f32le)), expected)

    def test_derived_step_runs_before_subtraction(self):
        for name in ("rr-a-minus-d", "k-c-plus-d"):
            route = self.route(name)
            source = arrays.MemorySource(route.operation)
            for key in source.values:
                value = 1.0 if key == "mix" else (-float(2**53) if key == "k-D" else float(2**53))
                source.values[key] = ((value, -value),) * 8
            result = self.render(route, source)
            self.assertEqual(tuple(struct.iter_unpack("<ff", result.pcm_f32le)), ((1., -1.),) * 8)

    def test_bad_later_blocks_discard_partial_output(self):
        route = self.route("rr-b")
        op = route.operation
        base = Block(op.mix, 0, 4, 44100, ("L", "R"), ((1., 2.),) * 4)
        last = replace(base, start=4, end=8)
        for tail in ((), (replace(last, start=5),), (replace(last, frames=((1., 2.),)),),
                     (replace(last, artifact=replace(op.mix, immutable_ref="changed")),),
                     (replace(last, sample_rate=48000),), (replace(last, channels=("L",)),),
                     (replace(last, frames=((1.,),) * 4),)):
            source = arrays.MemorySource(op)
            source.overrides["mix"] = (base, *tail)
            result = self.render(route, source)
            self.assertEqual(result.receipt.status, "ABSTENTION")
            self.assertIsNone(result.pcm_f32le)
        source = arrays.MemorySource(op)
        source.chunks["mix"] = (4, 4)
        with patch.object(source, "identity", side_effect=(op.mix, replace(op.mix, sha256="0" * 64))):
            result = self.render(route, source)
        self.assertEqual(result.receipt.reason, "source identity changed")
        self.assertIsNone(result.pcm_f32le)

    def test_nonfinite_and_exact_float32_boundary(self):
        route = self.route("rr-b")
        maximum = float.fromhex("0x1.fffffep127")
        for value in (float("nan"), float("inf"), math.nextafter(maximum, math.inf), 1e200):
            with self.subTest(value=value):
                source = arrays.MemorySource(route.operation)
                source.values["mix"] = ((value, -value),) * 8
                source.values["rr-B"] = ((0., 0.),) * 8
                self.assertIsNone(self.render(route, source).pcm_f32le)
        source.values["mix"] = ((maximum, -maximum),) * 8
        self.assertEqual(self.render(route, source).pcm_f32le, struct.pack("<ff", maximum, -maximum) * 8)

    def test_public_entry_revalidates_without_contacting_source(self):
        manifest = self.fixture.manifest
        results = self.fixture.results
        # Only declarations; no file exists or is read.
        for declared in (manifest["mix"], *(s["artifact"] for s in manifest["stems"])):
            declared["m1"]["info"]["container"] = "WAV"
            id_ = declared["source_id"]
            old = results[id_]
            results[id_] = replace(old, info=replace(old.info, container="WAV"))
        binding = bind_m1_results(manifest, results)
        route, other = (self.route(name, binding) for name in ("rr-b", "k-e"))
        policy, crossed = (BranchPolicy(p.plan.recipe.engine, p, "review", "fixture")
                           for p in (route, other))
        coordinator = BranchCoordinator()
        decision = gate.evaluate(route.operation)
        claimed = replace(decision, status=gate.Status.ADMISSIBLE)
        # Even a same-process forged issuer cannot substitute for a fresh decision.
        forged = Authorization(policy, claimed, coordinator._issuer)
        foreign = Authorization(policy, claimed, BranchCoordinator()._issuer)
        source = arrays.MemorySource(route.operation)
        with patch.object(coordinator, "revalidate", wraps=coordinator.revalidate) as revalidate, \
                patch.object(source, "blocks", side_effect=AssertionError("unexpected samples")) as blocks:
            for auth, selected in ((None, policy), (decision, policy), (foreign, policy),
                                   (forged, crossed), (forged, policy)):
                result = execute_in_memory(coordinator, auth, route, selected, source)
                self.assertEqual(result.receipt.status, "ABSTENTION")
                self.assertIsNone(result.pcm_f32le)
            self.assertEqual(revalidate.call_count, 3)
            blocks.assert_not_called()
            self.assertEqual(source.calls, {})
