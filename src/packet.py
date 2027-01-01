"""Immutable local packets. Checksums are integrity evidence only."""

from siteops import read, write, sha, fingerprint
from observations import digest
import stat


def inventory(root):
    files = {}
    total = 0
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected packet directory")
    for p in root.rglob("*"):
        info = p.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Unexpected entry")
        if p == root / "packet.json":
            continue
        total += info.st_size
        if total > 512_000_000 or len(files) >= 8192:
            raise ValueError("Packet exceeds local budget")
        files[p.relative_to(root).as_posix()] = list(fingerprint(p))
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


def verify_packet(root):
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
        for report in (
            ["report.json"] if status == "observed" else ["report.json", "after.json"]
        ):
            coverage = read(root / report)["coverage"]
            if "index.html" not in coverage["rendered"]:
                raise ValueError("Missing homepage")
            for route in coverage["rendered"].values():
                for size in ("mobile", "desktop"):
                    if (
                        files[route["path"] + "/screenshots/" + size + ".png"][0]
                        != route["screens"][size]
                    ):
                        raise ValueError("Screenshot drift")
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
            if review["binding"] != binding(files) or read(
                root / "after-findings.json"
            ):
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
            if status in ("accepted", "rejected"):
                decision = read(root / "decision.json")
                if (
                    decision["binding"] != review["binding"]
                    or decision["decision"] != status
                ):
                    raise ValueError("Decision drift")
    elif status not in ("blocked", "cancelled"):
        raise ValueError("Unknown packet outcome")
    if not required <= files.keys():
        raise ValueError("Incomplete packet")
    return dict(id=state["id"], status=status, sha256=sha(path), files=len(files))
