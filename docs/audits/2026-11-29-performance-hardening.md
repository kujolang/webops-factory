# WebOps Factory performance hardening

## Scope and baseline

Repository `kujolang/webops-factory`, branch `main`. Baseline `f8e1daf43936e75a87b3f81dc4b5c2d24e8c03d3`. Verified code `9281d9c8b5814f682607043aa8b6f11fed03d2dc`.

A local controller for bounded static-site intake, SiteProbe and Lens evidence, and four explicit repair types.

The aligned main checkout passed `npm run verify` (22 tests and Markdown checks). The fixture times the deterministic audit that runs before proposals and after repair. Before and after measurements used the same macOS x86-64 host with Node 26.12.1 and Python 3.10.5.

## Finding and change

| ID | Priority | Area | Evidence | Action | Status |
| --- | --- | --- | --- | --- | --- |
| PERF-1 | P1 | Repeated HTML audit work | Each finding rescanned all previous findings for its ordinal and reread the same HTML file for SHA-256. | Use counters per page and finding kind, and hash the exact bytes already read by the parser once for each affected page. | Fixed |

The regression verifies exact CRLF and UTF-8 byte identity, per-page counters, finding order, and compatibility with applying existing repairs. The benchmark compares complete finding arrays.

## Performance

7 alternating audits per revision used one 1,027,648-byte HTML page containing 1,200 images without alternative text and missing page metadata. The median moved from 5,993.2 ms (range 5,815.4–6,072.5 ms) to 39.3 ms (range 35.3–45.9 ms). The 1,202 ordered findings matched exactly in every sample.

## Compatibility and security

The four repair operations, original-byte comparisons, finding IDs, file shapes, proposal schemas and SiteProbe/Lens checks stay compatible. The audit binds findings to the exact bytes it parsed and keeps text-mode newline offsets for repairs.

Existing dependency pins, configuration files and environment variables remain compatible.

## Coverage

| Checklist phases | Evidence |
| --- | --- |
| 1, 17, 18 | Aligned baseline, focused implementation and equivalent before and after workload. See verification below. |
| 0, 10, 11 | Read setup, security and architecture. Inspected static intake, the deterministic finding schema, SiteProbe/Lens integration, source locks and CI. |
| 2, 3, 4, 16 | Traced repeated hashing and ordinal scans. Reviewed bounded intake traversal, raw bytes, parser allocations and package fingerprinting. |
| 5, 6, 15 | Reviewed specialist prompt inputs, tool-free schemas, frozen source files, independent review and retained SiteProbe/Lens output. Model context size was outside the measured path. |
| 7, 8, 9 | Reviewed source drift checks, explicit repair boundaries, package integrity and the separation between deterministic checks and independent model judgment. |
| 12, 13, 14 | Extended the existing contract suite. Finding identity is the regression gate, with manual timing for the synthetic high-finding fixture. |

## Verification and limits

Passed `python3 -m unittest discover -s tests -p test_factory.py` and `npm run verify`. `git diff --check` passed.

The benchmark excludes subprocesses, browser audits and live proposals. The implementation change is confined to finding collection. Sibling repositories can continue using their existing interfaces.
