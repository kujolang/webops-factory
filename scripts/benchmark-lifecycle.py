import time, sys, statistics, http.client
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit(
        "Run from repository root: python3 scripts/benchmark-lifecycle.py CHECKOUT PACKET_DIRECTORY"
    )
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
import factory, packet

site = Path("examples/studio-site").resolve()


def preview():
    with factory.Server(site) as url:
        c = http.client.HTTPConnection(url.split("//")[1], timeout=3)
        try:
            c.request("GET", "/")
            r = c.getresponse()
            assert r.status == 200 and r.read() == (site / "index.html").read_bytes()
        finally:
            c.close()


def verify():
    return packet.verify_packet(Path(sys.argv[2]))["sha256"]


for f in [preview, verify]:
    samples = []
    for _ in range(8):
        t = time.perf_counter()
        out = f()
        samples.append(round((time.perf_counter() - t) * 1000, 3))
    print(f.__name__, samples, statistics.median(samples[1:]), out)
