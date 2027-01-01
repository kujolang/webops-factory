"""Regression checks for verified projections and paged comparison output."""

from pathlib import Path
import sys, tempfile, unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import factory, operator_cli, observations, packet, reader
from siteops import write, read


class VerifiedComparisonTests(unittest.TestCase):
    def test_one_report_read_per_request_and_fresh_verification(self):
        key = "20261231T000000Z-00000000"
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(factory, "RUNS", Path(tmp)),
        ):
            root = Path(tmp).resolve() / key
            lens = root / "evidence/before/lens"
            write(lens / "lens-report.json", {})
            write(root / "evidence/before/siteprobe/pages.jsonl", "")
            page = write(root / "before/index.html", "<title>Example</title>")
            write(
                root / "intake.json", [dict(path="index.html", sha256=packet.sha(page))]
            )
            write(
                root / "state.json",
                dict(
                    id=key,
                    status="observed",
                    siteId="s",
                    mode="inspect",
                    counts=dict(before=0, pages=1),
                ),
            )
            write(
                root / "plan.json",
                dict(siteId="s", mode="inspect", productionMutation=False, journeys=[]),
            )
            screens = {
                size: packet.sha(write(lens / "screenshots" / (size + ".png"), size))
                for size in ["mobile", "desktop"]
            }
            rendered = {
                "index.html": dict(path="evidence/before/lens", screens=screens)
            }
            write(root / "evidence/before/routes.json", rendered)
            write(root / "before-findings.json", [])
            data = dict(
                siteId="s",
                pages=["index.html"],
                coverage=dict(imported=["index.html"], rendered=rendered),
                findings=[],
            )
            path = write(root / "report.json", data)
            packet.seal(root)
            with (
                patch.object(packet, "read", wraps=read) as checked,
                patch.object(
                    operator_cli,
                    "read",
                    side_effect=AssertionError("Reopened evidence"),
                ),
            ):
                self.assertEqual(operator_cli.report(key), data)
                self.assertEqual(
                    sum(c.args[0] == path for c in checked.call_args_list), 1
                )
            write(path, dict(data, findings=[{}]))
            with self.assertRaisesRegex(ValueError, "Packet drift"):
                operator_cli.report(key)
            packet.seal(root)
            with self.assertRaisesRegex(ValueError, "Finding count"):
                operator_cli.report(key)

    def test_three_way_comparison_keeps_acknowledgments_and_recurrence(self):
        def item(i):
            return dict(
                identity=str(i),
                occurrence=1,
                file="index.html",
                kind="title",
                id=str(i),
                tag={"raw": "details"},
            )

        def sample(items):
            return dict(
                siteId="s",
                policy="p",
                pages=["index.html"],
                findings=items,
                advisories=[item(4)],
                coverage={},
            )

        reports = [
            sample([dict(item(1), acknowledged=True), item(2)]),
            sample([item(1), item(3)]),
            sample([item(3)]),
        ]
        with patch.object(operator_cli, "report", side_effect=reports):
            self.assertEqual(
                operator_cli.comparison("a", "b", "c"), observations.compare(*reports)
            )
