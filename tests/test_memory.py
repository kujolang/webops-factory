"""Regression checks for bounded observation working sets."""

import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from siteops import Tags


class ParserTests(unittest.TestCase):
    def test_audit_retains_targets_and_source_positions_without_layout_tree(self):
        text = (
            "<div><span>Layout</span></div>\r\n"
            * 5000
            + '<section id="target">\u2028</section>\n<title>One\r\nTwo</title>\n'
            '<img src="a"/> <a href="#target">Next</a>'
        )
        parsed = Tags(text, audit_only=True)
        self.assertEqual(
            [item["tag"] for item in parsed.tags], ["section", "title", "img", "a"]
        )
        self.assertEqual(parsed.ends, [dict(tag="title", start=text.index("</title>"))])
        for item in parsed.tags:
            self.assertTrue(text.startswith(item["raw"], item["start"]))

    def test_full_parser_keeps_non_audit_elements(self):
        text = "<head>\r\n</head>\n<div>hello</div>"
        parsed = Tags(text)
        self.assertEqual([t["tag"] for t in parsed.tags], ["head", "div"])
        self.assertEqual(
            [t["start"] for t in parsed.ends],
            [text.index("</head>"), text.index("</div>")],
        )
