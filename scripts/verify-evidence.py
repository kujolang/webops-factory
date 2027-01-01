"""Cross-check a local qualification against retained packets and the stdio tools."""

from pathlib import Path
import json, subprocess, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from packet import verify_packet
from siteops import read

records = read(root / ".runtime/qualification.json")
skill = (root / "skills/webops/SKILL.md").read_text()
for cmd in ["plan", "inspect", "status", "compare", "propose", "history"]:
    assert cmd in skill
    subprocess.run(
        [sys.executable, "src/factory.py", cmd, "--help"],
        cwd=root,
        check=True,
        stdout=subprocess.DEVNULL,
    )
for case, r in records.items():
    if not isinstance(r, dict):
        continue
    folder = root / ".runtime/runs" / r["id"]
    receipt = verify_packet(folder)
    assert all(receipt[k] == r[k] for k in receipt)
    state = read(folder / "state.json")
    assert state["providerCalls"] == 0
    request = dict(
        jsonrpc="2.0",
        id=1,
        method="tools/call",
        params=dict(name="status", arguments=dict(run=r["id"])),
    )
    raw = subprocess.run(
        [sys.executable, "src/factory.py", "mcp"],
        input=json.dumps(request) + "\n",
        text=True,
        capture_output=True,
        cwd=root,
        check=True,
    )
    summary = json.loads(json.loads(raw.stdout)["result"]["content"][0]["text"])
    assert all(
        summary[k] == state[k]
        for k in ("siteId", "status", "counts", "providerCalls", "costUSD")
    )
    assert summary["packet"] == r["sha256"]
    if case == "studio":
        assignments = read(folder / "handoff.json")["assignments"]
        for role in (
            "metadata-auditor",
            "link-health-auditor",
            "accessibility-auditor",
        ):
            answers = read(folder / "proposals" / (role + ".json"))
            assert answers["provider"] == "fixture"
            assert {a["findingId"] for a in assignments if a["owner"] == role} == {
                e["findingId"] for e in answers["proposal"]["edits"]
            }
    print(case, r["id"], r["status"])
