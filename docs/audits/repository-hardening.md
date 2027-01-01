# WebOps preview hardening and benchmarks

Baseline c236860. Implementation 5bb25fa. High-confidence findings below were reproduced on the included exports or isolated tests. No other repository was modified.

## First pass · owner journey

- P1 · Repair offsets used normalized text and rebuilt whole tags. Preserve raw offsets and replace only the selected attribute. The CRLF/BOM fixture and independent git apply checks cover byte equality.
- P1 · The earlier qualification run 53067489034 failed on a non-homepage route. Lens classified removed.html as a destructive path and skipped it. Preserve the tool receipt. An independent Playwright check of the disposable loopback preview now records this missing link on both viewports. It never targets the actual public site.
- P1 · Homepage-only evidence missed changed destinations. Retain per-route screenshot digests and browser outcomes for the homepage, declared routes, edited pages and corrected destinations.
- P2 · Repeated local query variants triggered repeated filesystem checks. One cache per page now shares only the destination lookup. The finding retains each original URL and occurrence.

## Second pass · independent checkout and evidence

- P0 · Review decisions needed binding to the current owner input and exact implementation. Recheck the complete source and toolchain at decision time. A changed packet, fixture verdict, stale identity or superseded decision cannot advance. Require complete tree membership and verify screenshot hashes.
- P1 · Interrupted runs could be left running. Check the writer lock, retain the incomplete attempt, and resume only offline work. Reject a second continuation. Test cancellation, retried failures, stale parent checks and an unsealed checkpoint.
- P1 · Prevent out-of-scope provider calls, enforce byte and subprocess deadlines, cap output during reads and prevent exports into the source directory. Role contexts select pages by assignment. Preserve uncertainty and charge unknown amounts as unknown. No external service was invoked in these tests.

## Matched audit measurements

Use python3 scripts/benchmark.py CHECKOUT against the historical and updated trees on the same host. See [baseline](../baseline.json) and [after](../optimized.json). Python 3.10 on macOS Intel. One cold run and five timed warm calls per input. The retained RSS is a cumulative process high-water mark. Timings cover static audit only. All five finding digests agree.

| Input | Before median ms | After median ms |
|---|---:|---:|
| No-op | 0.860 | 0.410 |
| 35 pages | 35.805 | 25.652 |
| Navigation, 24 × 80 | 662.154 | 70.565 |
| Near-limit, 119 × 40 | 1582.422 | 212.908 |
| One changed page | 31.848 | 23.607 |

Navigation median fell 89.3%. The 200-state list benchmark (python3 scripts/history-benchmark.py CHECKOUT) returned the same state digest. Its five warm reads ranged from 114.532 to 121.563 ms before and 97.957 to 140.220 ms after. Medians were 116.353 and 101.207 ms. Treat list timing as noisy. The expanded workflow performs additional browser work and takes longer than the original Studio runner. No end-to-end speedup, provider cost or token reduction is claimed.

## Coverage and limitations

Phases 0–2 covered contracts, baseline and modular ownership. Phases 3–6 measured time, output, memory and context boundaries. Phases 7–11 covered error status, static preview restrictions, per-site locking, v1 compatibility and pins. Phases 12–16 added regressions, CI, operator instructions and bounded MCP reads. Kept the legacy runner for compatibility. Phases 17–18 implemented the changes and reran the checks in [qualification](../QUALIFICATION.md).

No upstream change is needed for the local check. The first authorized Studio attempt stopped before its first proposal. The separately authorized clean retry closed P1 with four verified role receipts and an independent pass. P2 limitations include full offline replay time, no shared multi-user authentication, no cryptographic signature, and human interpretation of screenshot changes. WSL and third-party MCP hosts were not qualified.
