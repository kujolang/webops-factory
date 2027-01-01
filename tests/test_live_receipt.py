import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from live_receipt import validate, ROLES


class LiveReceiptTests(unittest.TestCase):
    def test_approval_requires_bound_provider_roles(self):
        # Dummy digests exercise the shape only. These are never qualification evidence.
        record = dict(
            id="20260101T000000Z-00000000",
            mode="live",
            provider="codex",
            providerCalls=4,
            providerLimit=4,
            roles=list(ROLES),
            status="approval_required",
            review="pass",
            productionMutation=False,
            counts=dict(before=5, after=0, repaired=5, pages=3),
        )
        record.update({key: "a" * 64 for key in ("sha256", "binding", "patch", *ROLES)})
        validate(record)
        for change in (
            dict(mode="fixture"),
            dict(providerCalls=5),
            dict(review="incomplete"),
            dict(status="blocked"),
            dict(roles=list(ROLES[:-1])),
            dict(binding=""),
            dict(productionMutation=True),
            dict(provider="fixture"),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(record | change)
        for stub in [None, True, {"mode": "live"}]:
            with self.assertRaises(ValueError):
                validate(stub)
