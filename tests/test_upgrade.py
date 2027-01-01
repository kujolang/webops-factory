import unittest, sys, tempfile, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import mission, observations, packet, siteops
from siteops import write, read, apply, audit


class Upgrade(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.page = self.root / "index.html"
        self.page.write_bytes(
            b'\xef\xbb\xbf<head>\r\n<title>T</title><meta name="description" content="D"></head>\r\n<img data-text=\'quoted alt="a"\' src="x">'
        )

    def test_edit_bytes(self):
        before = self.page.read_bytes()
        f = audit(self.root)
        apply(self.root, f, [dict(findingId=f[0]["id"], value="Crème", reason="Owner")])
        self.assertEqual(self.page.read_bytes(), before[:-1] + ' alt="Crème">'.encode())

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            siteops.replace_attribute('<a href="x" href="y">', "href", "z")

    def test_occurrences(self):
        self.page.write_text('<a href="a">A</a>' * 2)

        def scan():
            return dict(observations.analyze(self.root), siteId="demo", policy="a")

        a = scan()
        self.page.write_text("\n" + self.page.read_text())
        b = scan()
        self.assertTrue(observations.compare(a, b)["quiet"])
        self.assertEqual(
            [f["occurrence"] for f in b["findings"] if f["kind"] == "broken_link"],
            [1, 2],
        )
        self.page.unlink()
        c = scan()
        self.assertIn("unobserved", observations.compare(a, c)["changes"])
        self.assertIn("regressed", observations.compare(c, b, a)["changes"])
        with self.assertRaises(ValueError):
            observations.compare(a, dict(b, siteId="another"))

    def test_plan(self):
        p = mission.plan("Review docs", self.root)
        self.assertEqual(p["permission"], "OBSERVE")
        profile = self.root / "profile.json"
        write(profile, p["request"])
        self.assertEqual(mission.plan(profile), p)
        write(profile, dict(p["request"], permission="ACT"))
        with self.assertRaises(ValueError):
            mission.plan(profile)

    def test_diagnostic(self):
        write(self.root / "state.json", dict(id="demo", status="blocked"))
        write(self.root / "plan.json", {})
        packet.seal(self.root)
        self.assertEqual(packet.verify_packet(self.root)["status"], "blocked")
        self.page.unlink()
        with self.assertRaises(ValueError):
            packet.verify_packet(self.root)


class Limits(unittest.TestCase):
    def test_command_limits(self):
        from process import bounded

        with self.assertRaises(ValueError):
            bounded([sys.executable, "-c", 'print("a"*256)'], cap=50)
        with self.assertRaises(TimeoutError):
            bounded([sys.executable, "-c", "import time;time.sleep(2)"], timeout=0.1)

    def test_owner_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "snapshot"
            manifest = siteops.intake(mission.core.ROOT / "examples/docs", site)
            values = read(mission.core.ROOT / "examples/owner.json")
            self.assertEqual(observations.digest(manifest), values["snapshot"])
            apply(site, audit(site), values["edits"])
            self.assertEqual(audit(site), [])

    def test_search(self):
        r = observations.analyze(mission.core.ROOT / "examples/docs")
        s = read(mission.core.ROOT / "examples/search.json")
        observations.prioritize(r, s, "field-guide")
        self.assertEqual(r["priority"][0]["kind"], "image_alt")
        self.assertEqual(r["priority"][0]["clicks"], 12)
        self.assertEqual(len(r["search"]["ambiguous"]), 1)
        self.assertEqual(len(r["search"]["unmatched"]), 1)
        with self.assertRaises(ValueError):
            observations.prioritize(r, s, "wrong")
