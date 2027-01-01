"""Check a Studio packet locally and emit only shareable qualification metadata."""

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from siteops import read, sha
from packet import verify_packet

ROLES = (
    "metadata-auditor",
    "link-health-auditor",
    "accessibility-auditor",
    "site-qa-operator",
)


def validate(record):
    if (
        not isinstance(record, dict)
        or record.get("mode") != "live"
        or record.get("provider") != "codex"
    ):
        raise ValueError("Expected a live Codex receipt")
    if not re.fullmatch(r"\d{8}T\d{6}Z-[a-f0-9]{8}", record.get("id", "")):
        raise ValueError("Invalid live run ID")
    if (
        record.get("providerCalls") != 4
        or record.get("providerLimit") != 4
        or record.get("roles") != list(ROLES)
    ):
        raise ValueError("Incomplete Studio role execution")
    if (
        record.get("status") != "approval_required"
        or record.get("review") != "pass"
        or record.get("productionMutation") is not False
    ):
        raise ValueError("Expected an independently reviewed draft")
    if record.get("counts") != dict(before=5, after=0, repaired=5, pages=3):
        raise ValueError("Unexpected Studio outcome")
    for key in ("sha256", "binding", "patch", *ROLES):
        if not re.fullmatch("[a-f0-9]{64}", record.get(key, "")):
            raise ValueError("Missing live digest for " + key)


def summarize(root):
    result = verify_packet(root)
    state = read(root / "state.json")
    plan = read(root / "plan.json")
    if (
        plan["request"] != read(ROOT / "examples/studio.json")
        or plan["mode"] != "live"
        or state["mode"] != "live"
    ):
        raise ValueError("Expected the public Studio live mission")
    for f in read(root / "intake.json"):
        if sha(ROOT / "examples/studio-site" / f["path"]) != f["sha256"]:
            raise ValueError("Studio source drift")
    result.update(
        mode=state["mode"],
        counts=state["counts"],
        providerLimit=plan["providerLimit"],
        providerCalls=state["providerCalls"],
        productionMutation=plan["productionMutation"],
        seconds=state["durationSeconds"],
        roles=[],
    )
    for role in ROLES:
        key = "independent-review" if role == "site-qa-operator" else role
        file = root / "proposals" / (key + ".json")
        if not file.exists():
            break
        response = read(file)
        if (
            response["role"] != role
            or response["provider"] != "codex"
            or state["usage"][key] != response["usage"]
        ):
            raise ValueError("Provider receipt mismatch")
        result["roles"].append(role)
        result[role] = sha(file)
    if result["status"] == "blocked":
        result["lastStage"] = state["stages"][-1]["name"]
        return result
    review = read(root / "review.json")
    if read(root / "proposals/independent-review.json")["proposal"] != dict(
        verdict=review["verdict"], findings=review["findings"]
    ):
        raise ValueError("Independent review differs from the retained response")
    result.update(
        provider="codex",
        binding=review["binding"],
        review=review["verdict"],
        patch=sha(root / "patches/repairs.diff"),
    )
    validate(result)
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
