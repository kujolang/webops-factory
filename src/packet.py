"""Immutable local packets. Checksums are integrity evidence only."""

from siteops import read, write, sha, fingerprint, plain
from observations import digest
import os, stat, re
from datetime import datetime


def inventory(root):
    files = {}
    total = 0
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected packet directory")
    # A single traversal. Fail on unreadable subtrees instead of losing evidence.
    pending = [(root, "")]
    while pending:
        directory, prefix = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                name = prefix + entry.name
                if entry.is_dir(follow_symlinks=False):
                    pending.append((entry.path, name + "/"))
                    continue
                info = entry.stat(follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError("Unexpected entry")
                if name == "packet.json":
                    continue
                total += info.st_size
                if total > 512_000_000 or len(files) >= 8192:
                    raise ValueError("Packet exceeds local budget")
                files[name] = list(fingerprint(entry.path))
    return files


def seal(root):
    files = inventory(root)
    state = read(root / "state.json")
    write(
        root / "packet.json",
        dict(schema="webops.packet/v2", status=state["status"], files=files),
    )
    return sha(root / "packet.json")


def binding(files):
    return digest(
        {
            k: v
            for k, v in files.items()
            if k.startswith(
                (
                    "before/",
                    "candidate/",
                    "evidence/",
                    "patches/",
                    "requests/",
                    "proposals/",
                )
            )
            or k
            in (
                "plan.json",
                "report.json",
                "after.json",
                "intake.json",
                "before-findings.json",
                "after-findings.json",
            )
        }
    )


def verify_report(root, files, state, pages, phase, *, include_report=False):
    report = read(root / ("report.json" if phase == "before" else "after.json"))
    coverage = report["coverage"]
    findings = read(root / (phase + "-findings.json"))
    if (
        report["siteId"] != state["siteId"]
        or set(report["pages"]) != pages
        or coverage["imported"] != report["pages"]
    ):
        raise ValueError("Report scope drift")
    if findings != report["findings"] or state["counts"][phase] != len(findings):
        raise ValueError("Finding count or report drift")
    rendered = coverage["rendered"]
    if set(rendered) - pages or rendered != read(
        root / "evidence" / phase / "routes.json"
    ):
        raise ValueError("Rendered evidence drift")
    for name, route in rendered.items():
        if phase == "after" and (
            route["exit"]
            or route["overflow"]
            or any(v["missing"] for v in route.get("journey", {}).values())
        ):
            raise ValueError("Failed candidate route: " + name)
        if not route["path"].startswith("evidence/" + phase + "/"):
            raise ValueError("Wrong evidence phase")
        for size in ("mobile", "desktop"):
            if (
                files[route["path"] + "/screenshots/" + size + ".png"][0]
                != route["screens"][size]
            ):
                raise ValueError("Screenshot drift")
    return set(rendered), report if include_report else findings


def verify_origin(entry):
    plain(entry.get("provenance"), 600)
    plain(entry.get("reason"), 600)
    if not re.fullmatch("[a-f0-9]{64}", plain(entry.get("reviewedPacket"), 64)):
        raise ValueError("Invalid reviewed packet")
    if datetime.fromisoformat(plain(entry.get("recordedAt"), 64)).tzinfo is None:
        raise ValueError("Missing decision time zone")


def verify_attribution(review, decision, plan, state):
    """Keep historical packets readable and validate the new typed attestations."""
    reviewer = review.get("reviewer", "")
    if any(k in review for k in ("reviewerType", "provenance", "reviewedPacket")):
        reviewer = plain(reviewer, 120)
        verify_origin(review)
        if (review.get("reviewerType") not in ("human", "agent")
                or reviewer.casefold() == plan.get("author", "").strip().casefold()
                or review["verdict"] not in ("pass", "revise")):
            raise ValueError("Invalid independent reviewer")
        if decision is None and review["reviewedPacket"] != state.get("parentDigest"):
            raise ValueError("Reviewer packet mismatch")
        if decision is not None and decision.get("actorType") != "human":
            raise ValueError("Human owner decision required")
    if decision is not None and any(
        k in decision for k in ("actorType", "provenance", "reviewedPacket")
    ):
        actor = plain(decision.get("actor"), 120)
        verify_origin(decision)
        if (decision.get("actorType") != "human"
                or actor.casefold() == reviewer.strip().casefold()
                or decision["reviewedPacket"] != state.get("parentDigest")):
            raise ValueError("Invalid owner decision")


def verify_packet(root, *, include_report=False):
    """Optionally return the same report checked against this packet's evidence."""
    report = None
    files = inventory(root)
    path = root / "packet.json"
    if path.stat().st_size > 4_000_000:
        raise ValueError("Manifest too large")
    manifest = read(path)
    state = read(root / "state.json")
    status = state["status"]
    if manifest != dict(schema="webops.packet/v2", status=status, files=files):
        raise ValueError("Packet drift")
    required = {"state.json", "plan.json"}
    if status in (
        "observed",
        "pending_review",
        "approval_required",
        "accepted",
        "rejected",
        "revise",
    ):
        required.update(
            [
                "report.json",
                "intake.json",
                "before-findings.json",
                "evidence/before/siteprobe/pages.jsonl",
                "evidence/before/lens/lens-report.json",
            ]
        )
        manifest_files = read(root / "intake.json")
        expected = {f["path"] for f in manifest_files}
        if not expected or len(expected) != len(manifest_files):
            raise ValueError("Invalid source inventory")
        for area in ["before"] if status == "observed" else ["before", "candidate"]:
            if {
                k.split("/", 1)[1] for k in files if k.startswith(area + "/")
            } != expected:
                raise ValueError("Unexpected tree membership")
        plan = read(root / "plan.json")
        if (
            plan["siteId"] != state["siteId"]
            or plan["mode"] != state["mode"]
            or plan["productionMutation"] is not False
        ):
            raise ValueError("Outcome does not match mission")
        pages = {p for p in expected if p.endswith(".html")}
        if state["counts"]["pages"] != len(pages):
            raise ValueError("Page count drift")
        before, payload = verify_report(
            root, files, state, pages, "before", include_report=include_report
        )
        if include_report:
            report = payload
            findings = report["findings"]
        else:
            findings = payload
        if not {"index.html", *plan["journeys"]} <= before:
            raise ValueError("Missing required journey")
        if status != "observed":
            after, remaining = verify_report(root, files, state, pages, "after")
            edits = read(root / "patches/edits.json")
            if sorted(f["id"] for f in findings) != sorted(
                e["findingId"] for e in edits
            ):
                raise ValueError("Edit inventory differs from findings")
            changed = {
                p for p in expected if files["before/" + p] != files["candidate/" + p]
            }
            if changed != {f["file"] for f in findings} or not changed <= after:
                raise ValueError("Changed pages differ from reviewed scope")
            if before != after:
                raise ValueError("Different before and after routes")
            counts = state["counts"]
            if counts["after"] != 0 or counts["repaired"] != counts["before"]:
                raise ValueError("Repair count drift")
        for f in manifest_files:
            if files["before/" + f["path"]][0] != f["sha256"]:
                raise ValueError("Source drift")
            if status != "observed":
                required.add("candidate/" + f["path"])
        if status != "observed":
            required.update(
                [
                    "after.json",
                    "after-findings.json",
                    "patches/edits.json",
                    "patches/repairs.diff",
                    "evidence/after/lens/lens-report.json",
                    "review.json",
                ]
            )
            review = read(root / "review.json")
            if review["binding"] != binding(files) or remaining:
                raise ValueError("Review drift")
            if (
                status == "pending_review"
                and review["verdict"] != "incomplete"
                or status == "revise"
                and review["verdict"] != "revise"
            ):
                raise ValueError("Inconsistent verdict")
            if status in ("accepted", "rejected", "approval_required") and (
                review["verdict"] != "pass"
                or review["findings"]
                or state["mode"] == "fixture"
            ):
                raise ValueError("Missing independent review")
            decision = None
            if status in ("accepted", "rejected"):
                decision = read(root / "decision.json")
                if (
                    decision["binding"] != review["binding"]
                    or decision["decision"] != status
                ):
                    raise ValueError("Decision drift")
            verify_attribution(review, decision, plan, state)
    elif status not in ("blocked", "cancelled"):
        raise ValueError("Unknown packet outcome")
    if not required <= files.keys():
        raise ValueError("Incomplete packet")
    receipt = dict(id=state["id"], status=status, sha256=sha(path), files=len(files))
    return (receipt, report) if include_report else receipt
