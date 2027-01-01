"""Run from the installed repository root with a source checkout as argument."""

import sys, time, statistics, tempfile, json, re
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import factory, mission

root = Path.cwd()
factory.ROOT = root
factory.DEPS = root / ".runtime/deps"
factory.KUJO = factory.DEPS / "kujo/target/release/kujo"
samples = []
fingerprints = set()
targets = {"index.html", "about.html", "services.html"}
for i in range(4):
    with tempfile.TemporaryDirectory() as d:
        report = {"pages": sorted(targets)}
        start = time.monotonic()
        mission.observe(
            Path(d),
            root / "examples/studio-site",
            "before",
            report,
            targets,
            lambda: None,
        )
        samples.append(round(time.monotonic() - start, 3))
        # Graph IDs are derived from the ephemeral preview origin.
        for candidate in report["graph"]["candidates"]:
            del candidate["node_id"]
        normalized = re.sub(
            r"127\.0\.0\.1:\d+", "127.0.0.1:PORT", json.dumps(report, sort_keys=True)
        )
        fingerprints.add(mission.digest(normalized))
        print(samples[-1], mission.digest(normalized), flush=True)
if len(fingerprints) != 1:
    raise SystemExit("Inconsistent evidence across samples")
print("Warm median seconds", statistics.median(samples[1:]))
