"""Command handlers shared by the local operator and read-only projections."""

import sys, json, argparse, shutil
from pathlib import Path
from siteops import read, write, sha, plain
import factory as core
from mission import run_path, plan, load, lock, identify, execute
from packet import verify_packet, seal
from observations import compare


def verified(key):
    root = run_path(key)
    verify_packet(root)
    return root


def summary(key):
    root = verified(key)
    state = read(root / "state.json")
    state["packet"] = sha(root / "packet.json")
    if (root / "review.json").exists():
        state["review"] = read(root / "review.json")
    return state


def history(site=None):
    return [
        a
        for a in core.recent_runs()
        if a.get("siteId") and (not site or site == a["siteId"])
    ]


def report(key):
    root = verified(key)
    if read(root / "state.json")["status"] in ("blocked", "cancelled"):
        raise ValueError("Cannot compare incomplete evidence")
    return read(root / "report.json")


def comparison(old, new, earlier=None):
    return compare(report(old), report(new), report(earlier) if earlier else None)


def transition(key, action, actor, reason, expected):
    root = verified(key)
    state = read(root / "state.json")
    with lock(state["siteId"]):
        if sha(root / "packet.json") != expected:
            raise ValueError("Stale packet identity")
        if state["mode"] == "fixture":
            raise ValueError("Fixture decisions are prohibited")
        if (root.parent.parent / "locks" / (key + ".next")).exists():
            raise ValueError("Already superseded")
        review = read(root / "review.json")
        if action in ("pass", "revise"):
            if state["status"] != "pending_review":
                raise ValueError("Expected pending review")
            if actor == read(root / "plan.json").get("author"):
                raise ValueError("Require a separate reviewer")
            review.update(
                reviewer=plain(actor, 120),
                reason=plain(reason, 600),
                verdict=action,
                findings=[] if action == "pass" else [reason],
            )
            status = "approval_required" if action == "pass" else "revise"
        else:
            if state["status"] != "approval_required":
                raise ValueError("Expected independent pass")
            status = action
        child = run_path(identify())
        shutil.copytree(root, child)
        state.update(status=status, parent=key, id=child.name, parentDigest=expected)
        write(child / "state.json", state)
        write(child / "review.json", review)
        if action in ("accepted", "rejected"):
            write(
                child / "decision.json",
                dict(
                    binding=review["binding"],
                    decision=action,
                    actor=plain(actor, 120),
                    reason=plain(reason, 600),
                ),
            )
        seal(child)
        result = verify_packet(child)
        write(root.parent.parent / "locks" / (key + ".next"), child.name)
        return result


def restart(key, values=None, actor=None):
    root = verified(key)
    state = read(root / "state.json")
    p = read(root / "plan.json")
    if p["pins"] != sha(core.ROOT / "sources.lock.json"):
        raise ValueError("Tool pins changed. Start a new plan")
    if values is not None:
        if (
            state["status"] not in ("rejected", "revise", "blocked", "pending_review")
            or state["revision"] >= 3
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
        if state["status"] not in ("cancelled", "blocked") or p["mode"] == "live":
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
            return p
        if mode == "authored":
            p["author"] = plain(a.author, 120)
        return execute(
            p,
            load(a.values) if mode == "authored" else None,
            load(a.search) if a.search else None,
        )
    if name == "review":
        return transition(a.run, a.action, a.actor, a.reason, a.digest)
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
        root = verified(a.run)
        dest = Path(a.destination).absolute()
        if dest.resolve().is_relative_to(core.RUNS.resolve()) or dest.exists():
            raise ValueError("Select a new folder outside runs")
        if a.redact:
            dest.mkdir()
            state = read(root / "state.json")
            write(
                dest / "summary.json",
                dict(
                    id=identify(),
                    status=state["status"],
                    counts=state["counts"],
                    omitted="All source, identifying fields, evidence and approvals",
                ),
            )
            return dict(redacted=True, sha256=sha(dest / "summary.json"))
        shutil.copytree(root, dest)
        return verify_packet(dest)
    raise ValueError("Unknown operation")


def main(a):
    if a.command == "mcp":
        from reader import serve

        return serve()
    try:
        result = dispatch(a)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if a.command == "compare" and a.ci:
            if result["policyChanged"] or "unobserved" in result["changes"]:
                return 2
            if {"new", "regressed"} & result["changes"].keys():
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
