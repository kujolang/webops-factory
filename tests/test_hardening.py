"""Behavioral regressions for the post-qualification pass."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import observations, reader, siteops


class AnalysisTests(unittest.TestCase):
    def test_link_resolution_is_shared_but_occurrences_are_not(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "index.html").write_text(
                '<a href="chapter.html?q=1#known">OK</a><a href="chapter.html?q=2#gone">Bad</a><a href="gone.html">Old</a>'
                * 4
                + '<a href="//external.invalid/chapter.html#gone">Other</a>'
            )
            (root / "chapter.html").write_text('<h1 id="known">Chapter</h1>')
            with (
                patch.object(
                    siteops, "local_target", wraps=siteops.local_target
                ) as resolve,
                patch.object(siteops, "Tags", wraps=siteops.Tags) as parse,
            ):
                report = observations.analyze(root)
            self.assertEqual(resolve.call_count, 2)
            self.assertEqual(parse.call_count, 2)
            self.assertEqual(
                sum(f["kind"] == "broken_link" for f in report["findings"]), 4
            )
            self.assertEqual(
                sum(f["kind"] == "fragment" for f in report["advisories"]), 4
            )
            self.assertFalse(any(f["kind"] == "orphan" for f in report["advisories"]))
            (root / "gone.html").write_text("<h1>Restored</h1>")
            self.assertFalse(
                any(
                    f["kind"] == "broken_link"
                    for f in observations.analyze(root)["findings"]
                )
            )


class CoverageTests(unittest.TestCase):
    def sample(self):
        return dict(
            siteId="sample",
            policy="current",
            pages=["index.html", "clean.html"],
            findings=[],
            advisories=[],
            coverage=dict(
                imported=["index.html", "clean.html"],
                crawled=["index.html", "clean.html"],
                rendered={"index.html": dict(exit=0, overflow=[], journey={})},
            ),
        )

    def check_comparison(self, new, code, earlier=None):
        from types import SimpleNamespace
        import operator_cli

        result = observations.compare(self.sample(), new, earlier)
        self.assertFalse(result["quiet"])
        with (
            patch.object(operator_cli, "comparison", return_value=result),
            patch("builtins.print"),
        ):
            self.assertEqual(
                operator_cli.main(
                    SimpleNamespace(
                        command="compare", ci=True, old="a", new="b", earlier=None
                    )
                ),
                code,
            )
            rows = reader.call("compare", {"old": "a", "new": "b"})["items"]
            self.assertFalse(rows[0]["quiet"])
        return rows

    def test_loss_of_clean_page_and_crawl_and_browser(self):
        for area in ["imported", "crawled", "rendered"]:
            new = self.sample()
            new["coverage"][area].clear()
            if area == "imported":
                new["pages"] = []
            with self.subTest(scope=area):
                rows = self.check_comparison(new, 2)
                self.assertIn(area, [r.get("scope") for r in rows])

    def test_incompatible_earlier_policy(self):
        self.check_comparison(self.sample(), 2, dict(self.sample(), policy="other"))

    def test_browser_only_regression(self):
        new = self.sample()
        route = new["coverage"]["rendered"]["index.html"]
        route.update(
            exit=1, overflow=["mobile"], journey={"desktop": {"missing": ["a.html"]}}
        )
        row = self.check_comparison(new, 1)[1]
        self.assertEqual(row["checks"], ["lens", "links:desktop", "overflow:mobile"])
        self.assertTrue(observations.compare(new, new)["quiet"])

    def test_large_evidence_and_byte_pagination(self):
        report = self.sample()
        skipped = ["https://example.org/docs/" + str(i) for i in range(2500)]
        report["coverage"]["rendered"]["index.html"].update(
            path="evidence/before/lens",
            screens={},
            journey={
                "desktop": dict(
                    skipped=skipped, missing=[], focus="A", links=2500, unnamed=0
                )
            },
        )
        report["priority"] = [dict(id=i, file="界" * 800) for i in range(25)]
        with patch.object(reader.ops, "report", return_value=report):
            reply = reader.request(
                "tools/call", dict(name="evidence", arguments={"run": "a"})
            )
            browser = json.loads(reply["content"][0]["text"])["items"][0]["browser"]
            self.assertTrue(browser["summaryOnly"])
            self.assertEqual(browser["journey"]["desktop"]["skippedCount"], 2500)
            self.assertLess(len(json.dumps(reply)), 2048)
            ids = []
            offset = 0
            while offset is not None:
                result = reader.request(
                    "tools/call",
                    dict(name="findings", arguments=dict(run="a", offset=offset)),
                )
                self.assertLess(len(json.dumps(result)), 65536)
                page = json.loads(result["content"][0]["text"])
                ids.extend(x["id"] for x in page["items"])
                offset = page["nextOffset"]
            self.assertEqual(ids, list(range(25)))
