"""Measure fresh-process controller RSS or sampled browser-tree RSS on test inputs."""

import json, resource, statistics, subprocess, sys, tempfile, time
from pathlib import Path


def static_sample(checkout):
    sys.path.insert(0, str(Path(checkout).resolve() / "src"))
    import observations

    with tempfile.TemporaryDirectory() as tmp:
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
    elif mode == "worker":
        static_sample(checkout)
    elif mode == "static":
        samples = [
            json.loads(
                subprocess.check_output([sys.executable, __file__, checkout, "worker"])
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
        raise SystemExit("Use CHECKOUT static or CHECKOUT browser (optional psutil)")
