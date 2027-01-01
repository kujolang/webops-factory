"""Static and imported evidence. No network or execution."""

from collections import defaultdict, Counter
from datetime import date
from itertools import chain
import hashlib, json, re
from urllib.parse import urlsplit, unquote
from siteops import audit


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def route(url):
    return route_path(urlsplit(url).path)


def route_path(path):
    path = unquote(path).lstrip("/")
    return path + ("index.html" if not path or path.endswith("/") else "")


def analyze(root):
    pages = {}
    meta = defaultdict(list)
    fragments = []
    incoming = set()
    extra = []

    def add(file, kind, detail):
        extra.append(
            dict(
                file=file,
                kind=kind,
                observed=detail,
                severity="advisory",
                repairable=False,
            )
        )

    def observe_page(file, text, tags, span, destinations):
        # Use exactly the bytes and local destinations used for the repair audit.
        ids = {t["attrs"]["id"] for t in tags if t["attrs"].get("id")}
        lang = next((t["attrs"].get("lang") for t in tags if t["tag"] == "html"), None)
        pages[file] = dict(lang=lang, ids=ids)
        if not lang:
            add(file, "language", "missing lang")
        if span:
            meta["title", text[slice(*span)].strip().casefold()].append(file)
        headings = []
        canonical = []
        noindex = False
        for t in tags:
            a = t["attrs"]
            k = t["tag"]
            if re.fullmatch("h[1-6]", k):
                headings.append(int(k[1]))
            if k == "meta":
                name = (a.get("name") or "").lower()
                content = (a.get("content") or "").strip().casefold()
                if name == "description":
                    meta[name, content].append(file)
                if name == "robots" and "noindex" in content:
                    noindex = True
            if k == "link" and "canonical" in (a.get("rel") or "").lower().split():
                canonical.append(a.get("href"))
            if k == "a" and a.get("href"):
                href = a["href"]
                url = urlsplit(href)
                if url.scheme or url.netloc:
                    continue
                dest = destinations.get(url.path) if url.path else file
                if dest is not None:
                    if dest != file:
                        incoming.add(dest)
                    if url.fragment:
                        fragments.append((file, dest, href, unquote(url.fragment)))
        if headings.count(1) != 1 or any(
            b > a + 1 for a, b in zip(headings, headings[1:])
        ):
            add(file, "heading", headings[:24])
        if len(canonical) > 1:
            add(file, "canonical", canonical)
        if noindex and canonical:
            add(file, "indexability", "noindex with canonical, check intent")

    findings = audit(root.resolve(), on_page=observe_page)
    for (kind, value), files in meta.items():
        if value and len(files) > 1:
            for f in set(files):
                add(f, "duplicate_" + kind, value[:180])
    for file, dest, href, fragment in fragments:
        if fragment and dest in pages and fragment not in pages[dest]["ids"]:
            add(file, "fragment", href)
    for file in sorted(set(pages) - incoming - {"index.html"}):
        add(file, "orphan", "no incoming HTML link")
    owners = {
        "title": "metadata-auditor",
        "description": "metadata-auditor",
        "broken_link": "link-health-auditor",
        "image_alt": "accessibility-auditor",
    }
    counts = Counter()
    for f in chain(findings, extra):
        tag = f.get("tag") or {}
        observed = f.get("observed", tag.get("attrs", {}))
        file = f["file"]
        kind = f["kind"]
        identity = digest([file, kind, observed])[:20]
        counts[identity] += 1
        f.update(
            identity=identity,
            occurrence=counts[identity],
            locale=pages[file]["lang"],
            observed=observed,
            owner=owners.get(kind, "webops-reporter"),
            repairable=kind in owners,
        )
        f.setdefault("id", identity + "-" + str(counts[identity]))
    return dict(
        pages=list(pages),
        findings=findings,
        advisories=sorted(extra, key=lambda f: f["id"]),
    )


def prioritize(report, search, site):
    traffic = Counter()
    unmatched = []
    ambiguous = []
    if search:
        if (
            search.get("siteId") != site
            or search.get("source") != "SearchBridge"
            or not isinstance(search.get("synthetic"), bool)
        ):
            raise ValueError("Search property mismatch")
        start, end = map(date.fromisoformat, search["period"])
        if start > end or not search["dimensions"] or not search["completeness"]:
            raise ValueError("Invalid measurement metadata")
        imported = set(report["pages"])
        matched = {}
        for r in search["rows"]:
            if (
                not start <= date.fromisoformat(r["date"]) <= end
                or type(r["clicks"]) != int
                or r["clicks"] < 0
            ):
                raise ValueError("Invalid measurement")
            url = r["page"]
            # Search rows often repeat a page across dates and dimensions.
            # Only reuse successful matches within this property and snapshot.
            if url in matched:
                traffic[matched[url]] += r["clicks"]
                continue
            parsed = urlsplit(url)
            if parsed.query or parsed.fragment:
                ambiguous.append(url)
            elif (
                not url.startswith(search["property"].rstrip("/") + "/")
                or (page := route_path(parsed.path)) not in imported
            ):
                unmatched.append(url)
            else:
                if len(matched) < len(imported):
                    matched[url] = page
                traffic[page] += r["clicks"]
    queue = []
    for f in chain(report["findings"], report["advisories"]):
        queue.append(
            dict(
                id=f["id"],
                file=f["file"],
                kind=f["kind"],
                tier=0
                if f["kind"] == "image_alt"
                else 1
                if f["severity"] == "error"
                else 2
                if f["repairable"]
                else 3,
                clicks=traffic.get(f["file"]),
            )
        )
    queue.sort(key=lambda r: (r["tier"], -(r["clicks"] or 0), r["file"]))
    report["priority"] = queue
    report["search"] = dict(
        unmatched=unmatched,
        ambiguous=ambiguous,
        metadata={k: v for k, v in search.items() if k != "rows"} if search else None,
    )


def coverage_delta(old, new):
    """Compare evidence on common routes without comparing ephemeral preview URLs."""
    before, after = (r.get("coverage", {}) for r in (old, new))
    prior = set(old["pages"])
    current = set(new["pages"])
    missing = prior - current
    lost = {
        "imported": sorted(missing),
        "crawled": sorted(
            (set(before.get("crawled", [])) & prior & current)
            - set(after.get("crawled", []))
        ),
        "rendered": sorted(
            (set(before.get("rendered", {})) & current) - set(after.get("rendered", {}))
        ),
    }

    def failures(route):
        result = {"lens"} if route["exit"] else set()
        result.update("overflow:" + v for v in route["overflow"])
        for size, check in route.get("journey", {}).items():
            if check["missing"]:
                result.add("links:" + size)
        return result

    regressions = []
    for name, route in sorted(after.get("rendered", {}).items()):
        previous = before.get("rendered", {}).get(name)
        added = failures(route) - (failures(previous) if previous else set())
        if added:
            regressions.append(dict(file=name, checks=sorted(added)))
    return {k: v for k, v in lost.items() if v}, regressions


def compare(old, new, earlier=None):
    if old["siteId"] != new["siteId"] or (
        earlier and earlier["siteId"] != new["siteId"]
    ):
        raise ValueError("Different site IDs")

    def index(r):
        return {
            (f["identity"], f["occurrence"]): f
            for f in chain(r["findings"], r["advisories"])
        }

    a, b, c = index(old), index(new), index(earlier) if earlier else {}
    changes = defaultdict(list)
    policy = old["policy"] != new["policy"] or (
        earlier is not None and earlier["policy"] != old["policy"]
    )
    lost, regressions = coverage_delta(old, new)
    current = set(new["pages"])
    for key in sorted(a.keys() | b.keys()):
        f = b.get(key, a.get(key))
        if key in b and f.get("acknowledged"):
            status = "acknowledged"
        elif key in a and key in b:
            status = "regressed" if a[key].get("acknowledged") else "persistent"
        elif key in b:
            status = "regressed" if key in c else "new"
        elif f["file"] not in current or policy:
            status = "unobserved"
        else:
            status = "resolved"
        changes[status].append(
            dict(file=f["file"], kind=f["kind"], id=f["id"], identity=f["identity"])
        )
    return dict(
        followUp=[f for k in ("new", "regressed") for f in changes.get(k, [])],
        lostCoverage=lost,
        browserRegressions=regressions,
        policyChanged=policy,
        changes=dict(changes),
        quiet=not lost
        and not regressions
        and not policy
        and not (changes.keys() - {"persistent", "acknowledged"}),
    )
