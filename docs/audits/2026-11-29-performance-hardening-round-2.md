# WebOps Factory performance hardening, round two

## Repository and baseline

Branch `main` in `kujolang/webops-factory`. Baseline `2fc1859a82e46bf408aa13ccd2a128358b1fcad6`. Verified implementation `99fff439ab97a057b29557443a97319a3adb1f3b`.

Bounded local static-site audits and typed repairs verified with SiteProbe, Lens and independent review.

The previous main SHA passed 23 tests and Markdown checks. A second-pass baseline run under overlapping suites hit a loopback fixture timeout.

## Finding and change

| ID | Priority | Finding | Implemented |
| --- | --- | --- | --- |
| PERF-2 | P2 | The controller traversed and reread the captured HTML and SVG for each specialist and again for review. The live proposal transport serialized the same request twice. | Build one source context bound to intake hashes and reuse it across the three specialist paths and independent review. Reuse the checked JSON string for provider stdin. Reject drift in the snapshot before diff construction. |

## Measurement

The same macOS x86-64 host ran before and after workloads using Node 26.12.1 and Python 3.10.5.

Seven alternating iterations per revision assembled site context from 90 HTML pages and 20 small SVGs across four consumers. All four context values matched between revisions. The median moved from 274.3 ms (range 237.0–370.7 ms) to 73.9 ms (range 43.6–144.9 ms). This fixture excludes provider time and tool startup.

## Compatibility and security

Specialist and review request fields, serialized stdin, asset names and repair authority remain compatible. Snapshot digest checks bind reused context to intake.

Existing dependency pins, environment settings and sibling contracts remain compatible.

## Audit scope

| Checklist phases | Evidence |
| --- | --- |
| 0, 10, 11 | Repository instructions, architecture and primary code paths, prior audit, npm or native source pins, and the existing verification workflow. |
| 2, 3, 4, 16 | Inspected repeated work and resource cost in the affected path. Kept deterministic evidence and public handlers used by existing runs. |
| 5, 6, 15 | Read model proposals, stage ordering, output caps, path checks, SiteProbe and Lens receipts, package checks and source pins. Context bytes sent to each role remain equivalent, so this benchmark measures local traversal and allocation. |
| 7, 8, 9 | Inspected failure behavior, resource bounds and the authority and byte-binding checks described above. |
| 1, 12, 13, 14, 17, 18 | Baseline and equivalent fixtures, focused implementation, regression and repository verification. Measurements use offline fixtures. |

## Verification

The controller regression exercises all proposal roles and review with equivalent evidence and one context build. Existing cases cover safe repairs, hashing, preview and package drift.

Passed `python3 -m unittest discover -s tests -p test_factory.py` and `npm run verify`. `git diff --check` passed.

After `npm ci --ignore-scripts --prefer-offline` and `npm_config_prefer_offline=true npm run setup`, `npm run factory -- run examples/studio.json --fixture` passed with real SiteProbe and Lens checks. The scenario repaired five findings, produced a verified local package and made zero provider calls.
