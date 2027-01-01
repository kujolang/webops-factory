"""Exercise real offline tools. Simulate decisions only in a disposable test store."""

import json, sys, tempfile, shutil, time, subprocess, os
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import factory, operator_cli as ops, mission, reader
from siteops import read, write, sha
from packet import verify_packet, seal

os.chdir(ROOT)
results = {}


def expect_failure(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError("Expected refusal")


def invoke(*args, code=0):
    result = subprocess.run(
        [sys.executable, "src/factory.py", *args],
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == code, (args, result.stdout, result.stderr)
    return json.loads(result.stdout)


def run(name, *args, code=0):
    t = time.monotonic()
    result = invoke(*args, code=code)
    results[name] = dict(result, seconds=round(time.monotonic() - t, 3))
    print(name, results[name], flush=True)
    write(ROOT / ".runtime/qualification.json", results)
    return result["id"]


def decisions(parent, tmp):
    runs = tmp / "runs"
    runs.mkdir()
    shutil.copytree(mission.run_path(parent), runs / parent)
    with patch.object(factory, "RUNS", runs), patch.object(factory, "RUNTIME", tmp):

        def step(key, action, actor, kind="human", provenance=None):
            return ops.transition(
                key,
                action,
                actor,
                "Synthetic transition test",
                ops.summary(key)["packet"],
                kind, provenance,
            )["id"]

        expect_failure(lambda: step(parent, "pass", "Owner"))
        expect_failure(lambda: ops.transition(parent, "pass", "QA", "Test", "old"))
        # A failed decision write must never surface a child as an active run.
        with patch.object(
            ops, "seal", side_effect=OSError("Test interrupted decision")
        ):
            expect_failure(lambda: step(parent, "pass", "QA"))
        assert list(runs.iterdir()) == [runs / parent]
        first = step(parent, "pass", "QA")
        expect_failure(lambda: step(parent, "pass", "QA"))
        rejected = step(first, "rejected", "Owner")
        revised = ops.restart(rejected, read("examples/owner.json"), "Owner")["id"]
        source = "Simulated independent review in the test store"
        expect_failure(lambda: step(revised, "pass", "owner", "agent", source))
        expect_failure(lambda: step(revised, "pass", "QA", "agent"))
        second = step(revised, "pass", "QA", "agent", source)
        review = ops.summary(second)["review"]
        assert review["reviewerType"] == "agent" and review["provenance"] == source
        expect_failure(lambda: step(second, "accepted", "Other", "agent", source))
        expect_failure(lambda: step(second, "accepted", "Owner"))
        expect_failure(lambda: step(second, "accepted", "qa", "human", source))
        accepted = step(second, "accepted", "Owner", "human", "Simulated chat receipt")
        final = ops.summary(accepted)
        assert final["status"] == "accepted"
        assert final["decision"]["actorType"] == "human"
        assert final["decision"]["reviewedPacket"] == ops.summary(second)["packet"]
        assert final["review"] == review
        expect_failure(lambda: step(second, "rejected", "Owner"))
        folder = runs / accepted
        # Exercise internally inconsistent outcomes even when the file hashes match.
        state = read(folder / "state.json")
        write(
            folder / "state.json", dict(state, counts=dict(state["counts"], repaired=0))
        )
        seal(folder)
        expect_failure(lambda: verify_packet(folder))
        write(folder / "state.json", state)
        seal(folder)
        verify_packet(folder)
        write(folder / "extra.txt", "unexpected")
        expect_failure(lambda: verify_packet(folder))
        (folder / "extra.txt").unlink()
        write(folder / "candidate/fr/index.html", "changed")
        expect_failure(lambda: verify_packet(folder))
        results["decisionSimulation"] = (
            "rejection, revision, agent review, human acceptance, self-review and stale refusal in temporary store"
        )


def main():
    invoke("doctor")
    archive = run("archive", "inspect", "examples/archive.json")
    assert ops.report(archive)["findings"] == []
    old = run(
        "search", "inspect", "examples/docs.json", "--search", "examples/search.json"
    )
    r = ops.report(old)
    assert (
        r["priority"][0]["clicks"] == 12
        and r["graph"]["schema"] == "contentgraph.orphans/v1"
    )
    new = run("weekly", "inspect", "examples/next.json")
    change = invoke("compare", old, new, "--ci", code=1)
    assert {"new", "resolved"} <= change["changes"].keys()
    route = ops.report(new)["coverage"]["rendered"]["fr/index.html"]
    assert all(route["journey"][v]["missing"] for v in ("desktop", "mobile"))
    assert route["skippedLinks"]
    assert reader.call("compare", dict(old=old, new=new))["items"][0]["quiet"] == False
    owner = run(
        "owner",
        "propose",
        "examples/docs.json",
        "--values",
        "examples/owner.json",
        "--author",
        "Owner",
    )
    assert ops.summary(owner)["status"] == "pending_review"
    assert (
        reader.call("status", dict(run=owner))["packet"] == ops.summary(owner)["packet"]
    )
    assert len(reader.call("evidence", dict(run=owner))["items"]) == 3
    fixture = run("studio", "propose", "examples/studio.json", "--fixture")
    assert ops.summary(fixture)["counts"]["repaired"] == 5
    expect_failure(lambda: ops.restart(fixture, read("examples/owner.json"), "Owner"))
    expect_failure(
        lambda: ops.transition(
            fixture, "pass", "QA", "Test", ops.summary(fixture)["packet"]
        )
    )
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        exported = tmp / "bundle"
        invoke("export", owner, exported)
        assert (
            invoke("verify-bundle", exported)["sha256"] == ops.summary(owner)["packet"]
        )
        apply = exported / "patches/repairs.diff"
        replay = tmp / "replay"
        shutil.copytree(exported / "before", replay)
        subprocess.run(["git", "apply", apply], cwd=replay, check=True)
        for f in read(exported / "intake.json"):
            assert sha(replay / f["path"]) == sha(exported / "candidate" / f["path"])
        decisions(owner, tmp)
        site = tmp / "deep"
        site.mkdir()
        for i in range(36):
            page = "index.html" if i == 0 else f"{i}.html"
            write(
                site / page,
                f'<html lang="en"><head><title>Page {i}</title><meta name="description" content="Page {i}"></head><body><main><h1>Chapter {i}</h1><a href="{i + 1}.html">Next</a></main></body></html>',
            )
        deep = run("depth", "inspect", "Deep export", "--source", site)
        assert "35.html" in ops.report(deep)["coverage"]["notCrawled"]
        bad = tmp / "blocked.json"
        write(
            bad,
            dict(
                title="Blocked",
                objective="Check missing route",
                site=str(site),
                journeys=["missing.html"],
            ),
        )
        blocked = run("blocked", "inspect", bad, code=2)
        assert invoke("export", blocked, tmp / "diagnostics")["status"] == "blocked"
        profile = dict(
            title="Cancel test",
            objective="Check cancellation",
            site=str(site),
            siteId="qualify-" + mission.identify(),
        )
        write(tmp / "cancel.json", profile)
        proc = subprocess.Popen(
            [sys.executable, "src/factory.py", "inspect", str(tmp / "cancel.json")],
            stdout=subprocess.PIPE,
            text=True,
        )
        for _ in range(200):
            runs = ops.history(profile["siteId"])
            if runs:
                break
            time.sleep(0.05)
        key = runs[0]["id"]
        invoke("cancel", key)
        output = proc.communicate(timeout=300)[0]
        assert json.loads(output)["status"] == "cancelled"
        resumed = run("resume", "resume", key)
        assert ops.summary(resumed)["parent"] == key
        expect_failure(lambda: ops.restart(key))
        results["recovery"] = "cancelled, resumed, duplicate refused"
    write(ROOT / ".runtime/qualification.json", results)


if __name__ == "__main__":
    main()
