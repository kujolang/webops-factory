"""Local, isolated WebOps inspections and candidate revisions."""

import os
import difflib, shutil, time, tempfile, re, uuid, fcntl, json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone, date
from pathlib import Path
from urllib.parse import quote
import factory as core
from observations import analyze, digest, route, prioritize
from packet import seal, binding, inventory, verify_packet
from siteops import confined, read, write, sha, intake, apply, plain, local_target


def load(path):
    p = Path(path)
    if not p.is_file() or p.is_symlink() or p.stat().st_size > 1_000_000:
        raise ValueError("Expected a small regular JSON file")
    return read(p)


def plan(path, source=None, mode="inspect"):
    if source:
        request = dict(
            site=str(Path(source).absolute()), objective=path, title="Local website"
        )
        base = Path.cwd()
    else:
        request = load(path)
        base = Path(path).absolute().parent
    keys = {
        "schema",
        "site",
        "siteId",
        "objective",
        "title",
        "fixtureValues",
        "journeys",
        "locales",
        "exceptions",
        "providerLimit",
        "excluded",
        "property",
    }
    if set(request) - keys or request.get("schema", 1) != 1:
        raise ValueError("Unknown profile or fields")
    site = (base / request["site"]).absolute()
    if (
        site.is_symlink()
        or not site.is_dir()
        or site.resolve() in core.RUNTIME.resolve().parents
        or site.resolve().is_relative_to(core.RUNTIME.resolve())
    ):
        raise ValueError("Use a separate real static export directory")
    key = request.get("siteId", digest(str(site.resolve()))[:20])
    if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", key):
        raise ValueError("Invalid site ID")
    journeys = request.get("journeys", [])
    excluded = request.get("excluded", [])
    for names in (journeys, excluded, request.get("locales", [])):
        if (
            not isinstance(names, list)
            or len(names) > 120
            or any(not isinstance(n, str) or not n or len(n) > 240 for n in names)
        ):
            raise ValueError("Invalid profile list")
    for name in journeys + excluded:
        confined(site, name)
    if excluded and mode != "inspect":
        raise ValueError("Repairs require full scope")
    for e in request.get("exceptions", []):
        for k in ("reason", "owner", "identity"):
            plain(e[k], 300)
        date.fromisoformat(e["expires"])
    limit = request.get("providerLimit", 4)
    if type(limit) != int or not 0 <= limit <= 4:
        raise ValueError("Call budget must be 0–4")
    return dict(
        schema=2,
        request=request,
        source=str(site),
        siteId=key,
        title=plain(request["title"], 160),
        objective=plain(request["objective"], 4000),
        permission="OBSERVE" if mode == "inspect" else "PROPOSE",
        mode=mode,
        journeys=journeys,
        excluded=excluded,
        providerLimit=limit if mode == "live" else 0,
        pins=sha(core.ROOT / "sources.lock.json"),
        runtime=sha(core.ROOT / "package-lock.json"),
        controller=controller_hash(),
        budget=dict(maxSeconds=2700, maxWorkerBytes=150000, maxCandidateFiles=120),
        productionMutation=False,
    )


def controller_hash():
    return digest(
        {
            f.name: sha(f)
            for pattern in ("src/*.py", "scripts/*.mjs")
            for f in sorted(core.ROOT.glob(pattern))
        }
    )


def identify():
    return (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "-"
        + uuid.uuid4().hex[:8]
    )


def run_path(rid):
    if not core.RUN_ID.fullmatch(rid) or core.RUNS.is_symlink():
        raise ValueError("Invalid run")
    return confined(core.RUNS, rid)


@contextmanager
def lock(key):
    if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", key):
        raise ValueError("Invalid lock identity")
    folder = core.RUNTIME / "locks"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / key).open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def report(site, p, search):
    r = analyze(site)
    r.update(
        siteId=p["siteId"],
        excluded=p["excluded"],
        policy=digest(
            [
                p["pins"],
                p.get("runtime"),
                p.get("controller"),
                p["excluded"],
                p["journeys"],
                p["request"].get("locales"),
            ]
        ),
    )
    r["exceptions"] = [
        dict(e, active=date.fromisoformat(e["expires"]) >= date.today())
        for e in p["request"].get("exceptions", [])
    ]
    active = {e["identity"] for e in r["exceptions"] if e["active"]}
    for f in r["findings"] + r["advisories"]:
        f["acknowledged"] = f["identity"] in active
    if search and search["property"] != p["request"].get("property"):
        raise ValueError("Wrong analytics property")
    prioritize(r, search, p["siteId"])
    return r


def browser_batch(names, work, checkpoint):
    workers = os.environ.get("WEBOPS_BROWSER_WORKERS", "2")
    if workers == "1":
        results = {}
        for name in names:
            checkpoint()
            results[name] = work(name)
        return results
    if workers != "2":
        raise ValueError("WEBOPS_BROWSER_WORKERS must be 1 or 2")
    # Submit only one pair at a time. On failure, join the other tool before
    # closing the preview or sealing evidence. Never queue the remaining site.
    results = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for start in range(0, len(names), 2):
            pending = {}
            for name in names[start : start + 2]:
                checkpoint()
                pending[name] = pool.submit(work, name)
            for name, job in pending.items():
                results[name] = job.result()
    return results


def check_routes(run, site, label, targets, checkpoint, *, crawl=False):
    out = run / "evidence" / label
    names = sorted(targets)

    def inspect(name):
        if name is None:
            scan = core.command(
                ["node", core.ROOT / "scripts/journeys.mjs", origin, *names],
                core.ROOT,
                out / ("journeys-" + digest(names)[:12] + ".json"),
                240,
            )
            if scan.returncode:
                raise ValueError("Journey check unavailable")
            return json.loads(scan.stdout)
        if name == "index.html":
            folder = out / "lens"
            receipt = out / "lens-command.json"
            url = origin
        else:
            folder = out / "routes" / digest(name)[:16]
            receipt = folder.parent / (folder.name + ".json")
            url = origin + "/" + quote(name)
        code = core.lens_check(url, folder, receipt).returncode
        if code not in (0, 1) or not (folder / "lens-report.json").exists():
            raise ValueError("Lens unavailable for " + name)
        dom = read(folder / "dom-summary.json")
        if {d["viewport"] for d in dom} != {"mobile", "desktop"}:
            raise ValueError("Missing viewport")
        return dict(
            path=folder.relative_to(run).as_posix(),
            exit=code,
            skippedLinks=[
                a["skipped_reason"]
                for a in read(folder / "links.json")
                if not a["checked"] and a["skipped_reason"] != "duplicate_url"
            ],
            overflow=[
                d["viewport"]
                for d in dom
                if d["overflow_elements"] or d["document_width"] > d["viewport_width"]
            ],
            screens={
                v: sha(folder / "screenshots" / (v + ".png"))
                for v in ("desktop", "mobile")
            },
        )

    checkpoint()
    with core.Server(site) as origin:
        if crawl:
            out.mkdir(parents=True)
            core.crawl_evidence(origin, out, checkpoint)
        # One shared journey scan accompanies the per-page Lens checks.
        results = browser_batch(names + [None], inspect, checkpoint)
    journeys = results.pop(None)
    for name in names:
        results[name]["journey"] = journeys[name]
    write(out / "routes.json", results)
    return results


def crawled_routes(stream):
    # Keep only route names, not all per-page metadata, through graph creation.
    return {
        route(page["final_url"])
        for page in map(json.loads, stream)
        if page["status"] == 200
    }


def observe(run, site, label, r, targets, checkpoint):
    rendered = check_routes(run, site, label, targets, checkpoint, crawl=True)
    out = run / "evidence" / label
    with (out / "siteprobe/pages.jsonl").open(encoding="utf-8") as stream:
        crawl = crawled_routes(stream)
    r["coverage"] = dict(
        imported=r["pages"],
        crawled=sorted(crawl),
        notCrawled=sorted(set(r["pages"]) - crawl),
        maxDepth=3,
        maxPages=30,
        rendered=rendered,
    )
    graph = out / "graph"
    for cmd in (
        ["build", "--siteprobe", out / "siteprobe", "--out", graph],
        ["orphans", graph],
    ):
        checkpoint()
        result = core.command(
            [core.DEPS / "contentgraph/contentgraph", *cmd],
            core.DEPS / "contentgraph",
            out / (cmd[0] + ".json"),
        )
        if result.returncode:
            raise ValueError("ContentGraph " + cmd[0] + " failed")
    r["graph"] = json.loads(result.stdout)
    interior = set(r["pages"]) - {"index.html"}
    r["recommendations"] = [
        dict(page=page, action="Review incoming links")
        for a in r["graph"]["candidates"]
        if (page := route(a["url"])) in interior
    ]
    write(run / ("report.json" if label == "before" else "after.json"), r)


def edits_for(run, p, r, manifest, values, call):
    if p["mode"] == "authored":
        if values.get("snapshot") != digest(manifest):
            raise ValueError("Stale authored repairs")
        return values["edits"]
    context = core.site_context(run / "before", manifest)
    edits = []
    for role in ("metadata-auditor", "link-health-auditor", "accessibility-auditor"):
        tasks = [f for f in r["findings"] if f["owner"] == role]
        if not tasks:
            continue
        files = {f["file"] for f in tasks}
        data = dict(
            objective=p["objective"],
            findings=tasks,
            pages={k: v for k, v in context["pages"].items() if k in files},
            availableFiles=context["availableFiles"],
            illustrations=context["illustrations"]
            if role == "accessibility-auditor"
            else {},
        )
        answer = call(
            role,
            role,
            "Return one plain value and reason per assigned finding. Preserve language and facts. Use only existing local HTML destinations. For image purpose rely only on supplied evidence. Omit uncertain edits for owner input.",
            data,
            core.SCHEMA,
        )
        allowed = {f["id"] for f in tasks}
        if set(answer) != {"edits"} or any(
            e["findingId"] not in allowed for e in answer["edits"]
        ):
            raise ValueError("Out of scope")
        edits.extend(answer["edits"])
    return edits


def diff(run, manifest, edits, findings):
    before = run / "before"
    after = run / "candidate"
    shutil.copytree(before, after)
    apply(after, findings, edits)
    patch = []
    with tempfile.TemporaryDirectory() as tmp:
        replay = Path(tmp) / "copy"
        shutil.copytree(before, replay)
        apply(replay, findings, edits)
        for entry in manifest:
            name = entry["path"]
            a = before / name
            b = after / name
            if sha(replay / name) != sha(b):
                raise ValueError("Replay differs")
            if sha(a) != sha(b):
                lines = lambda p: p.read_bytes().decode().splitlines(True)
                for line in difflib.unified_diff(
                    lines(a), lines(b), "a/" + name, "b/" + name
                ):
                    patch.append(
                        line
                        if line.endswith("\n")
                        else line + "\n\\ No newline at end of file\n"
                    )
    patch_text = "".join(patch)
    write(run / "patches/repairs.diff", patch_text)
    write(run / "patches/edits.json", edits)
    return patch_text


class Cancelled(Exception):
    pass


def capture_source(p, site):
    source = Path(p["source"])
    manifest = intake(source, site, inventory_only=p["mode"] == "inspect")
    for f in p["excluded"]:
        item = confined(site, f)
        if not item.is_file() or item.relative_to(site).as_posix() != f:
            raise ValueError("Invalid exclusion")
        item.unlink()
    manifest = [f for f in manifest if f["path"] not in p["excluded"]]
    return manifest


def execute(p, values=None, search=None, parent=None, revision=0, attempt=1):
    with lock(p["siteId"]), ExitStack() as resources:
        staged = None
        if parent:
            parent_root = run_path(parent)
            previous = verify_packet(parent_root)
            marker = core.RUNTIME / "locks" / (parent + ".next")
            if marker.exists():
                raise ValueError("Parent already superseded")
            # Never give a retry a different input under the same lineage.
            if (parent_root / "intake.json").exists():
                expected = read(parent_root / "intake.json")
                if values is not None and values.get("snapshot") != digest(expected):
                    raise ValueError("Stale revision")
                tmp = resources.enter_context(
                    tempfile.TemporaryDirectory(dir=core.RUNS)
                )
                staged = Path(tmp) / "snapshot"
                manifest = capture_source(p, staged)
                if manifest != expected:
                    raise ValueError(
                        "Source changed since parent intake. Start a new mission"
                    )
            elif (
                values is not None
                and revision > read(parent_root / "state.json")["revision"]
            ):
                raise ValueError("Revision requires a completed intake")

        run = run_path(identify())
        run.mkdir(mode=0o700, parents=True)
        state = dict(
            id=run.name,
            siteId=p["siteId"],
            title=p["title"],
            status="running",
            mode=p["mode"],
            stage=0,
            stages=[],
            counts={},
            providerCalls=0,
            costUSD=None if p["mode"] == "live" else 0,
            parent=parent,
            parentDigest=previous["sha256"] if parent else None,
            revision=revision,
            attempt=attempt,
        )
        start = time.monotonic()

        def save():
            write(run / "state.json", state)

        def check():
            if (core.RUNTIME / "locks" / (run.name + ".cancel")).exists():
                raise Cancelled("Operator cancelled")
            if time.monotonic() - start > 2700:
                raise ValueError("Mission time budget exhausted")

        def stage(n, name):
            check()
            state["stage"] = n
            state["stages"].append(
                dict(name=name, elapsed=round(time.monotonic() - start, 3))
            )
            save()

        def call(key, role, task, data, schema):
            check()
            if p["mode"] == "live":
                if state["providerCalls"] >= p["providerLimit"]:
                    raise ValueError("Call budget exhausted")
                state["providerCalls"] += 1
                save()
            result = core.propose(
                run, key, role, task, data, schema, p["mode"] == "fixture"
            )
            state.setdefault("usage", {})[key] = read(
                run / "proposals" / (key + ".json")
            ).get("usage", [])
            save()
            return result

        write(run / "plan.json", p)
        save()
        try:
            stage(0, "Snapshot")
            if p["mode"] == "live" and not p["providerLimit"]:
                raise ValueError("Live work not enabled for this profile")
            if shutil.disk_usage(run).free < 600_000_000:
                raise ValueError("Insufficient local storage")
            source = Path(p["source"])
            site = run / "before"
            write(run / "mission.json", p["request"])
            if search:
                write(run / "search.json", search)
            if values:
                write(run / "values.json", values)
            if staged is None:
                manifest = capture_source(p, site)
            else:
                staged.rename(site)
            write(run / "intake.json", manifest)
            stage(1, "Inspect")
            r = report(site, p, search)
            r["snapshot"] = digest(manifest)
            r["batches"] = [
                [e["path"] for e in manifest[i : i + 120]]
                for i in range(0, len(manifest), 120)
            ]
            write(
                run / "handoff.json",
                {
                    "schema": 1,
                    "permission": p["permission"],
                    "workflow": "webops-site-bootstrap"
                    if p["mode"] == "inspect"
                    else "webops-finding-to-fix",
                    "assignments": [
                        dict(
                            owner=f["owner"],
                            findingId=f["id"],
                            sourceSha256=f["sourceSha256"],
                        )
                        for f in r["findings"]
                    ],
                    "executor": p["mode"],
                    "reviewer": "site-qa-operator"
                    if p["mode"] == "live"
                    else "external review required",
                    "effects": ["local evidence"],
                },
            )
            findings = r["findings"]
            state["counts"] = dict(
                before=len(findings), pages=len(r["pages"]), after=None
            )
            write(run / "before-findings.json", findings)
            write(run / "report.json", r)
            targets = set(p["journeys"]) | {"index.html"}
            if p["mode"] != "inspect":
                targets.update(f["file"] for f in findings)
            if targets - set(r["pages"]):
                raise ValueError("Missing required HTML route")
            save()
            observe(run, site, "before", r, targets, check)
            if p["mode"] == "inspect":
                state["status"] = "observed"
                state["stage"] = 2
            else:
                stage(2, "Propose")
                edits = edits_for(run, p, r, manifest, values, call)
                stage(3, "Repair")
                patch = diff(run, manifest, edits, findings)
                candidate = run / "candidate"
                for e in edits:
                    f = next(t for t in findings if t["id"] == e["findingId"])
                    if f["kind"] == "broken_link":
                        dest = (
                            local_target(candidate, f["file"], e["value"])
                            .relative_to(candidate)
                            .as_posix()
                        )
                        if dest not in r["pages"]:
                            raise ValueError("Expected HTML destination")
                        targets.add(dest)
                if set(r["coverage"]["rendered"]) != targets:
                    r["coverage"]["rendered"].update(
                        check_routes(
                            run,
                            site,
                            "before",
                            targets - set(r["coverage"]["rendered"]),
                            check,
                        )
                    )
                    write(
                        run / "evidence/before/routes.json", r["coverage"]["rendered"]
                    )
                    write(run / "report.json", r)
                stage(4, "Verify")
                after = report(candidate, p, search)
                write(run / "after-findings.json", after["findings"])
                state["counts"].update(
                    after=len(after["findings"]),
                    repaired=len(findings) - len(after["findings"]),
                )
                save()
                observe(run, candidate, "after", after, targets, check)
                after["visualChanges"] = {
                    name: [
                        v
                        for v in ("desktop", "mobile")
                        if result["screens"][v]
                        != r["coverage"]["rendered"][name]["screens"][v]
                    ]
                    for name, result in after["coverage"]["rendered"].items()
                }
                write(run / "after.json", after)
                if after["findings"] or any(
                    v["exit"]
                    or v["overflow"]
                    or any(j["missing"] for j in v["journey"].values())
                    for v in after["coverage"]["rendered"].values()
                ):
                    raise ValueError("Unresolved repairs or browser errors")
                if any(
                    a["kind"] == "fragment" and a not in r["advisories"]
                    for a in after["advisories"]
                ):
                    raise ValueError("New missing fragment")
                verdict = dict(
                    verdict="incomplete", findings=["Independent review required"]
                )
                if p["mode"] == "live":
                    review_schema = json.loads(json.dumps(core.REVIEW))
                    review_schema["properties"]["verdict"]["enum"].append("incomplete")
                    verdict = call(
                        "independent-review",
                        "site-qa-operator",
                        "Independently review the exact diff and edited facts, image meaning, link intent and language. Request specific corrections by finding ID. Pass only with no findings.",
                        dict(
                            objective=p["objective"],
                            edits=edits,
                            diff=patch,
                            **core.site_context(site, manifest),
                        ),
                        review_schema,
                    )
                    if (
                        verdict["verdict"] not in ("pass", "revise", "incomplete")
                        or not isinstance(verdict["findings"], list)
                        or any(
                            not isinstance(x, str) or not x.strip()
                            for x in verdict["findings"]
                        )
                        or (verdict["verdict"] == "pass") != (not verdict["findings"])
                    ):
                        raise ValueError("Contradictory review")
                write(
                    run / "review.json",
                    dict(**verdict, binding=binding(inventory(run))),
                )
                stage(5, "Package")
                state["status"] = {
                    "incomplete": "pending_review",
                    "pass": "approval_required",
                    "revise": "revise",
                }[verdict["verdict"]]
                state["stage"] = 6
            check()
            for f in manifest:
                if (
                    sha(confined(source, f["path"])) != f["sha256"]
                    or sha(confined(site, f["path"])) != f["sha256"]
                ):
                    raise ValueError("Original changed")
        except (Exception, KeyboardInterrupt) as exc:
            state.update(
                status="cancelled"
                if isinstance(exc, (KeyboardInterrupt, Cancelled))
                else "blocked",
                error=str(exc)[:500] or "Interrupted",
            )
        state["durationSeconds"] = round(time.monotonic() - start, 3)
        save()
        seal(run)
        result = verify_packet(run)
        if parent and state["status"] not in ("blocked", "cancelled"):
            write(marker, run.name)
        return dict(**result, counts=state["counts"], error=state.get("error"))
