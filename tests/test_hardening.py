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
