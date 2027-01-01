"""Regression tests for report encoding and repeated search dimensions."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import observations, siteops


class ReceiptTests(unittest.TestCase):
    def test_large_receipt_preserves_exact_bytes(self):
        rows = [
            {"i": i, "label": "Guía ☀️\n", "data": [None, True, 0.25]}
            for i in range(2500)
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.json"
            expected = (json.dumps(rows, indent=2, ensure_ascii=False) + "\n").encode()
            with patch.object(
                siteops.json, "dumps", side_effect=AssertionError("Full receipt copy")
            ):
                siteops.write(path, rows)
            self.assertEqual(path.read_bytes(), expected)
            siteops.write(path, "raw\r\nno final newline")
            self.assertEqual(path.read_bytes(), b"raw\r\nno final newline")

    def test_late_encoding_failure_preserves_existing_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            path = siteops.write(Path(temp) / "report.json", "prior")
            with self.assertRaises(TypeError):
                siteops.write(path, list(range(8000)) + [object()])
            self.assertEqual(path.read_text(), "prior")
            self.assertEqual(list(Path(temp).iterdir()), [path])


class SearchTests(unittest.TestCase):
    def test_dimensions_share_resolution_but_keep_counts_and_validate_every_row(self):
        page = "https://example.org/fr/%C3%A9t%C3%A9/"
        name = "fr/été/index.html"
        rows = [
            dict(page=url, clicks=i, date="2026-01-01")
            for i, url in enumerate(
                [
                    page,
                    page,
                    page + "?q",
                    page + "?q",
                    page + "gone",
                    page + "gone",
                    page,
                ]
            )
        ]
        search = dict(
            siteId="fr",
            source="SearchBridge",
            synthetic=True,
            period=["2026-01-01"] * 2,
            dimensions=["page"],
            completeness="sample",
            property="https://example.org",
            rows=rows,
        )
        report = dict(
            pages=[name],
            findings=[
                dict(
                    id="a", file=name, kind="title", repairable=True, severity="warning"
                )
            ],
            advisories=[],
        )
        with patch.object(
            observations, "urlsplit", wraps=observations.urlsplit
        ) as split:
            observations.prioritize(report, search, "fr")
            self.assertEqual(split.call_count, 5)
        self.assertEqual(report["priority"][0]["clicks"], 7)
        self.assertEqual(report["search"]["unmatched"], [page + "gone"] * 2)
        self.assertEqual(report["search"]["ambiguous"], [page + "?q"] * 2)
        rows[-1]["clicks"] = -1
        with self.assertRaisesRegex(ValueError, "Invalid measurement"):
            observations.prioritize(report, search, "fr")
        rows[-1]["clicks"] = 6
        search["property"] = "https://other.example.org"
        observations.prioritize(report, search, "fr")
        self.assertIsNone(report["priority"][0]["clicks"])
