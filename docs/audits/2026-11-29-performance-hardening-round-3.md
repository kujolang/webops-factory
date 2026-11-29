# WebOps Factory performance hardening, round three

## Repository and baseline

Branch `main` in `kujolang/webops-factory`. Baseline `fa669512d654218dc27fb8395a1be7c86e829694`. Implementation `8361b0b8bf61c728a78caed1442e42432dfe3fe4`.

Local static website audit and bounded repairs with SiteProbe and Lens evidence.

The preceding main revision passed the full repository verification. Its focused checks were repeated before the third pass.

## Finding and change

| ID | Priority | Finding | Implemented |
| --- | --- | --- | --- |
| PERF-3 | P1 | Every repeated navigation link within one HTML page performed the same URL and filesystem resolution work during the audit. | Memoize the broken-link result per exact href within each page, then emit a finding at every broken occurrence. |

## Measurement

The same macOS x86-64 host ran both revisions with Node 26.12.1 and Python 3.10.5.

Seven alternating audits per revision used 24 pages with 144 links each and six recurring destinations. All 1,728 ordered findings matched exactly. Median 1,465.3 ms (range 1,248.9–1,754.0 ms) before and 211.6 ms (range 189.8–290.5 ms) after. The benchmark excludes provider and browser time.

## Compatibility and security

Relative links remain scoped to their page. Findings retain source-byte identity, tag offsets, IDs and order. Each new audit resolves targets afresh. Repair operations and provider request formats remain compatible.

Existing dependency pins, environment variables, configuration and sibling contracts remain compatible.

## Audit scope

| Checklist phases | Evidence |
| --- | --- |
| 0, 10, 11 | Repository instructions, prior audits, runtime source, public contracts, package pins and CI. |
| 2, 3, 4, 16 | Repeated work and allocations in the affected execution path. Retained distinct authority and integrity checks. |
| 5, 6, 15 | Reviewed source snapshots, audit path resolution, parser offsets, deterministic repair validation, source context reuse, and real SiteProbe and Lens stage checks. |
| 7, 8, 9 | Checked the affected failure paths, byte identity, resource ceilings and relevant locking or state assumptions. |
| 1, 12, 13, 14, 17, 18 | Prior exact baseline and rerun coverage, targeted regression tests and equivalent measured workloads. |

## Verification

A fixture verifies one resolution per href per page, context-dependent relative links, every broken-link occurrence, and a fresh result after creating a destination. The real-tool offline fixture repaired all five findings and made zero provider calls.

Commands include `npm run verify`, `npm run factory -- run examples/studio.json --fixture`, `python3 scripts/check_docs.py`, and `git diff --check`.
