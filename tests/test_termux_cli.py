"""CLI checks with disposable WAVs; no operational signing material is created."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from alice_sdv_sdi import accredited_cli as cli
from alice_sdv_sdi.file_host_registry import decode
from alice_sdv_sdi.trusted_host import _encode
import test_route_adapter as route_fixtures


class TermuxCLI(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = route_fixtures.RouteAdapterTest()
        fixture.setUp()
        manifest = fixture.manifest
        manifest["stems"] = [s for s in manifest["stems"] if s["stem_id"] != "rr-E"]
        self.assertEqual(len(manifest["stems"]), 6)
        self.originals = {}
        for i, a in enumerate([manifest["mix"], *(s["artifact"] for s in manifest["stems"])]):
            path = self.root / f"input {i}.wav"
            with wave.open(str(path), "wb") as stream:
                stream.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
                stream.writeframes(bytes([i, 0, 64 + i, 0]) * 8)
            self.originals[path] = path.read_bytes()
            a["path"] = path.name
            del a["m1"], a["sha256"]
        self.job = self.root / "job.json"
        self.job.write_text(json.dumps({
            "manifest": manifest, "routes": {
                name: {"attempt_id": name + "-1", "pass_id": name.split("-")[0], "path_revision": "test:path"}
                for name in cli._ROUTES
            }
        }))
        self.registry = self.root / "registry.json"

    def invoke(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main([*argv, "--job", str(self.job)])
        return code, out.getvalue(), err.getvalue()

    def test_prepare_reads_m1_and_exports_exact_unsigned_operations(self):
        completed = subprocess.run(
            [sys.executable, "-m", "alice_sdv_sdi.accredited_cli", "prepare", "--job", str(self.job)],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual((completed.returncode, completed.stderr), (0, ""))
        data = json.loads(completed.stdout)
        self.assertEqual(len(data["m1"]), 7)
        self.assertEqual(set(data["operations"]), set(cli._ROUTES))
        for name, terms in {"rr-a-minus-d": (1, -1), "k-c-plus-d": (1, 1)}.items():
            op = decode(data["operations"][name])
            self.assertEqual(_encode(op), data["operations"][name])
            self.assertEqual(tuple(t.sign for t in op.steps[0].operands), terms)
        for p, contents in self.originals.items():
            self.assertEqual(p.read_bytes(), contents)

    def write_registry(self, **changes):
        routes, _, _ = cli.load_job(self.job)
        self.registry.write_text(json.dumps({
            "schema_version": 1, "valid_from": 1, "expires": 4_000_000_000,
            "grants": [], "claims": [], "revoked_signatures": [],
            "policies": [{"operation": _encode(r.operation), "branch": r.operation.engine,
                          "revision": "test:policy", "reason": "denial fixture", "allow_alternative": True}
                         for r in routes.values()],
        } | changes))
        self.registry.chmod(0o600)

    def test_missing_registry_reports_all_four_and_run_does_not_render(self):
        with patch.object(cli, "run_accredited_route") as render:
            code, out, err = self.invoke("run", "--registry", str(self.registry),
                                         "--output", str(self.root))
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(len(out.splitlines()), 4)
        self.assertTrue(all(json.loads(line)["status"] == "ABSTENTION" for line in out.splitlines()))
        self.assertTrue(all("registry.json" in json.loads(line)["reason"] for line in out.splitlines()))
        render.assert_not_called()
        self.assertEqual(set(self.root.glob("*.wav")), set(self.originals))

    def test_empty_grants_and_claims_do_not_authorize(self):
        self.write_registry()
        code, out, _ = self.invoke("check", "--registry", str(self.registry))
        self.assertEqual(code, 2)
        self.assertTrue(all("missing operational grants or exact signed claims" in json.loads(line)["reason"]
                            for line in out.splitlines()))

    def test_expired_or_public_registry_rejected(self):
        self.write_registry(expires=2)
        code, out, _ = self.invoke("check", "--registry", str(self.registry))
        self.assertEqual(code, 2)
        self.assertIn("validity interval", out)
        self.registry.chmod(0o644)
        code, out, _ = self.invoke("check", "--registry", str(self.registry))
        self.assertEqual(code, 2)
        self.assertIn("registry file must be private", out)

    def test_policy_cannot_be_inferred_from_prepared_route(self):
        self.write_registry(policies=[])
        code, out, _ = self.invoke("check", "--registry", str(self.registry))
        self.assertEqual(code, 2)
        self.assertTrue(all("missing or ambiguous exact host policy" in json.loads(line)["reason"]
                            for line in out.splitlines()))
