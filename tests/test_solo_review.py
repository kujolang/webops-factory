"""Solo-owner decisions preserve role, evidence and identity boundaries."""

import argparse
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import operator_cli as ops
from packet import verify_attribution


class SoloReview(unittest.TestCase):
    def setUp(self):
        self.review = dict(
            reviewer="page-reviewer",
            reviewerType="agent",
            verdict="pass",
            reason="Checked both viewports and the diff",
            recordedAt="2027-01-01T01:00:00+00:00",
            reviewedPacket="a" * 64,
            provenance="Independent review session",
        )
        self.owner = dict(
            actor="Author",
            actorType="human",
            reason="Local handoff only",
            recordedAt="2027-01-01T01:02:00+00:00",
            reviewedPacket="b" * 64,
            provenance="Explicit owner response on this candidate",
        )

    def test_cli_preserves_attribution(self):
        parser = argparse.ArgumentParser()
        ops.commands(parser.add_subparsers(dest="command"))
        args = parser.parse_args([
            "review", "run", "pass", "--actor", "critic", "--actor-type", "agent",
            "--reason", "Verified", "--digest", "a" * 64, "--provenance", "run-42",
        ])
        with patch.object(ops, "transition") as transition:
            ops.dispatch(args)
            transition.assert_called_once_with(
                "run", "pass", "critic", "Verified", "a" * 64, "agent", "run-42"
            )

    def test_review_is_bound_to_original_and_independent_author(self):
        state = dict(parentDigest="a" * 64)
        verify_attribution(self.review, None, dict(author="Author"), state)
        for change in (
            {"reviewer": " AUTHOR "},
            {"reviewerType": "unknown"},
            {"provenance": " "},
            {"recordedAt": "2027-01-01"},
            {"reviewedPacket": "c" * 64},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_attribution(dict(self.review, **change), None, dict(author="Author"), state)

    def test_human_author_can_accept_but_reviewer_cannot(self):
        state = dict(parentDigest="b" * 64)
        verify_attribution(self.review, self.owner, dict(author="Author"), state)
        for change in (
            {"actor": " PAGE-REVIEWER "},
            {"actorType": "agent"},
            {"provenance": ""},
            {"reviewedPacket": "a" * 64},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_attribution(self.review, dict(self.owner, **change), dict(author="Author"), state)
        with self.assertRaises(ValueError):
            verify_attribution(self.review, {"actor": "Author"}, dict(author="Author"), state)

    def test_legacy_packet_is_still_readable(self):
        verify_attribution({"verdict": "pass"}, {"actor": "Owner"}, {}, {})
