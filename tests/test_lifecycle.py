import http.client
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import factory, mission
from siteops import write


class LifecycleTests(unittest.TestCase):
    def test_preview_joins_on_early_exit(self):
        preview = factory.Server(factory.ROOT / "examples/studio-site")
        with self.assertRaises(mission.Cancelled):
            with preview as origin:
                c = http.client.HTTPConnection(origin.split("//")[1], timeout=5)
                try:
                    c.request("GET", "/")
                    self.assertEqual(c.getresponse().status, 200)
                finally:
                    c.close()
                raise mission.Cancelled()
        self.assertFalse(preview.thread.is_alive())
        self.assertEqual(preview.server.fileno(), -1)

    def test_cancellation_between_tools(self):
        with tempfile.TemporaryDirectory() as d:

            def stop_after_crawl(args, cwd, log, *rest):
                write(Path(d) / "cancel", "cancel")
                return factory.subprocess.CompletedProcess(args, 0)

            def check():
                if (Path(d) / "cancel").exists():
                    raise mission.Cancelled()

            with (
                patch.object(factory, "command", side_effect=stop_after_crawl) as cmd,
                self.assertRaises(mission.Cancelled),
            ):
                factory.evidence(
                    Path(d), factory.ROOT / "examples/studio-site", "before", check
                )
            self.assertEqual(cmd.call_count, 1)


class OperatorTests(unittest.TestCase):
    def setUp(self):
        import operator_cli, packet
        from types import SimpleNamespace

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        runs = patch.object(factory, "RUNS", d / "runs")
        runs.start()
        self.addCleanup(runs.stop)
        self.key = mission.identify()
        self.root = mission.run_path(self.key)
        self.state = dict(
            id=self.key,
            siteId="site",
            status="blocked",
            counts={},
            providerCalls=0,
            costUSD=0,
        )
        write(self.root / "state.json", self.state)
        write(self.root / "plan.json", dict(source=str(d / "src")))
        packet.seal(self.root)
        self.args = SimpleNamespace(
            command="export", run=self.key, destination=d / "export", redact=False
        )
        self.ops = operator_cli

    def test_running_status_is_provisional_only(self):
        import reader

        (self.root / "packet.json").unlink()
        with self.assertRaises(OSError):
            self.ops.summary(self.key)
        write(self.root / "state.json", dict(self.state, status="running"))
        self.assertIsNone(self.ops.summary(self.key)["packet"])
        self.assertIsNone(reader.call("status", dict(run=self.key))["packet"])
        with self.assertRaises(OSError):
            self.ops.dispatch(self.args)

    def test_failed_export_is_retryable(self):
        from packet import verify_packet

        def interrupted(src, dest):
            write(dest / "state.json", self.state)
            raise OSError("Interrupted")

        with (
            patch.object(self.ops.shutil, "copytree", side_effect=interrupted),
            self.assertRaises(OSError),
        ):
            self.ops.dispatch(self.args)
        self.assertFalse(self.args.destination.exists())
        self.assertEqual(self.ops.dispatch(self.args), verify_packet(self.root))
        self.args.redact = True
        with self.assertRaises(ValueError):
            self.ops.dispatch(self.args)
        self.args.destination = self.args.destination.with_name("summary")
        self.assertTrue(self.ops.dispatch(self.args)["redacted"])
        self.assertEqual(
            [p.name for p in self.args.destination.iterdir()], ["summary.json"]
        )

    def test_renamed_run_cannot_claim_another_id(self):
        key = mission.identify()
        self.root.rename(mission.run_path(key))
        with self.assertRaisesRegex(ValueError, "identity"):
            self.ops.summary(key)


class ReportTests(unittest.TestCase):
    def test_route_evidence_must_agree_with_report(self):
        import packet

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            state = dict(siteId="example", counts={"after": 0})
            route = dict(
                path="evidence/after/lens",
                exit=0,
                overflow=[],
                screens={"mobile": "m", "desktop": "d"},
            )
            routes = {"index.html": route}
            pages = ["index.html"]
            report = dict(
                siteId="example",
                pages=pages,
                findings=[],
                coverage=dict(imported=pages, rendered=routes),
            )
            files = {
                f"evidence/after/lens/screenshots/{v}.png": [v[0], 1]
                for v in route["screens"]
            }
            write(folder / "after-findings.json", [])
            write(folder / "after.json", report)
            write(folder / "evidence/after/routes.json", routes)

            def check():
                return packet.verify_report(folder, files, state, set(pages), "after")

            self.assertEqual(check(), (set(pages), []))
            route["overflow"] = ["mobile"]
            write(folder / "evidence/after/routes.json", routes)
            with self.assertRaisesRegex(ValueError, "Rendered evidence"):
                check()
            write(folder / "after.json", report)
            with self.assertRaisesRegex(ValueError, "Failed candidate"):
                check()


@patch.dict("os.environ", WEBOPS_BROWSER_WORKERS="2")
class BrowserBatchTests(unittest.TestCase):
    def test_pair_overlaps_and_preserves_input_order(self):
        from threading import Barrier, Event

        paired = Barrier(2, timeout=5)
        second = Event()

        def inspect(name):
            if name != "last":
                paired.wait()
            if name == "first":
                self.assertTrue(second.wait(5))
            elif name == "second":
                second.set()
            return name.upper()

        names = ["first", "second", "last"]
        results = mission.browser_batch(names, inspect, lambda: None)
        self.assertEqual(list(results), names)
        self.assertEqual(list(results.values()), ["FIRST", "SECOND", "LAST"])

    def test_failure_joins_sibling_and_skips_remaining_routes(self):
        from threading import Barrier

        paired = Barrier(2, timeout=5)
        completed = []

        def inspect(name):
            if name == "later":
                self.fail("Dispatched beyond the failed pair")
            paired.wait()
            if name == "first":
                raise ValueError("Lens failed")
            completed.append(name)

        with self.assertRaisesRegex(ValueError, "Lens failed"):
            mission.browser_batch(["first", "second", "later"], inspect, lambda: None)
        self.assertEqual(completed, ["second"])

    def test_cancellation_stops_dispatch_inside_pair(self):
        started = []
        remaining = iter([True, False])

        def checkpoint():
            if not next(remaining):
                raise mission.Cancelled()

        with self.assertRaises(mission.Cancelled):
            mission.browser_batch(["first", "second"], started.append, checkpoint)
        self.assertEqual(started, ["first"])


class HistoryTests(unittest.TestCase):
    def test_fresh_bounded_history_skips_links_and_large_records(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(factory, "RUNS", Path(d) / "runs"),
        ):
            key = "20261231T000000Z-00000000"
            state = dict(id=key, title="Example", counts={}, status="running")
            path = factory.RUNS / key / "state.json"
            write(path, state)
            self.assertEqual(factory.recent_runs(), [state])
            state["status"] = "observed"
            write(path, state)
            self.assertEqual(factory.recent_runs(), [state])
            write(path, dict(state, title="a" * 65536))
            self.assertEqual(factory.recent_runs(), [])
            path.unlink()
            other = Path(d) / "other" / "state.json"
            write(other, state)
            path.symlink_to(other)
            self.assertEqual(factory.recent_runs(), [])
            path.unlink()
            path.parent.rmdir()
            path.parent.symlink_to(other.parent)
            self.assertEqual(factory.recent_runs(), [])
