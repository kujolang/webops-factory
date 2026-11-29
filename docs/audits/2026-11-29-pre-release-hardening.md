# WebOps Factory pre-release hardening

## Repository and baseline

Branch `main` in `kujolang/webops-factory`. Baseline `b46893a7200dc407583f873b565e9e2baad8f0f3`. Implementation `8dddade1fea522bf1c8effd77216aeccc5522f25`.

Local static-site auditing and bounded repair with native SiteProbe and Lens verification.

The previous exact main revision passed its repository and CI checks. The new regression reproduced the issue on that revision before implementation.

## Finding and fix

| ID | Priority | Area | Finding | Action | Status |
| --- | --- | --- | --- | --- | --- |
| REL-1 | P0 | Correctness and integrity | The offset calculator used Python splitlines, which counts Unicode separators that HTMLParser treats as content. Findings after those separators could point at the wrong character range and fail repair. | Build line offsets only from LF characters after the existing text-mode newline normalization, matching the parser getpos contract. | Fixed |

A fixture combines CRLF, a Unicode line separator and next-line character before an image. Baseline application rejects the finding as stale. The fixed audit and application preserve the characters and produce zero remaining findings.

## Compatibility and security

Finding IDs, captured original bytes, supported repair types, proposal contracts and release authority remain compatible. The coordinate correction applies to both opening and closing tags.

Existing dependency versions, configuration and environment variables remain compatible.

## Audit scope

| Checklist phases | Evidence |
| --- | --- |
| 0, 10, 11 | Repository instructions, previous performance audits, actual entry points, public contracts, dependency pins and existing CI. |
| 2, 3, 4, 16 | Reviewed the affected path for duplicate work, retained buffers and intentional validation. Timing and memory were outside this correctness change. |
| 5, 6, 15 | Reviewed intake file identity, parser positions, HTML boundary checks, before and after evidence, request scopes, raw source verification and independent browser/tool receipts. |
| 7, 8, 9 | Reviewed the affected trust boundary, failure propagation and state or byte identity guarantees. |
| 1, 12, 13, 14, 17, 18 | Reproduced on baseline, implemented a narrow fix, checked normal and rejected paths, and reran applicable verification. |

## Cross-repository and release qualification

Existing sibling interfaces and pinned dependency contracts remain compatible. No new cross-repository dependency was introduced.

The evidence in this report covers deterministic and local qualification. Provider-backed mission qualification is a separate release activity.

## Verification

`npm run verify` passed 27 tests and Markdown checks. `npm run factory -- run examples/studio.json --fixture` passed native SiteProbe and Lens checks, repaired five findings and made zero provider calls. `python3 scripts/check_docs.py` and `git diff --check` passed.
