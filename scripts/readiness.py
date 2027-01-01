"""Verify the checked-in evidence index. Default exit status gates full release."""

import argparse, hashlib, json, re, sys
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


def check_outcomes(proofs, live_required):
    """Require distinct receipts for each exercised scenario, even after reindexing."""
    seen = set()
    for case in (
        "archive",
        "search",
        "weekly",
        "depth",
        "resume",
        "blocked",
        "studio",
        "owner",
    ):
        result = proofs[case]
        expected = "observed"
        if case == "blocked":
            expected = "blocked"
            if not result["error"]:
                raise ValueError("Missing diagnostic reason")
        elif case in ("owner", "studio"):
            expected = "pending_review"
            count = 3 if case == "owner" else 5
            if result["counts"] != dict(before=count, after=0, repaired=count, pages=3):
                raise ValueError("Candidate quality check failed")
        if (
            result["status"] != expected
            or result["id"] in seen
            or not re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{8}", result["id"])
            or not re.fullmatch(r"[0-9a-f]{64}", result["sha256"])
            or type(result["files"]) is not int
            or result["files"] < 1
        ):
            raise ValueError("Invalid receipt for " + case)
        seen.add(result["id"])
    if not proofs["decisionSimulation"] or not proofs["recovery"]:
        raise ValueError("Missing decision or recovery evidence")
    if live_required:
        from live_receipt import validate

        record = proofs.get("authorizedLive")
        validate(record)
        floor = record["floor"]
        if (
            record["id"] in seen
            or floor["sourceRun"] != record["id"]
            or floor["ok"] is not True
            or floor["repairs"] != record["counts"]["repaired"]
            or floor["pageErrors"]
            or floor["mobileOverflow"] is not False
            or floor["desktopImagesLoaded"] is not True
        ):
            raise ValueError("Floor evidence does not confirm the live candidate")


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
        if (
            not {"docs/qualification-runs.json", "docs/QUALIFICATION.md"}
            <= row["evidence"].keys()
        ):
            raise ValueError("Missing required evidence for " + key)
        for name, expected in row["evidence"].items():
            if checksum(ROOT / name) != expected:
                raise ValueError("Changed evidence " + key + " " + name)
    proofs = read("docs/qualification-runs.json")
    check_outcomes(proofs, ledger["results"]["W11"]["status"] == "passed")
    before = read("docs/baseline.json")["samples"]
    after = read("docs/optimized.json")["samples"]
    if (
        any(before[k]["digest"] != after[k]["digest"] for k in before)
        or after["navigation"]["median"] > before["navigation"]["median"] * 0.8
    ):
        raise ValueError("Benchmark evidence drift")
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
