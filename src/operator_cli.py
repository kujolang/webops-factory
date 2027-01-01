"""Command handlers shared by the local operator and read-only projections."""

import sys, json, shutil, tempfile
from pathlib import Path
from datetime import datetime, timezone
from siteops import read, write, sha, plain
import factory as core
from mission import controller_hash, run_path, plan, load, lock, identify, execute
from packet import verify_packet, seal
from observations import compare


def checked_receipt(key):
    root = run_path(key)
    receipt = verify_packet(root)
    check_identity(key, receipt)
    return root, receipt


def check_identity(key, receipt):
    if receipt["id"] != key:
        raise ValueError("Run directory and packet identity differ")


def verified(key):
    return checked_receipt(key)[0]


def summary(key):
    root = run_path(key)
    if not (root / "packet.json").exists():
        state = load(root / "state.json")
        if (
            state.get("status") == "running"
            and state.get("id") == key
            and (root / "plan.json").is_file()
        ):
            return dict(state, packet=None)
    root, receipt = checked_receipt(key)
    state = read(root / "state.json")
    state["packet"] = receipt["sha256"]
    if (root / "review.json").exists():
        state["review"] = read(root / "review.json")
    if (root / "decision.json").exists():
        state["decision"] = read(root / "decision.json")
    return state


def history(site=None):
    return [
        a
        for a in core.recent_runs()
        if a.get("siteId") and (not site or site == a["siteId"])
    ]


def report(key):
    receipt, result = verify_packet(run_path(key), include_report=True)
    check_identity(key, receipt)
    if result is None:
        raise ValueError("Cannot compare incomplete evidence")
    return result


def comparison_input(key):
    # Release bulky markup, search rows and priority lists before opening the
    # next packet. Coverage and policy still participate in every comparison.
    source = report(key)
    result = {k: source[k] for k in ("siteId", "policy", "pages", "coverage")}
    for group in ("findings", "advisories"):
        result[group] = [
            dict(
                identity=f["identity"],
                occurrence=f["occurrence"],
                file=f["file"],
                kind=f["kind"],
                id=f["id"],
                acknowledged=f.get("acknowledged"),
            )
            for f in source[group]
        ]
    return result


def comparison(old, new, earlier=None):
    return compare(
        comparison_input(old),
        comparison_input(new),
        comparison_input(earlier) if earlier else None,
    )


def transition(key, action, actor, reason, expected, actor_type="human", provenance=None):
    if action not in ("pass", "revise", "accepted", "rejected"):
        raise ValueError("Unknown decision")
    if actor_type not in ("agent", "human"):
        raise ValueError("Identify a human or agent")
    if actor_type == "agent" and action in ("accepted", "rejected"):
        raise ValueError("Only a human owner may accept or reject")
    actor = plain(actor, 120)
    reason = plain(reason, 600)
    root = verified(key)
    state = read(root / "state.json")
    with lock(state["siteId"]):
        if sha(root / "packet.json") != expected:
            raise ValueError("Stale packet identity")
        plan_snapshot = read(root / "plan.json")
        if (
            plan_snapshot.get("controller") != controller_hash()
            or plan_snapshot["pins"] != sha(core.ROOT / "sources.lock.json")
            or plan_snapshot.get("runtime") != sha(core.ROOT / "package-lock.json")
        ):
            raise ValueError("Stale policy or toolchain")
        from siteops import intake

        with tempfile.TemporaryDirectory() as tmp:
            if intake(Path(plan_snapshot["source"]), Path(tmp) / "before") != read(
                root / "intake.json"
            ):
                raise ValueError("Original source drift")
        if state["mode"] == "fixture":
            raise ValueError("Fixture decisions are prohibited")
        if (root.parent.parent / "locks" / (key + ".next")).exists():
            raise ValueError("Already superseded")
        review = read(root / "review.json")
        if provenance is None:
            if actor_type == "agent" or review.get("reviewerType") == "agent":
                raise ValueError("Agent workflows require explicit provenance")
            provenance = "Direct human CLI attestation"
        provenance = plain(provenance, 600)
        recorded = datetime.now(timezone.utc).isoformat()
        if action in ("pass", "revise"):
            if state["status"] != "pending_review":
                raise ValueError("Expected pending review")
            if actor.casefold() == plan_snapshot.get("author", "").strip().casefold():
                raise ValueError("Require a separate reviewer")
            review.update(
                reviewer=actor,
                reviewerType=actor_type,
                recordedAt=recorded,
                provenance=provenance,
                reviewedPacket=expected,
                reason=reason,
                verdict=action,
                findings=[] if action == "pass" else [reason],
            )
            status = "approval_required" if action == "pass" else "revise"
        else:
            if state["status"] != "approval_required":
                raise ValueError("Expected independent pass")
            if actor.casefold() == review.get("reviewer", "").strip().casefold():
                raise ValueError("Owner must differ from reviewer")
            status = action
        destination = run_path(identify())
        with tempfile.TemporaryDirectory(dir=core.RUNS) as tmp:
            child = Path(tmp) / destination.name
            shutil.copytree(root, child)
            state.update(
                status=status, parent=key, id=child.name, parentDigest=expected
            )
            write(child / "state.json", state)
            write(child / "review.json", review)
            if action in ("accepted", "rejected"):
                write(
                    child / "decision.json",
                    dict(
                        binding=review["binding"],
                        decision=action,
                        actor=actor,
                        actorType=actor_type,
                        recordedAt=recorded,
                        provenance=provenance,
                        reviewedPacket=expected,
                        reason=reason,
                    ),
                )
            seal(child)
            result = verify_packet(child)
            child.rename(destination)
        write(root.parent.parent / "locks" / (key + ".next"), child.name)
        return result


def restart(key, values=None, actor=None):
    root = run_path(key)
    if not (root / "packet.json").exists():
        state = load(root / "state.json")
        with lock(state["siteId"]):
            # A killed process leaves a checkpoint but cannot retain its advisory lock.
            if (
                state["status"] != "running"
                or state["id"] != key
                or (root / "packet.json").exists()
            ):
                raise ValueError("Unverified checkpoint")
            p = load(root / "plan.json")
            if p["siteId"] != state["siteId"] or p["mode"] != state["mode"]:
                raise ValueError("Inconsistent checkpoint")
            state.update(status="cancelled", error="Interrupted before sealing")
            write(root / "state.json", state)
            seal(root)
    root = verified(key)
    state = read(root / "state.json")
    p = read(root / "plan.json")
    if p["siteId"] != state["siteId"] or p["mode"] != state["mode"]:
        raise ValueError("Plan changed")
    if p.get("controller") != controller_hash():
        raise ValueError("Controller changed. Start a fresh mission")
    if p["pins"] != sha(core.ROOT / "sources.lock.json") or p.get("runtime") != sha(
        core.ROOT / "package-lock.json"
    ):
        raise ValueError("Tool pins changed. Start a new plan")
    if values is not None:
        if (
            state["status"] not in ("rejected", "revise", "blocked", "pending_review")
            or state["revision"] >= 3
            or state["mode"] == "fixture"
            or p["excluded"]
        ):
            raise ValueError("Revision unavailable")
        p.update(
            mode="authored",
            permission="PROPOSE",
            providerLimit=0,
            author=plain(actor, 120),
        )
    else:
        if state["status"] not in ("cancelled", "blocked") or p["mode"] not in (
            "inspect",
            "fixture",
            "authored",
        ):
            raise ValueError("Resume needs an interrupted offline run")
        if (root / "values.json").exists():
            values = read(root / "values.json")
    search = read(root / "search.json") if (root / "search.json").exists() else None
    return execute(
        p,
        values,
        search,
        key,
        state["revision"] + int(bool(actor)),
        state["attempt"] + 1,
    )


def commands(sub):
    for name in ["plan", "inspect", "propose"]:
        s = sub.add_parser(name)
        s.add_argument("mission")
        s.add_argument("--source")
        s.add_argument("--search")
        if name == "plan":
            s.add_argument("--preview-live", action="store_true")
        if name == "propose":
            modes = s.add_mutually_exclusive_group(required=True)
            modes.add_argument("--values")
            modes.add_argument("--fixture", action="store_true")
            modes.add_argument("--live", action="store_true")
            s.add_argument("--author")
    for name in ["review", "revise", "resume", "cancel", "export", "status"]:
        s = sub.add_parser(name)
        s.add_argument("run")
        if name == "review":
            s.add_argument("action", choices=["pass", "revise", "accepted", "rejected"])
            s.add_argument("--digest", required=True)
            s.add_argument("--reason", required=True)
            s.add_argument("--actor-type", choices=["human", "agent"], default="human")
            s.add_argument("--provenance", help="Origin of the judgment, required for agent workflows")
        if name in ("review", "revise"):
            s.add_argument("--actor", required=True)
        if name == "revise":
            s.add_argument("--values", required=True)
        if name == "export":
            s.add_argument("destination")
            s.add_argument("--redact", action="store_true")
    s = sub.add_parser("compare")
    s.add_argument("old")
    s.add_argument("new")
    s.add_argument("--earlier")
    s.add_argument("--ci", action="store_true")
    sub.add_parser("history").add_argument("--site")
    sub.add_parser("verify-bundle").add_argument("directory")
    sub.add_parser("mcp")


def dispatch(a):
    name = a.command
    if name == "history":
        return history(a.site)
    if name == "status":
        return summary(a.run)
    if name == "compare":
        return comparison(a.old, a.new, a.earlier)
    if name == "verify-bundle":
        return verify_packet(Path(a.directory))
    if name in ("plan", "inspect", "propose"):
        mode = (
            "inspect"
            if name != "propose"
            else "live"
            if a.live
            else "fixture"
            if a.fixture
            else "authored"
        )
        p = plan(a.mission, a.source, mode)
        if name == "plan":
            if a.preview_live:
                from siteops import intake, audit

                p = plan(a.mission, a.source, "live")
                with tempfile.TemporaryDirectory() as tmp:
                    snap = Path(tmp) / "before"
                    manifest = intake(Path(p["source"]), snap)
                    p["outboundPreview"] = dict(
                        objective=p["objective"],
                        findings=audit(snap),
                        **core.site_context(snap, manifest),
                    )
                    p["reviewAlsoIncludes"] = (
                        "Generated edits, reasons and candidate diff"
                    )
            return p
        if mode == "authored":
            p["author"] = plain(a.author, 120)
        return execute(
            p,
            load(a.values) if mode == "authored" else None,
            load(a.search) if a.search else None,
        )
    if name == "review":
        return transition(
            a.run, a.action, a.actor, a.reason, a.digest, a.actor_type, a.provenance
        )
    if name == "revise":
        return restart(a.run, load(a.values), a.actor)
    if name == "resume":
        return restart(a.run)
    if name == "cancel":
        root = run_path(a.run)
        if (
            read(root / "state.json")["status"] != "running"
            or not (root / "plan.json").exists()
        ):
            raise ValueError("Not a running mission")
        write(core.RUNTIME / "locks" / (a.run + ".cancel"), "cancel")
        return dict(cancellationRequested=a.run)
    if name == "export":
        root, receipt = checked_receipt(a.run)
        dest = Path(a.destination).absolute()
        if dest.resolve().is_relative_to(core.RUNS.resolve()) or dest.exists():
            raise ValueError("Select a new folder outside runs")
        source = Path(read(root / "plan.json")["source"]).resolve()
        if dest.resolve().is_relative_to(source):
            raise ValueError("Do not export into the source tree")
        # Keep failed copies private and off the requested path until fully checked.
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / "bundle"
            if a.redact:
                staged.mkdir(mode=0o700)
                state = read(root / "state.json")
                write(
                    staged / "summary.json",
                    dict(
                        id=identify(),
                        status=state["status"],
                        counts=state["counts"],
                        omitted="All source, identifying fields, evidence and approvals",
                    ),
                )
                result = dict(redacted=True, sha256=sha(staged / "summary.json"))
            else:
                shutil.copytree(root, staged)
                result = verify_packet(staged)
                if result != receipt:
                    raise ValueError("Export differs from requested packet")
            if dest.exists():
                raise ValueError("Export destination already exists")
            staged.rename(dest)
            return result
    raise ValueError("Unknown operation")


def main(a):
    if a.command == "mcp":
        from reader import serve

        return serve()
    try:
        result = dispatch(a)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if a.command == "compare" and a.ci:
            if (
                result["lostCoverage"]
                or result["policyChanged"]
                or "unobserved" in result["changes"]
            ):
                return 2
            if (
                result["browserRegressions"]
                or {"new", "regressed"} & result["changes"].keys()
            ):
                return 1
        if a.command in ("inspect", "propose", "resume", "revise") and result.get(
            "status"
        ) in (
            "blocked",
            "cancelled",
        ):
            return 2
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(json.dumps(dict(error=str(e))), file=sys.stderr)
        return 2
