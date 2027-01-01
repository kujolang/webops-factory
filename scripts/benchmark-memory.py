"""Measure fresh-process controller RSS or sampled browser-tree RSS on test inputs."""

import json, resource, statistics, subprocess, sys, tempfile, time
from pathlib import Path


def controller_sample(checkout, mode):
    sys.path.insert(0, str(Path(checkout).resolve() / "src"))
    import observations

    with tempfile.TemporaryDirectory() as tmp:
        if mode == "reports":
            report, seconds = report_sample(Path(tmp))
        elif mode == "search":
            report, seconds = search_sample()
        elif mode == "crawl":
            report, seconds = crawl_sample(Path(tmp))
        else:
            report, seconds = static_sample(Path(tmp))
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(
            json.dumps(
                [
                    seconds,
                    rss / (1048576 if sys.platform == "darwin" else 1024),
                    observations.digest(report),
                ]
            )
        )


def report_sample(root):
    from siteops import write, sha
    import observations

    html = root / "index.html"
    with html.open("w") as page:
        page.write(
            '<html lang="en"><head><title>Guide</title><meta name="description" content="Index"></head><body><h1>Index</h1>'
        )
        for i in range(8000):
            page.write(f'<a href="missing-{i % 20}.html" title="Guía">Moved</a>\n')
        page.write("</body></html>")
    start = time.perf_counter()
    report = observations.analyze(root)
    observations.prioritize(report, None, "example")
    paths = [
        write(root / "before-findings.json", report["findings"]),
        write(root / "report.json", report),
    ]
    seconds = time.perf_counter() - start
    return [sha(path) for path in paths], seconds


def search_sample():
    import observations

    pages = [f"section/{i}.html" for i in range(480)]
    report = dict(
        pages=pages,
        findings=[
            dict(file=p, kind="title", severity="warning", repairable=True, id=p)
            for p in pages
        ],
        advisories=[],
    )
    rows = [
        dict(
            page="https://example.org/" + pages[i % 480],
            clicks=i % 5,
            date="2026-01-01",
        )
        for i in range(9000)
    ]
    search = dict(
        siteId="example",
        source="SearchBridge",
        synthetic=True,
        period=["2026-01-01"] * 2,
        dimensions=["page"],
        completeness="sample",
        property="https://example.org",
        rows=rows,
    )
    start = time.perf_counter()
    observations.prioritize(report, search, "example")
    return report, time.perf_counter() - start


def crawl_sample(root):
    # Isolate the controller's processing of a large synthetic SiteProbe receipt.
    # Stub external commands only inside the disposable worker.
    import mission

    folder = root / "evidence/before/siteprobe"
    folder.mkdir(parents=True)
    urls = [f"http://127.0.0.1:1234/{i}.html" for i in range(30)]
    with (folder / "pages.jsonl").open("w") as out:
        for url in urls:
            print(
                json.dumps(dict(status=200, final_url=url, text="x" * 300000)), file=out
            )
    graph = json.dumps(dict(candidates=[dict(url=url) for url in urls]))
    mission.check_routes = lambda *args, **kw: {}
    mission.core.command = lambda *args: subprocess.CompletedProcess([], 0, graph)
    report = dict(pages=[f"{i}.html" for i in range(30)])
    start = time.perf_counter()
    mission.observe(root, root, "before", report, set(), lambda: None)
    return report, time.perf_counter() - start


def static_sample(tmp):
    import observations

    for i in range(3):
        with (Path(tmp) / f"{i}.html").open("w") as page:
            page.write(
                f'<html lang="en"><head><title>Page {i}</title><meta name="description" content="D{i}"></head><body><h1 id="top">Title</h1>'
            )
            for _ in range(160):
                page.write('<div class="row"><span>Details</span></div>\n' * 100)
                page.write('<a href="0.html#top">Top</a>\n')
            page.write('<a href="missing.html">Moved</a></body></html>')
    start = time.perf_counter()
    report = observations.analyze(Path(tmp))
    seconds = time.perf_counter() - start
    return report, seconds


def browser_sample(checkout):
    import psutil

    peak = 0
    with subprocess.Popen(
        [sys.executable, "scripts/benchmark-routes.py", checkout],
        stdout=subprocess.PIPE,
        text=True,
    ) as child:
        root = psutil.Process(child.pid)
        while child.poll() is None:
            total = 0
            try:
                for proc in [root, *root.children(recursive=True)]:
                    try:
                        total += proc.memory_info().rss
                    except psutil.NoSuchProcess:
                        pass
            except psutil.NoSuchProcess:
                pass
            peak = max(peak, total)
            time.sleep(0.05)
        print(child.stdout.read(), end="")
        if child.returncode:
            raise SystemExit(child.returncode)
    print("Peak sampled tree RSS MiB", round(peak / 1048576, 1))


if __name__ == "__main__":
    _, checkout, mode = sys.argv
    if mode == "browser":
        browser_sample(checkout)
    elif mode in ("worker-static", "worker-crawl", "worker-reports", "worker-search"):
        controller_sample(checkout, mode[7:])
    elif mode in ("static", "crawl", "reports", "search"):
        samples = [
            json.loads(
                subprocess.check_output(
                    [sys.executable, __file__, checkout, "worker-" + mode]
                )
            )
            for _ in range(4)
        ]
        if len({s[2] for s in samples}) != 1:
            raise SystemExit("Reports differ")
        print(samples[0][2])
        for label, values in zip(["seconds", "MiB"], zip(*samples)):
            print(
                label,
                [round(x, 3) for x in values],
                "warm median",
                round(statistics.median(values[1:]), 3),
            )
    else:
        raise SystemExit(
            "Use CHECKOUT with static, crawl, reports, search or browser (optional psutil)"
        )
