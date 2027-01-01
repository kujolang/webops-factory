"""Check installed contracts and exercise the upstream offline entry points."""

from pathlib import Path
import json, subprocess, tempfile, hashlib

root = Path(__file__).resolve().parents[1]
deps = root / ".runtime/deps"
agents = deps / "kujo-agents/webops"
flows = deps / "kujo-workflows"
pins = json.loads((root / "sources.lock.json").read_text())["repositories"]
for name, item in pins.items():
    assert (
        subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=deps / name, text=True
        ).strip()
        == item["commit"]
    )
roles = {}
for role in json.loads((agents / "webops-catalog.json").read_text())["agents"]:
    name = role["slug"]
    roles[name] = {
        f: hashlib.sha256((agents / name / f).read_bytes()).hexdigest()
        for f in ["AGENT.md", "SKILL.md"]
    }
assert len(roles) == 28
statuses = {}
for path in sorted(flows.glob("webops-*")):
    name = path.name
    if name == "webops-dashboard":
        subprocess.run(
            [
                "python3",
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-p",
                "test_webops_dashboard.py",
            ],
            cwd=flows,
            check=True,
        )
        statuses[name] = "upstream unit tests, local read-only projection"
        continue
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(
            ["bash", "scripts/run.sh", "--fixture", "--out", tmp + "/packet"],
            cwd=path,
            check=True,
            capture_output=True,
            text=True,
        )
        assert json.loads(r.stdout)["verdict"] == "success"
        statuses[name] = "fixture passed, " + (
            "local adapter"
            if name
            in (
                "webops-site-bootstrap",
                "webops-weekly-site-health",
                "webops-finding-to-fix",
            )
            else "deferred live workflow"
        )
assert len(statuses) == 11
print(json.dumps(dict(roles=roles, workflows=statuses), indent=2))
