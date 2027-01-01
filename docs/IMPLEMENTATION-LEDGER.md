# Upgrade ledger and integration audit

A · Frozen scope in config/acceptance.json at c236860 baseline. Node 26.12.1, Python 3.10, macOS x86_64. 27 tests and 19 link checks passed. The imported live demo is historical. Fresh Studio fixture took 8.943 seconds, five repairs, three pages, no provider, package 5b0793b3396af176f0899822788f20d0324cca4f8d81f3b04b4355fd7cc2d8ef. Compare deterministic audit medians with scripts/benchmark.py and docs/baseline.json. Target 20% improvement in navigation. Investigate >10% regression. Keep finding digests equal.

| Component | Pin → upstream HEAD at discovery | Owner and adoption |
|---|---|---|
| SiteProbe | 957ce6b → aeafa2f | Retain verified crawl and pages.jsonl |
| Lens | 9104964 → c84be18 | Retain desktop/mobile browser artifacts and exit threshold |
| kujo-agents | a7e9d02 → 76cf167 | Read contracts, three scoped proposal roles and independent Site QA |
| kujo-workflows | d766eae → 3bc537d | Exercise fixtures, adapt local branches only. Dashboard is a Python application |
| ContentGraph | ce4ff66 | Add offline graph and orphan evidence |
| SearchBridge | bc8295f | Import search-performance rows only. No connector installed |

Keep the existing pins to preserve demo compatibility. See sources.lock.json for exact revisions. The factory maps Spec to the frozen plan, Dispatch to local stage control, Eval to deterministic checks and RunLedger to immutable packets. No additional service is installed. The controller alone writes candidates. Agents own proposed values. Humans own acceptance. OBSERVE and PROPOSE stop before ACT. No publication. Fixture success is upstream compatibility evidence only.
