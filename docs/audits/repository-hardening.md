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

## Second follow-up · 2026-12-31 Detroit

webops-factory main · ea5ff32ca829bf5117c82a80a6d3edf876952cd0 through 523eabf9d988a4fb1db76aa9c6fc5060a058141d. Fix mode. Scope covers the local v2 lifecycle and floor.

| ID | Priority | Area | Finding and evidence | Action | Status |
|---|---|---|---|---|---|
| L1 | P2 | Preview | Loopback teardown incurred the default half-second poll even after one GET. | Poll every 50 ms and join the worker on exit. Test early exit. | Fixed |
| L2 | P1 | Cancellation | A request during inspection could leave later tools running. See test_cancellation_between_tools. | Save initial counts and check cancellation at tool boundaries. | Fixed |
| L3 | P1 | Status | A running mission lacked a sealed receipt. Local lookup could also mismatch the directory ID. | Return provisional counts with null packet for running state. Reject mismatched identities. Both cases have lifecycle tests. | Fixed |
| L4 | P1 | Export | Copy failure left an incomplete destination that prevented retry. | Stage alongside destination, compare full receipt and rename. Inject failure and retry in test_failed_export_is_retryable. | Fixed |
| L5 | P1 | Evidence | Re-sealed counts or route records could disagree with reports. | Reconcile scope, edits, totals, rendering and screenshots. Exercise altered copies in qualification and lifecycle tests. | Fixed |
| L6 | P1 | Floor | Empty history left stale results and the old signature prevented restoration. | Clear evidence on selection, empty history or error. Queue overlapping polls. Playwright checks populated, empty and restored history in CI. | Fixed |

### Coverage and limits · phases 0–16

0–2 checked baseline behavior, public entry points and repeated packet walks. 3–6 measured worker lifetime and verification, consolidated inventory traversal and checked status payload size implications. No memory, CPU or provider-token savings claimed. 7–10 reviewed interruption, staging cleanup, identity, concurrency and CLI/MCP compatibility. Cancellation does not terminate a tool in flight. Local checks establish consistency only. 11–16 covered unchanged dependencies, regression coverage, CI, operator instructions, skill entry points and compatibility. All 38 pre-pass v2 packets verified. No schema, dependency, repair operation, role prompt or cross-repository change was needed. Existing controller revision rules still apply.

### Measurements and verification · phases 17–18

From the same repository root run python3 scripts/benchmark-lifecycle.py CHECKOUT PACKET_DIRECTORY once per source revision. Use the same Studio index and retained 136-file packet. On macOS x86_64 Python 3.10, discard the first of eight runs. The seven warm loopback samples including GET, byte comparison and shutdown ranged from 503.33 to 507.54 ms before and 53.20 to 55.84 ms after. Medians were 503.95 and 54.40 ms. This measures one preview session, not a whole mission.

Packet verification medians were 22.84 and 23.75 ms with overlapping ranges of 20.29–29.82 and 22.24–27.15 ms. A repeat measured 25.15 ms. No speedup established for verification with extra consistency checks. The digest stayed 995a123bd5bea80a8db0ed82c9ad08b67d063d8a20d73df05cbe16d2b2365cd9.

npm run verify passed 54 tests, the legacy demo and 24 Markdown link checks. Python compileall and targeted Ruff F checks passed. scripts/qualify.py and scripts/verify-evidence.py passed eight offline outcomes and CLI/MCP comparisons. Recovery and decision simulation passed. npm run verify:floor and node tests/floor-history.mjs passed separately. scripts/live_receipt.py rechecked the retained Studio receipt offline. No new provider call, owner decision or publication. See the acceptance index for historical platform and live evidence.

## Performance follow-up · 2026-12-31 Detroit

Fix mode on webops-factory main from c870054d38811689dca26ad28145a2a9a47ae851 through e414c331c85f8a372c7d6f0e036cda1572d582bc. Scope was local performance. The starting npm run verify passed 54 tests.

| ID | Priority | Area | Finding and evidence | Action | Status |
|---|---|---|---|---|---|
| P1a | P1 | Browser time | The earlier owner inspection spent 3.30, 3.08 and 3.18 seconds on three serial Lens checks. SiteProbe crawl and verification took 0.21 seconds combined. | Share a preview, reuse common Lens and crawl commands, execute browser tools in pairs. | Fixed, high confidence on Studio |
| P1b | P1 | Polling | Each of 200 state reads resolved the same parent paths again. | Use descriptor-relative reads under one directory per poll. Read current bytes without caching. | Fixed, high confidence on local disk |

### Scope and tradeoffs · phases 0–16

0–2 reviewed the operator workflow, prior receipts, baseline and duplicated Lens arguments. 3–6 measured observation time and the history path used by the floor, CLI and MCP. Each observation now allows two browser commands at once. Peak CPU and memory may rise and were not measured. Existing byte limits apply per command. No additional calls, retries, handoff content, MCP schemas or command output were introduced. No token savings claimed.

7–10 reviewed errors, cancellation, local file handling, ordering and compatibility. Each pair finishes before the next dispatch. On error the controller waits for the sibling before closing the server. A tool already running may complete after cancellation. Separate receipts and deterministic route order remain. The history reader retains the POSIX platform requirement and closes descriptors on exit. 11–16 reviewed dependencies, tests, CI, operator documentation, skill entry points and redundant work. No new dependency, external repository change, provider change or repair expansion. The legacy runner keeps sequential commands. Existing packet revision rules still apply.

### Matched samples · phases 17–18

On macOS x86_64 with Python 3.10, run each command from the installed repository root with CHECKOUT pointing first to the baseline source and then to the current source. Both use the same installed tools and fixture. Exclude the first iteration in each process. No timing threshold is imposed on shared CI runners.

- python3 scripts/benchmark-routes.py CHECKOUT measures mission.observe on the three Studio pages, including crawl verification, desktop and mobile Lens evidence, journey checks and graph construction. Warm times were 12.006, 10.405 and 11.444 seconds before and 7.269, 7.717 and 7.049 after. Median fell 36.5% from 11.444 to 7.269 seconds. All eight reports including screenshot hashes matched at 7a62f8679b9f9eab3049a9948076597f063cb2ed298ffe60071dfd9b0350e643 after normalizing ephemeral ports and omitting port-dependent graph node IDs. An earlier exploratory digest included these IDs and varied between launches. This measures one observation, excluding model time, repairs and packaging.
- python3 scripts/history-benchmark.py CHECKOUT measures 200 retained states. Warm reads were 85.186, 82.406, 88.046, 80.162 and 85.116 ms before and 22.080, 26.171, 21.145, 23.926 and 22.222 ms after. Median fell 73.9% from 85.116 to 22.222 ms. Both outputs hashed to d956f6970ba6da841b296df800ad858912c00e8cfd9baa691316dc2d683450b0. Network and DOM time are outside this measurement.

npm run verify passed 58 tests, the original package and 24 Markdown link checks. New tests exercise overlapping work, ordered results, failure and cancellation boundaries, updated history, links and size limits. python3 -m compileall -q src and ruff check --select F src/mission.py src/factory.py tests/test_lifecycle.py scripts/benchmark-routes.py passed.

python3 scripts/qualify.py, python3 scripts/verify-evidence.py, npm run verify:floor and node tests/floor-history.mjs passed on the eight refreshed offline cases and retained floor evidence. python3 scripts/live_receipt.py PACKET_DIRECTORY matched the original W11 receipt offline. No new provider calls or owner decisions.

## Peak memory follow-up · 2026-12-31 Detroit

Fix mode on webops-factory main from 819ca91284776a1385a4b2d8038a30826ba7a645 through 64ce17205f867755e145f2843fa21a8cd5252259. The starting npm run verify passed 58 tests. Scope was local peak memory and remaining performance costs.

| ID | Priority | Area | Evidence | Action | Status |
|---|---|---|---|---|---|
| M1 | P1 | Static parser | The previous page's parser survived into the next parse. Layout elements, closing tags and all line offsets accumulated. | Limit parser lifetime to one page, keep audit elements and fragment targets, and advance a newline iterator for exact offsets. | Fixed, high confidence on dense input |
| M2 | P1 | Crawl receipts | Observation retained the JSONL text, split lines and decoded page metadata. Graph filtering rebuilt the page set for each candidate. | Stream successful routes, reuse the page set and normalize each candidate once. | Fixed, high confidence on large receipts |
| M3 | P1 | Browser peak | Two overlapping checks approached 1 GiB summed RSS on Studio. | Add a single-worker option with identical checks and no concurrency when selected. | Mitigated, measured on local Chromium |

### Scope and limits · phases 0–16

0–2 covered source and fixture limits, baseline, static and browser entry points. 3–6 measured separate controller and process-tree peaks. The report still scales with retained findings, IDs and pending fragment checks. Peak parse memory depends on the largest page and relevant tag count. The JSONL reader holds individual records, including long lines. Provider inputs, role registration, result sizes and retry policy remain unchanged. No token saving claimed.

7–10 reviewed error propagation, source position fidelity, cancellation and ordering. The low-memory path executes the same jobs in order and stops on the first failure. The existing paired default is retained for throughput. One worker limits concurrency per observation, not across all operator processes. The setting grants no additional effects. 11–16 covered dependencies, regression coverage, CI, docs, operator instructions and reuse. The browser measurement alone uses optional psutil 7.0.0. No runtime install, external repository, repair operation, schema, prompt or provider change. Regression tests check retained tags, exact offsets, malformed records, worker limits and early exit without machine-specific timing gates.

### Matched measurements · phases 17–18

Run python3 scripts/benchmark-memory.py CHECKOUT MODE from the installed root with the baseline and current source directories. Measurements used macOS x86_64 and Python 3.10. Controller modes take the median of three fresh-process peak RSS values after one discarded sample. Times exclude fixture construction. Memory is the worker's lifetime high-water mark through report creation. Inspect digests before comparing runs.

| Mode and workload | Earlier peak MiB | Current peak MiB | Median elapsed before → after |
|---|---:|---:|---:|
| static · three pages, 48,000 layout pairs | 78.805 | 14.199 | 2.543 → 1.824 s |
| crawl · 30 synthetic records with 300 KB text each, external tools stubbed | 50.590 | 18.418 | 82 → 39 ms |
| browser · real Studio observation, paired default | 995.2 | 996.0 | 7.984 → 7.672 s |
| browser · WEBOPS_BROWSER_WORKERS=1 on current code | — | 520.1 | 12.567 s |

Static warm peaks ranged from 78.457–79.055 to 14.160–14.242 MiB. Report digest 861bf8378f49ee01fe07c2e3c5031d686b576a937e16a7f2f547f2b9976cf2eb matched. Crawl peaks ranged from 50.555–50.832 to 17.785–18.613 MiB. Digest 7af57b6ce7bafff8787d9bb13db9327b56e6158348e465cecd9429cc1f6464a4 matched. The existing python3 scripts/benchmark-observations.py CHECKOUT link-heavy workload retained its digest with warm medians of 105.55 and 102.26 ms. Small timing differences can reflect system load.

Browser mode samples the benchmark and descendants with a 50 ms sleep between samples. Each peak is the maximum sum over four observations. The sum can double-count shared pages and miss short peaks. It is not a physical memory requirement. Paired peak was effectively unchanged. One worker reduced sampled peak by 47.8% against the current default and took 63.8% longer. All normalized results matched 7a62f8679b9f9eab3049a9948076597f063cb2ed298ffe60071dfd9b0350e643 including desktop and mobile screenshot hashes. These numbers exclude live provider execution.

npm run verify passed 63 tests, the legacy package and 24 Markdown link checks. WEBOPS_BROWSER_WORKERS=1 python3 -m unittest discover -s tests -p 'test_*.py' passed 63 tests. python3 -m compileall -q src and ruff check --select F src/siteops.py src/mission.py tests/test_memory.py tests/test_lifecycle.py scripts/benchmark-memory.py passed.

WEBOPS_BROWSER_WORKERS=1 python3 scripts/qualify.py passed all eight local outcomes plus recovery and simulated decisions. python3 scripts/verify-evidence.py, npm run verify:floor and node tests/floor-history.mjs passed. python3 scripts/live_receipt.py PACKET_DIRECTORY matched the original W11 evidence offline. No new provider calls, owner decisions or publication.

## Report memory and search performance · 2026-12-31 Detroit

Fix mode on webops-factory main from 4ae66648844dbdd97db052e2d101279f6f7d0f02 through cb7168e8e110f395755d37066d8d08bdaa3dc4ca. Scope was local report generation and repeated SearchBridge measurements. The baseline npm run verify passed 63 tests.

| ID | Priority | Area | Finding and evidence | Action | Status |
|---|---|---|---|---|---|
| R1 | P1 | Report memory | Pretty printing materialized all encoder tokens and the complete output string before writing. Large receipts drove peak process RSS above 86 MiB. | Write groups of 2,048 tokens to the temporary file and replace only after encoding succeeds. Test byte parity and late failure. | Fixed, high confidence on measured fixture |
| R2 | P1 | Search priority | Repeated rows scanned the page list and parsed the same URLs across dates and dimensions. | Index imported pages, reuse only successful resolutions locally, avoid temporary concatenated lists and sort the queue in place. | Fixed, high confidence on repeated URLs |

### Scope and tradeoffs · phases 0–16

0–2 reviewed the shared writer, imported search data, baseline and duplicate allocations. 3–6 measured time, peak resident memory and output equivalence. Full Python report objects and individual JSON strings can still be large. Token grouping bounds the number of encoder fragments per write, not their bytes. No model context, registration, retries, tool receipts or provider usage changed.

7–10 reviewed partial writes, cancellation cleanup, ordering, property separation, row validation and stable priority ties. The writer preserves atomic replacement, the final JSON newline and raw text semantics. A late encoder error leaves the prior receipt intact. Cached matches expire at the end of prioritization and their count cannot exceed the imported page count. Repeated clicks still accumulate. Unmatched and ambiguous rows remain separate. 11–16 reviewed tests, build, CI, operator effects, docs and dependencies. No new dependency, cross-repository change, installation step, public API, CLI flag or repair change. Existing test discovery includes the new behavior checks.

### Matched measurements · phases 17–18

From the installed repository root, run python3 scripts/benchmark-memory.py CHECKOUT reports and python3 scripts/benchmark-memory.py CHECKOUT search for each revision. macOS x86_64, Python 3.10, four fresh workers per case. Discard the first and report the median of the remaining three lifetime peak RSS readings. Elapsed time excludes fixture creation and digest calculation.

- The reports fixture analyzes 8,000 missing links with Unicode attributes, prioritizes findings and writes both JSON files. Peak RSS was 90.535, 86.945 and 90.422 MiB before and 30.109, 30.598 and 30.555 MiB after. Median dropped 66.2% from 90.422 to 30.555 MiB. Median time moved from 1.116 to 1.014 seconds with overlapping ranges. The digest of both file hashes stayed 0dfd51ef7eb95cc7a1bbabd7db06317494cc5db1949ffb5bb1d22205dc7f3a65.
- The search fixture prioritizes 480 pages using 9,000 synthetic rows. Times were 136, 142 and 120 ms before and 11, 11 and 12 ms after. Median fell 91.9% from 136 to 11 ms. Peak RSS medians were 15.688 and 15.867 MiB. The lookup tables use some memory. Report digest stayed a5871c55e6493412713819baf6029310f5bfe6547ac288520a30b271d64d39d2. Reuse depends on repeated page URLs. Neither benchmark measures total browser or live mission cost.

npm run verify passed 66 tests, the legacy package and 24 Markdown link checks. python3 -m compileall -q src and ruff check --select F src/observations.py src/siteops.py scripts/benchmark-memory.py tests/test_report_costs.py passed.

python3 scripts/qualify.py, python3 scripts/verify-evidence.py, npm run verify:floor and node tests/floor-history.mjs passed. All eight offline outcomes, recovery and simulated decisions were refreshed with default workers. python3 scripts/live_receipt.py PACKET_DIRECTORY matched retained W11 evidence offline. No new provider calls or owner decisions.

## Verified comparison and pagination · 2026-12-31 Detroit

Fix mode on webops-factory main from 5bb8c50ee767bda7974c2e17015eec80c401b11b through d51267cdbcb647f23085fb4744e1060aaea04f8e. Scope was repeated reads and memory during comparisons. The baseline npm run verify passed 66 tests.

| ID | Priority | Area | Finding and evidence | Action | Status |
|---|---|---|---|---|---|
| C1 | P1 | Packet comparison | The reader reopened state and report JSON after verification and held full reports across snapshots, including tag markup and priority lists. | Return the verified report to requesting readers. Retain only comparison fields between loads and iterate findings and advisories without concatenation. | Fixed, high confidence on three snapshots |
| C2 | P1 | MCP | The response builder copied all 50,000 changes before slicing a 20-row page. | Count groups and copy intersecting slices only. Retain the escaped byte budget. | Fixed, high confidence on late pages |

### Scope and limits · phases 0–16

0–2 traced CLI and MCP reads, established the test baseline and confirmed duplicate decoding. 3–6 measured elapsed time and peak memory separately for a verified comparison and its pagination step. The full comparison still scales with change count. Each request still checks all packet bytes and recalculates the comparison. No registration, model context, provider execution, retry or token budget change.

7–10 reviewed ordering, error handling, integrity checks and compatibility. Ordinary verifier calls still return a receipt. A report is returned only after packet verification succeeds. Local identity checks and blocked or cancelled status refusal remain. Tests cover fresh reads after drift, inconsistent re-sealed counts, acknowledgments, recurrence, coverage groups, late pages and byte-limited continuation. 11–16 covered CI discovery, dependency pins, documentation, skill behavior and unused copies. No additional dependency, schema change, repair change or cross-repository work. No machine-specific timing gate.

### Matched measurements · phases 17–18

Run the following scripts from the installed repository root with CHECKOUT pointing to each revision's source tree. Measurements used macOS x86_64 and Python 3.10. Both scripts discard the first timing sample.

- python3 scripts/benchmark-comparison.py CHECKOUT prepares three sealed synthetic inspections with 5,000 findings each, then runs verification and comparison in fresh processes. Warm times were 0.532, 0.526 and 0.576 seconds before and 0.362, 0.424 and 0.751 seconds after. Median fell 20.3% from 532 to 424 ms. An earlier exploratory pair measured 1.650 and 0.837 seconds. Timing varied substantially with machine load. Warm process peak RSS readings were 78.707, 79.152 and 79.215 MiB before and 58.590, 58.688 and 59.785 MiB after. Median fell 25.9% from 79.152 to 58.688 MiB. The comparison digest stayed 5184bf181a3011968c2b4099a5fd1978da1332b497520d509389e32809ce29bf. Synthetic browser artifacts exercise packet structure only.
- python3 scripts/benchmark-pagination.py CHECKOUT measures the MCP response builder at offset 49,980 over a precomputed 50,000-change result. Median of five warm calls fell from 27.869 to 0.114 ms. A separate tracemalloc sample showed peak Python allocations during that call falling from 12,034,057 to 6,845 bytes. This excludes input construction, packet verification, comparison and transport. The page digest stayed abedaae8c63f7e9a97b43aed1b2beddc1790b0c2178117b8155b7edfdd581870.

npm run verify passed 70 tests, the legacy package and 24 Markdown link checks. python3 -m compileall -q src and ruff check --select F src/observations.py src/operator_cli.py src/packet.py src/reader.py tests/test_comparison_costs.py scripts/benchmark-comparison.py scripts/benchmark-pagination.py passed.

python3 scripts/qualify.py, python3 scripts/verify-evidence.py, npm run verify:floor and node tests/floor-history.mjs passed. All eight offline outcomes, recovery and simulated decisions were refreshed. python3 scripts/live_receipt.py PACKET_DIRECTORY matched the original W11 receipt offline. No additional provider calls, owner decisions or publication.
