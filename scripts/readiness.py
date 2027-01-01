"""Verify the checked-in evidence index. Default exit status gates full release."""

import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    def unique(pairs):
        obj = dict(pairs)
        if len(pairs) != len(obj):
            raise ValueError("Duplicate JSON key in " + name)
        return obj

    return json.loads((ROOT / name).read_text(), object_pairs_hook=unique)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_id():
    files = [
        f
        for p in (
            "src/*.py",
            "scripts/*.py",
            "scripts/*.mjs",
            "scripts/*.sh",
            "web/*.html",
            "examples/**/*",
            "skills/**/*",
            "config/*",
            ".github/workflows/*",
            "*.json",
        )
        for f in ROOT.glob(p)
        if f.is_file()
    ]
    return hashlib.sha256(
        json.dumps(
            {str(f.relative_to(ROOT)): checksum(f) for f in sorted(files)},
            sort_keys=True,
        ).encode()
    ).hexdigest()


def check(ledger):
    criteria = read("config/acceptance.json")["criteria"]
    if set(criteria) != {f"W{i:02}" for i in range(1, 19)} or set(criteria) != set(
        ledger["results"]
    ):
        raise ValueError("Missing or unexpected criterion")
    if ledger["schema"] != 1 or ledger["build"] != build_id():
        raise ValueError("Stale implementation evidence")
    totals = dict(passed=0, blocked=0, failed=0, untested=0)
    for key, row in ledger["results"].items():
        if row["expected"] != criteria[key] or not all(
            row.get(f)
            for f in (
                "command",
                "fixture",
                "owner",
                "result",
                "evidence",
                "platform",
                "revision",
                "limitation",
                "next",
            )
        ):
            raise ValueError("Incomplete " + key)
        totals[row["status"]] += 1
        for name, expected in row["evidence"].items():
            if checksum(ROOT / name) != expected:
                raise ValueError("Changed evidence " + key + " " + name)
    proofs = read("docs/qualification-runs.json")
    for k in ["owner", "studio"]:
        if proofs[k]["status"] != "pending_review" or proofs[k]["counts"]["after"] != 0:
            raise ValueError("Candidate quality check failed")
    if (
        proofs["blocked"]["status"] != "blocked"
        or proofs["resume"]["status"] != "observed"
    ):
        raise ValueError("Invalid recovery data")
    before = read("docs/baseline.json")["samples"]
    after = read("docs/optimized.json")["samples"]
    if (
        any(before[k]["digest"] != after[k]["digest"] for k in before)
        or after["navigation"]["median"] > before["navigation"]["median"] * 0.8
    ):
        raise ValueError("Benchmark evidence drift")
    if ledger["results"]["W11"]["status"] == "passed" and not proofs.get(
        "authorizedLive"
    ):
        raise ValueError("Missing fresh live receipt")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--validate-index",
        action="store_true",
        help="Only validate evidence integrity. Does not authorize release.",
    )
    args = parser.parse_args()
    try:
        totals = check(read("docs/acceptance.json"))
    except (OSError, ValueError, TypeError, KeyError) as error:
        sys.exit(str(error))
    ready = totals["passed"] == 18
    print(json.dumps(dict(**totals, ready=ready)))
    sys.exit(0 if ready or args.validate_index else 1)
