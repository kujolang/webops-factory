# WebOps Factory performance hardening, round four

## Repository and baseline

Branch `main` in `kujolang/webops-factory`. Baseline `674a0a1a4b8b2834b6953c876f94c848ee084f0c`. Implementation `61f05e4a51970c46c8f70928d1e8f5d5523f3d27`.

The preceding main revision passed repository verification and GitHub CI. The focused baseline tests were repeated locally before editing. Measurements used the same macOS x86-64 host and Node 26.12.1 or Python 3.10.5. Python memory figures use tracemalloc.

## Finding and change

| ID | Priority | Finding | Implemented |
| --- | --- | --- | --- |
| PERF-4 | P1 | Snapshot intake built the full audit tag inventory and allocated reads against the entire remaining site allowance, even for small files. | Use validation-only parser callbacks during intake, and read each descriptor using its checked size plus one byte. Reject size or timestamp drift during capture. |

## Measurement

Seven alternating snapshot runs per revision used 40 pages with 1,800 start tags each. Exact ordered manifests matched. Peak traced allocation fell from 8,029,697 to 1,966,609 bytes. Median 1,239.0 ms (range 1,014.9–1,258.7 ms) before and 932.6 ms (range 818.5–984.5 ms) after.

## Compatibility and security

The intake regression covers byte-exact CRLF capture and rejects event handlers on self-closing elements without constructing audit tags. Existing tests retain active HTML, SVG and symlink rejection checks.

Existing configuration, environment settings, dependency pins and sibling interfaces remain compatible.

## Audit scope

| Checklist phases | Evidence |
| --- | --- |
| 0, 10, 11 | Repository guides and prior audits, runtime implementation, pinned dependencies and verification workflows. |
| 2, 3, 4, 16 | Traced repeat work, file access and memory through the measured path before changing it. |
| 5, 6, 15 | Review intake bounds, exact capture hashes, static-markup policy, audit offsets, repair workflow, context retention, and SiteProbe and Lens evidence. The detailed parser continues to serve audit and repair. |
| 7, 8, 9 | Inspected mutation handling, file bounds, byte identity and relevant publication or authority checks. |
| 1, 12, 13, 14, 17, 18 | Exact baseline, focused implementation, behavioral regression and equivalent before-and-after workloads. |

## Verification

`npm run verify` passed all 26 tests and Markdown checks. `npm run factory -- run examples/studio.json --fixture` completed with real SiteProbe and Lens checks, repaired five findings and recorded zero provider calls. `git diff --check` passed.
