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
        result = ops.comparison(args["old"], args["new"])
        rows = [dict(policyChanged=result["policyChanged"], quiet=result["quiet"])] + [
            dict(change=k, **f) for k, v in result["changes"].items() for f in v
        ]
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
            rows = [
                dict(page=n, crawled=n in c["crawled"], browser=c["rendered"].get(n))
                for n in c["imported"]
            ]
    return dict(
        total=len(rows),
        items=rows[offset : offset + 20],
        nextOffset=offset + 20 if len(rows) > offset + 20 else None,
    )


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
