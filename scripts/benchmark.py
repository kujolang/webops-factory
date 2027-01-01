"""Run against any checkout with python3 scripts/benchmark.py CHECKOUT."""

import sys, json, time, statistics, resource, tempfile, hashlib, platform
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import siteops

report = {
    "host": platform.platform(),
    "python": platform.python_version(),
    "samples": {},
}
for name, n, links in [
    ("empty", 1, 0),
    ("deep", 35, 2),
    ("navigation", 24, 80),
    ("limit", 119, 40),
    ("one-change", 35, 2),
]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i in range(n):
            target = "missing" if i == 3 and name == "one-change" else "0"
            page = (
                '<head><title>Docs</title><meta name="description" content="Docs"></head>'
                + "".join(
                    f'<a href="{target}.html?q={j}">Docs</a>' for j in range(links)
                )
            )
            (root / f"{i}.html").write_text(page)
        samples = []
        for _ in range(6):
            start = time.perf_counter()
            result = siteops.audit(root)
            samples.append(round((time.perf_counter() - start) * 1000, 3))
        report["samples"][name] = dict(
            cold=samples[0],
            ms=samples[1:],
            median=statistics.median(samples[1:]),
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            bytes=sum(f.stat().st_size for f in root.iterdir()),
            digest=hashlib.sha256(json.dumps(result).encode()).hexdigest(),
        )
print(json.dumps(report, indent=2))
