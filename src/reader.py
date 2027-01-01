"""Read-only newline-framed MCP over stdio. No tool accepts a filesystem path."""

import sys, json
import operator_cli as ops

FIELDS = {
    "history": [],
    "status": ["run"],
    "findings": ["run"],
    "compare": ["old", "new"],
    "evidence": ["run"],
}


def browser_summary(route):
    # Keep small existing responses intact. Large URL lists stay in the verified report.
    if route is None or len(json.dumps(route)) <= 2048:
        return route
    return dict(
        path=route["path"],
        exit=route["exit"],
        overflow=route["overflow"],
        screens=route["screens"],
        summaryOnly=True,
        report="report.json",
        skippedLinkCount=len(route.get("skippedLinks", [])),
        journey={
            size: dict(
                missingCount=len(v["missing"]),
                skippedCount=len(v["skipped"]),
                focus=v["focus"],
                links=v["links"],
                unnamed=v["unnamed"],
            )
            for size, v in route.get("journey", {}).items()
        },
    )


def comparison_window(result, offset):
    # Count each group, but only copy rows intersecting this response.
    total = 0
    rows = []

    def group(items, **labels):
        nonlocal total
        start = max(0, offset - total)
        total += len(items)
        if start >= len(items) or len(rows) == 20:
            return
        for item in items[start : start + 20 - len(rows)]:
            if "scope" in labels:
                rows.append(dict(labels, file=item))
            else:
                rows.append(dict(labels, **item))

    group([dict(policyChanged=result["policyChanged"], quiet=result["quiet"])])
    for scope, names in result["lostCoverage"].items():
        group(names, change="coverageLost", scope=scope)
    group(result["browserRegressions"], change="browserRegression")
    for change, items in result["changes"].items():
        group(items, change=change)
    return total, rows


def call(name, args):
    if name not in FIELDS or set(args) - set(FIELDS[name]) - {"offset"}:
        raise ValueError("Unknown tool or fields")
    offset = args.get("offset", 0)
    if type(offset) != int or offset < 0:
        raise ValueError("Invalid offset")
    if name == "history":
        rows = [
            {k: r[k] for k in ("siteId", "id", "status", "counts", "costUSD")}
            for r in ops.history()
        ]
    elif name == "compare":
        total, rows = comparison_window(
            ops.comparison(args["old"], args["new"]), offset
        )
    elif name == "status":
        state = ops.summary(args["run"])
        return {
            k: state[k]
            for k in (
                "siteId",
                "id",
                "status",
                "counts",
                "costUSD",
                "packet",
                "providerCalls",
            )
        }
    else:
        report = ops.report(args["run"])
        if name == "findings":
            rows = report["priority"]
        else:
            c = report["coverage"]
            crawled = set(c["crawled"])
            rows = c["imported"]
    if name != "compare":
        total = len(rows)
        rows = rows[offset : offset + 20]
    items = []
    size = 0
    for row in rows:
        if name == "evidence":
            row = dict(
                page=row,
                crawled=row in crawled,
                browser=browser_summary(c["rendered"].get(row)),
            )
        # MCP wraps a JSON string in another JSON object. Budget the escaped text.
        length = len(json.dumps(json.dumps(row))) + 2
        if size + length > 60000:
            if not items:
                raise ValueError("Single row exceeds MCP limit")
            break
        size += length
        items.append(row)
    end = offset + len(items)
    return dict(total=total, items=items, nextOffset=end if end < total else None)


def request(method, p):
    if method == "initialize":
        return dict(
            protocolVersion="2025-06-18",
            capabilities={"tools": {}},
            serverInfo=dict(name="webops", version="1"),
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        return dict(
            tools=[
                dict(
                    name=name,
                    description="Read local WebOps " + name,
                    inputSchema=dict(
                        type="object",
                        properties={k: {"type": "string"} for k in keys}
                        | {"offset": {"type": "integer", "minimum": 0}},
                        required=keys,
                        additionalProperties=False,
                    ),
                    annotations=dict(readOnlyHint=True),
                )
                for name, keys in FIELDS.items()
            ]
        )
    if method != "tools/call":
        raise ValueError("Unsupported method")
    value = json.dumps(call(p["name"], p.get("arguments", {})))
    if len(value.encode()) > 65536:
        raise ValueError("Result too large")
    return dict(content=[dict(type="text", text=value)])


def serve():
    while True:
        line = sys.stdin.buffer.readline(65537)
        if not line:
            return 0
        if len(line) > 65536:
            return 2
        rid = None
        try:
            msg = json.loads(line)
            if "id" not in msg:
                continue
            rid = msg["id"]
            reply = dict(result=request(msg["method"], msg.get("params", {})))
        except (KeyError, TypeError, AttributeError, ValueError, OSError):
            reply = dict(
                error=dict(
                    code=-32602, message="Invalid request or unavailable evidence"
                )
            )
        print(json.dumps(dict(jsonrpc="2.0", id=rid, **reply)), flush=True)
