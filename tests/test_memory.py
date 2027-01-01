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


class ObservationTests(unittest.TestCase):
    def test_single_worker_keeps_order_and_stops_on_failure(self):
        from unittest.mock import patch
        import mission

        events = []

        def inspect(name):
            events.append(name)
            if name == "second":
                raise ValueError("Stopped")
            return name

        with (
            patch.dict("os.environ", WEBOPS_BROWSER_WORKERS="1"),
            patch.object(
                mission,
                "ThreadPoolExecutor",
                side_effect=AssertionError("Parallel execution"),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "Stopped"):
                mission.browser_batch(
                    ["first", "second", "last"],
                    inspect,
                    lambda: events.append("checkpoint"),
                )
        self.assertEqual(events, ["checkpoint", "first", "checkpoint", "second"])

    def test_worker_limit_is_bounded(self):
        from unittest.mock import patch
        import mission

        with patch.dict("os.environ", WEBOPS_BROWSER_WORKERS="3"):
            with self.assertRaisesRegex(ValueError, "WEBOPS_BROWSER_WORKERS"):
                mission.browser_batch(["first"], self.fail, self.fail)

    def test_crawl_stream_checks_every_record(self):
        import mission

        rows = [
            '{"status":200,"final_url":"http://localhost/fr/","text":"a\u2028b"}\n',
            '{"status":404,"final_url":"http://localhost/not-found"}\n',
        ]
        self.assertEqual(mission.crawled_routes(iter(rows)), {"fr/index.html"})
        with self.assertRaises(ValueError):
            mission.crawled_routes(iter(rows + ["{"]))
