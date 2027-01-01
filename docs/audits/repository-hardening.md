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

## Post-qualification pass · 2026-12-31

Repository kujolang/webops-factory on main. Clean starting point d69eda6ee7992eba108f7419e0c128e1970336fb. Verified implementation through 175bd3d0154d5cad45eb712cd40af5bd4abe04fa. The following evidence concerns the static export controller, comparison and operator surfaces. The sections above describe earlier phases.

### High-confidence findings

| ID | Priority | Area | Finding and evidence | Action | Status |
|---|---|---|---|---|---|
| H1 | P1 | Static observations | Two parsers and a second destination lookup loop repeated work for every query variant. | Share per-page audit inputs and the destination map in siteops and observations. Track occurrences and defer fragment checks until all IDs are known. | Fixed |
| H2 | P0 | CI comparison | A disappearing clean page and new browser failures could both produce a quiet result because only static finding identities were compared. | Compare page sets, crawl and rendered coverage, viewport failures and the earlier policy. Expose results through CLI and MCP. | Fixed |
| H3 | P1 | MCP output | A page with 2,500 skipped URLs exceeded the response cap even when requested alone. | Keep counts, paths and screenshot hashes for large rows. Preserve full evidence on disk and paginate by escaped size and row count. | Fixed |
| H4 | P0 | Recovery | An interrupted inspection could resume against a different export. A fixture could enter the authored revision branch. | Check the parent inventory under the site lock before allocating another ID. Reuse the verified temporary snapshot. Require a new authored mission for fixture work. | Fixed |
| H5 | P1 | Review state | A failed decision copy could leave a visible child before sealing. | Stage the copy out of history, verify the child and rename it into place. The offline simulation now injects a failed seal. | Fixed |
| H6 | P1 | Qualification | Reindexed records could reuse run IDs, omit scenarios or reference a floor check from another run. | Require distinct receipts, expected outcomes and live floor identity. Retain the manual evidence review and checksum gate. | Fixed |

### Compatibility and scope

Phases 0–2 reviewed CLI, installation, baseline tests and duplicate work. Phases 3–6 covered runtime, memory lifetime, context and output. Analysis keeps page-local destination tables and pending fragment checks instead of every link. Patch assembly joins the output once. Peak memory and provider token differences were not measured.

Phases 7–10 covered errors, integrity, writer locks and API contracts. Comparison now returns 2 for coverage loss or incompatible policies, including the optional earlier baseline, and 1 for new failed browser checks. Successful small MCP responses retain their shape. Large browser records use summaryOnly and counts. Clients must follow nextOffset. No new effect, provider, repair operation, environment variable, packet schema or permission was added. Review and resume on old controller revisions still require a fresh mission. Packets remain unsigned local evidence.

Phases 11–16 reviewed dependency pins, test gaps, CI, documentation, skill routing and legacy compatibility. The five MCP tools keep the same 1,410-byte registration result with default JSON encoding. Provider role prompts and the legacy runner are unchanged. No new package, cross-repository change or unused compatibility removal was required. There is no separate compilation or type-check target in package.json. Tests cover shared parsing and per-occurrence evidence, CI results, MCP byte pagination, retry lineage and inconsistent receipts. Use the operator handbook for the changed behavior.

### Measurements and verification · phases 17–18

Reproduce with python3 scripts/benchmark-observations.py CHECKOUT for the baseline and current checkout. This measures the complete static observation function with 24 pages, 80 query variants per page, fragment checks and one missing link per page. It excludes browser time. Compare the complete report digest before interpreting timing. The earlier table measures only the narrower audit function.

On Intel macOS with Python 3.10, exclude the first run. Five warm samples in milliseconds were 1009.97, 979.98, 968.86, 916.76 and 935.23 before and 93.64, 98.56, 101.79, 92.59 and 95.92 after. Median time fell from 968.86 to 95.92 ms (90.1%). Both reports hashed to 3c159f5a60b1e14f86000538066e738263bf3b0d8abf68e9d9cf5ada6dd39d5c. The first paired measurement was 713.86 to 77.66 ms. Timings vary with host load. The test gate checks parser and resolution counts instead of wall time.

The retained Studio evidence response was 1,346 bytes before and after. Adding 2,500 synthetic skipped URLs to the desktop homepage in memory changed the result from an oversized-response error to a 1,332-byte summary. The original report was untouched. Encoded output size is measured in bytes, without estimating token savings.

Local checks passed with npm run verify (41 tests before and 48 after), python3 scripts/qualify.py, python3 scripts/verify-evidence.py, npm run verify:floor against a private loopback server, python3 scripts/benchmark.py . (five matching output digests), python3 -m compileall -q src and python3 scripts/live_receipt.py .runtime/runs/20270101T013119Z-c0919583. The retained live receipt matched every field returned by the verifier. No new model calls. The release gate uses python3 scripts/readiness.py after the evidence refresh. Future changes should rerun affected scenarios and compare the receipts before updating any build or evidence digest. No open P0 or P1 from this pass. Timing outside the measured fixture and behavior on external MCP hosts remain unmeasured.
