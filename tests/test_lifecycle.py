import http.client
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import factory, mission
from siteops import read, write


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
