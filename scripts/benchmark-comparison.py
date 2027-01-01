"""Measure three-way comparison of verified synthetic packets from fresh workers."""

import json, resource, statistics, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import factory, observations, operator_cli, packet
from siteops import write, sha

KEYS = [f"20261231T000000Z-{i:08x}" for i in range(3)]


def fixture(root, n):
    site = root / "before"
    site.mkdir(parents=True)
    page = site / "index.html"
    with page.open("w") as f:
        f.write(
            '<html lang="en"><head><title>Docs</title><meta name="description" content="Guide"></head><body><h1>Home</h1>'
        )
        for i in range(5000):
            f.write(f'<a href="missing-{(i + n) % 23}.html" title="Guide">Link</a>\n')
        f.write("</body></html>")
    report = observations.analyze(site)
    observations.prioritize(report, None, "sample")
    area = "evidence/before/lens"
    screens = {
        v: sha(write(root / area / "screenshots" / (v + ".png"), "synthetic"))
        for v in ("desktop", "mobile")
    }
    routes = {"index.html": dict(path=area, screens=screens, exit=0, overflow=[])}
    report.update(
        siteId="sample",
        policy={},
        coverage=dict(
            imported=report["pages"], crawled=report["pages"], rendered=routes
        ),
    )
    write(root / "report.json", report)
    write(root / "before-findings.json", report["findings"])
    write(
        root / "state.json",
        dict(
            siteId="sample",
            id=root.name,
            mode="inspect",
            status="observed",
            counts=dict(pages=1, before=len(report["findings"])),
        ),
    )
    write(
        root / "plan.json",
        dict(siteId="sample", mode="inspect", productionMutation=False, journeys=[]),
    )
    write(root / "intake.json", [dict(path="index.html", sha256=sha(page))])
    write(root / area / "lens-report.json", {})
    write(root / "evidence/before/siteprobe/pages.jsonl", "")
    write(root / "evidence/before/routes.json", routes)
    packet.seal(root)


if len(sys.argv) == 3:
    factory.RUNS = Path(sys.argv[2])
    start = time.perf_counter()
    result = operator_cli.comparison(KEYS[1], KEYS[2], KEYS[0])
    seconds = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(
        json.dumps(
            [
                seconds,
                rss / (1048576 if sys.platform == "darwin" else 1024),
                observations.digest(result),
            ]
        )
    )
else:
    with tempfile.TemporaryDirectory() as folder:
        for i, key in enumerate(KEYS):
            fixture(Path(folder) / key, i)
        samples = [
            json.loads(
                subprocess.check_output([sys.executable, __file__, sys.argv[1], folder])
            )
            for _ in range(4)
        ]
        if len({row[2] for row in samples}) != 1:
            raise SystemExit("Comparison results differ")
        print(samples[0][2])
        for label, values in zip(["seconds", "MiB"], zip(*samples)):
            print(
                label,
                [round(x, 3) for x in values],
                "warm median",
                round(statistics.median(values[1:]), 3),
            )
