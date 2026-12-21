"""Isolated signing authorities. Nothing here provisions a deployed host."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from alice_sdv_sdi import compatibility_gate as gate
from alice_sdv_sdi.numeric_executor import execute
from alice_sdv_sdi.trusted_host import Claim, Grant, SignedClaim, TrustedHost, signing_bytes
import test_branch_coordinator as fixtures


class Registry:
    def __init__(self, policy, key):
        self.reviewed = policy
        self.permissions = tuple(Grant('lab', key.public_key().public_bytes_raw(), 'test host',
                                       gate.EvidenceDomain.OPERATIONAL, prop, 'test-only')
                                 for prop in gate.Property)
        self.batch = ()
        self.revoked = set()
        self.sources = {s.id: (s.immutable_ref, s.id.encode())
                        for step in policy.route.operation.steps for term in step.operands
                        if isinstance(s := term.source, gate.Artifact)}

    def policy(self, operation):
        return self.reviewed

    def grants(self):
        return self.permissions

    def records(self, operation):
        return self.batch

    def active(self, record):
        return record.signature not in self.revoked

    def artifact(self, source_id):
        return self.sources[source_id]


class HostTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.BranchCoordinatorTest()
        f.setUp()
        self.policy = f.policy('rr-a-minus-d', alternate=True)
        self.route = self.policy.route
        self.key = Ed25519PrivateKey.generate()
        self.registry = Registry(self.policy, self.key)
        self.host = TrustedHost(self.registry)
        self.batch = tuple(self.sign(Claim('lab', 100, 200, e))
                           for e in fixtures.evidence(self.route.operation))
        self.registry.batch = self.batch
        self.first = self.batch[0].claim
        clock = patch('alice_sdv_sdi.trusted_host.time.time_ns', return_value=100_000_000_000)
        self.clock = clock.start()
        self.addCleanup(clock.stop)

    def sign(self, claim, key=None):
        return SignedClaim(claim, (key or self.key).sign(signing_bytes(claim)))

    def deny(self, outcome):
        self.assertIsNone(outcome.authorization)
        self.assertIs(outcome.status, gate.Status.ABSTENTION)

    def permit(self):
        outcome = self.host.authorize(self.route)
        self.assertIs(outcome.status, gate.Status.ADMISSIBLE)
        self.assertEqual(len(outcome.decision.evidence), 2 * len(gate.Property))
        self.assertIsNotNone(outcome.authorization)
        return outcome.authorization

    def test_signed_chain_revalidated_without_enabling_execution(self):
        receipt = self.permit()
        fresh = self.host.revalidate(receipt, self.route)
        self.assertIsNotNone(fresh.authorization)
        self.assertIsNot(fresh.authorization, receipt)
        self.assertEqual(execute(None, fresh.authorization, self.route, self.policy, None, None).status,
                         'ABSTENTION')
        self.assertIs(gate.evaluate(self.route.operation).status, gate.Status.ABSTENTION)
        self.deny(TrustedHost(None).authorize(self.route))

    def test_unsigned_forged_or_tampered_extra_record_blocks_entire_batch(self):
        changed = replace(self.first, evidence=replace(self.first.evidence, id='extra'))
        for extra in (changed.evidence, self.sign(changed, Ed25519PrivateKey.generate()),
                      replace(self.batch[0], claim=changed),
                      replace(self.batch[0], claim=replace(self.first, expires=300))):
            self.registry.batch = self.batch + (extra,)
            self.deny(self.host.authorize(self.route))

    def test_signed_but_untrusted_records(self):
        e = self.first.evidence
        for claim in (replace(self.first, issuer='unknown'),
                      replace(self.first, valid_from=101), replace(self.first, expires=100),
                      *(replace(self.first, evidence=replace(e, **change)) for change in (
                          dict(authority='other'), dict(method_revision='test-only:v2'),
                          dict(domain=gate.EvidenceDomain.SYNTHETIC), dict(interval=(0, 4)),
                          dict(channels=('R',)), dict(step_id='absent')))):
            self.registry.batch = (self.sign(claim), *self.batch[1:])
            self.deny(self.host.authorize(self.route))
        self.registry.batch = self.batch
        self.registry.permissions = self.registry.permissions[1:]
        self.deny(self.host.authorize(self.route))

    def test_live_artifacts_not_just_signed_metadata(self):
        receipt = self.permit()
        for sid, (ref, data) in tuple(self.registry.sources.items()):
            for altered in ((ref, data + b'!'), (ref + '!', data)):
                self.registry.sources[sid] = altered
                self.deny(self.host.revalidate(receipt, self.route))
            self.registry.sources[sid] = ref, data

    def test_signed_scope_cannot_move_between_operations(self):
        op = self.route.operation
        for changed in (replace(op, attempt_id='new'), replace(op, candidate_id='other'),
                        replace(op, provider_pass_id='other'), replace(op, recipe_revision='other'),
                        replace(op, engine='SDI'), replace(op, mix=replace(op.mix, sha256='0'*64)),
                        replace(op, configuration=replace(op.configuration, path_revision='other'))):
            claim = replace(self.first, evidence=replace(self.first.evidence, operation=changed))
            self.registry.batch = (self.sign(claim), *self.batch[1:])
            self.deny(self.host.authorize(self.route))

    def test_reuse_even_with_new_approved_policy_and_valid_signatures(self):
        receipt = self.permit()
        self.deny(TrustedHost(self.registry).revalidate(receipt, self.route))
        changed = replace(self.route, operation=replace(self.route.operation, attempt_id='next'))
        self.registry.reviewed = replace(self.policy, route=changed)
        self.registry.batch = tuple(self.sign(Claim('lab', 100, 200, e))
                                    for e in fixtures.evidence(changed.operation))
        self.assertIsNotNone(self.host.authorize(changed).authorization)
        self.deny(self.host.revalidate(receipt, changed))

    def test_live_revocation_expiration_policy_and_service_failure(self):
        receipt = self.permit()
        self.registry.revoked.add(self.batch[-1].signature)
        self.deny(self.host.authorize(self.route))
        self.deny(self.host.revalidate(receipt, self.route))
        self.registry.revoked.clear()
        self.clock.return_value = 200_000_000_000
        self.deny(self.host.revalidate(receipt, self.route))
        self.clock.return_value = 150_000_000_000
        for method in ('policy', 'active', 'grants', 'records', 'artifact'):
            with patch.object(self.registry, method, side_effect=OSError):
                self.deny(self.host.revalidate(receipt, self.route))
        with patch.object(self.registry, 'active', return_value=None):
            self.deny(self.host.revalidate(receipt, self.route))
        self.registry.reviewed = replace(self.policy, revision='new')
        self.deny(self.host.revalidate(receipt, self.route))

    def test_contradiction_and_missing_final_step(self):
        violation = replace(self.first.evidence, finding=gate.Finding.VIOLATION)
        self.registry.batch = (*self.batch, self.sign(replace(self.first, evidence=violation)))
        self.deny(self.host.authorize(self.route))
        violation = replace(violation, id='independent')
        self.registry.batch = (*self.batch, self.sign(replace(self.first, evidence=violation)))
        self.assertIs(self.host.authorize(self.route).status, gate.Status.INCOMPATIBLE)
        self.registry.batch = self.batch[:len(gate.Property)]
        self.deny(self.host.authorize(self.route))
