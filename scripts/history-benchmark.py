"""Measure 200 retained states without touching the operator's history."""

import sys, statistics, tempfile, json, time, hashlib
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import factory
from siteops import write

with tempfile.TemporaryDirectory() as tmp:
    factory.RUNS = Path(tmp)
    for n in range(200):
        key = f"20260101T000000Z-{n:08x}"
        write(
            factory.RUNS / key / "state.json",
            dict(
                id=key,
                title="Benchmark",
                counts={"pages": 3},
                status="approval_required",
            ),
        )
    samples = []
    for _ in range(6):
        start = time.perf_counter()
        states = factory.recent_runs()
        samples.append(round((time.perf_counter() - start) * 1000, 3))
    assert len(states) == 200
    print(
        json.dumps(
            dict(
                cold=samples[0],
                ms=samples[1:],
                median=statistics.median(samples[1:]),
                digest=hashlib.sha256(json.dumps(states).encode()).hexdigest(),
            )
        )
    )
