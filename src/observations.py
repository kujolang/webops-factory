"""Static and imported evidence. No network or execution."""

from collections import defaultdict, Counter
from datetime import date
import hashlib, json, re
from urllib.parse import urlsplit, unquote
from siteops import Tags, title_span, local_target, audit


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def route(url):
    path = unquote(urlsplit(url).path).lstrip("/")
    return path + ("index.html" if not path or path.endswith("/") else "")


def analyze(root):
    pages = {}
    meta = defaultdict(list)
    links = []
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

    for p in sorted(root.rglob("*.html")):
        file = p.relative_to(root).as_posix()
        text = p.read_bytes().decode()
        parsed = Tags(text)
        tags = parsed.tags
        ids = {t["attrs"]["id"] for t in tags if t["attrs"].get("id")}
        lang = next((t["attrs"].get("lang") for t in tags if t["tag"] == "html"), None)
        pages[file] = dict(lang=lang, ids=ids)
        if not lang:
            add(file, "language", "missing lang")
        span = title_span(text, parsed)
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
                links.append((file, a["href"]))
        if headings.count(1) != 1 or any(
            b > a + 1 for a, b in zip(headings, headings[1:])
        ):
            add(file, "heading", headings[:24])
        if len(canonical) > 1:
            add(file, "canonical", canonical)
        if noindex and canonical:
            add(file, "indexability", "noindex with canonical, check intent")
    for (kind, value), files in meta.items():
        if value and len(files) > 1:
            for f in set(files):
                add(f, "duplicate_" + kind, value[:180])
    incoming = set()
    for file, href in links:
        target = local_target(root, file, href)
        if target is None:
            if not href.startswith("#"):
                continue
            dest = file
        else:
            dest = target.relative_to(root.resolve()).as_posix()
        if file != dest:
            incoming.add(dest)
        fragment = unquote(urlsplit(href).fragment)
        if fragment and dest in pages and fragment not in pages[dest]["ids"]:
            add(file, "fragment", href)
    for file in sorted(set(pages) - incoming - {"index.html"}):
        add(file, "orphan", "no incoming HTML link")
    findings = audit(root)
    owners = {
        "title": "metadata-auditor",
        "description": "metadata-auditor",
        "broken_link": "link-health-auditor",
        "image_alt": "accessibility-auditor",
    }
    counts = Counter()
    for f in findings + extra:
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
        for r in search["rows"]:
            if (
                not start <= date.fromisoformat(r["date"]) <= end
                or type(r["clicks"]) != int
                or r["clicks"] < 0
            ):
                raise ValueError("Invalid measurement")
            url = r["page"]
            page = route(url)
            if urlsplit(url).query or urlsplit(url).fragment:
                ambiguous.append(url)
            elif (
                not url.startswith(search["property"].rstrip("/") + "/")
                or page not in report["pages"]
            ):
                unmatched.append(url)
            else:
                traffic[page] += r["clicks"]
    queue = []
    for f in report["findings"] + report["advisories"]:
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
    report["priority"] = sorted(
        queue, key=lambda r: (r["tier"], -(r["clicks"] or 0), r["file"])
    )
    report["search"] = dict(
        unmatched=unmatched,
        ambiguous=ambiguous,
        metadata={k: v for k, v in search.items() if k != "rows"} if search else None,
    )


def compare(old, new, earlier=None):
    if old["siteId"] != new["siteId"] or (
        earlier and earlier["siteId"] != new["siteId"]
    ):
        raise ValueError("Different site IDs")

    def index(r):
        return {
            (f["identity"], f["occurrence"]): f for f in r["findings"] + r["advisories"]
        }

    a, b, c = index(old), index(new), index(earlier) if earlier else {}
    changes = defaultdict(list)
    policy = old["policy"] != new["policy"]
    for key in sorted(a.keys() | b.keys()):
        f = b.get(key, a.get(key))
        if key in b and f.get("acknowledged"):
            status = "acknowledged"
        elif key in a and key in b:
            status = "regressed" if a[key].get("acknowledged") else "persistent"
        elif key in b:
            status = "regressed" if key in c else "new"
        elif f["file"] not in new["pages"] or policy:
            status = "unobserved"
        else:
            status = "resolved"
        changes[status].append(
            dict(file=f["file"], kind=f["kind"], id=f["id"], identity=f["identity"])
        )
    return dict(
        followUp=[f for k in ("new", "regressed") for f in changes.get(k, [])],
        policyChanged=policy,
        changes=dict(changes),
        quiet=not policy and not (changes.keys() - {"persistent", "acknowledged"}),
    )
