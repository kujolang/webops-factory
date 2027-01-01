import sys, tempfile, statistics, time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import observations as o

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    for i in range(24):
        (root / f"{i}.html").write_text(
            f'<html lang="en"><head><title>Docs {i}</title><meta name="description" content="Page {i}"></head><body><h1 id="top">Chapter</h1>'
            + "".join(f'<a href="0.html?q={j}#top">Home</a>' for j in range(80))
            + '<a href="missing.html">Moved</a></body></html>'
        )
    samples = []
    for i in range(6):
        start = time.perf_counter()
        report = o.analyze(root)
        samples.append(round((time.perf_counter() - start) * 1000, 2))
    print(samples, statistics.median(samples[1:]), o.digest(report))
