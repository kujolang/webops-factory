"""Measure MCP pagination only, using a precomputed synthetic comparison."""

import sys, time, statistics, tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "src"))
import reader, observations

data = dict(
    policyChanged=False,
    quiet=False,
    lostCoverage={},
    browserRegressions=[],
    changes={
        "persistent": [
            dict(id=str(i), file="index.html", kind="title", identity=str(i))
            for i in range(50000)
        ]
    },
)
reader.ops.comparison = lambda *args: data


def call():
    return reader.call("compare", dict(old="a", new="b", offset=49980))


samples = []
for _ in range(6):
    start = time.perf_counter()
    result = call()
    samples.append(round((time.perf_counter() - start) * 1000, 3))
tracemalloc.start()
assert result == call()
print(
    samples,
    statistics.median(samples[1:]),
    tracemalloc.get_traced_memory()[1],
    observations.digest(result),
)
