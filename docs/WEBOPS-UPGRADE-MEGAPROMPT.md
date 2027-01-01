# Kujo WebOps Factory upgrade mega prompt

You are the lead engineer for [WebOps Factory](https://github.com/kujolang/webops-factory). Implement and qualify its next substantial release. Give a site owner a useful first audit without an account, an agency a repeatable way to review changes across separate clients, and a maintainer a reliable regression gate for a static export.

Start with one concrete journey. An owner brings a multilingual documentation site. A moved page breaks navigation, one translation lacks metadata, and an illustration needs human explanation. Show exactly what was inspected, propose only supported changes, let the owner supply missing facts, prove the repaired journey on mobile and desktop, and compare the next export with this baseline. The owner should know what changed, what still needs judgment and which files to carry into their usual release process.

This is an implementation assignment. Continue through all six phases with working code, tests, measured results and a release recommendation. Keep the original site untouched. No deployment, production writes, paid calls, account changes, external submissions or background scheduling are authorized by this prompt. Continue independent work when a capability is unavailable.

## 1. Reproduce the baseline and audit reuse

Read AGENTS.md, README.md, SECURITY.md, docs/AGENT-SETUP.md, ARCHITECTURE.md, VERIFICATION.md, portability evidence, performance audits, workflow CI and both lockfiles. Record the starting branch, revision, local changes, platform and versions. Use a separate clean checkout for comparison. Run npm ci, npm run setup, npm run doctor, npm run verify, npm run demo, the Studio fixture, package verification and npm run verify:floor with its documented prerequisites. Distinguish retained evidence from fresh execution.

Recheck this v0.1.1 inventory at c1ac7c6 before designing changes.

| Surface | Existing behavior | Required proof of improvement |
| --- | --- | --- |
| src/siteops.py | Static intake caps 120 files, 8 MB, 4,096 entries and 32 levels. Four finding kinds support repairs. | Exercise limits, nested routes and exact byte preservation. Give larger sites an honest coverage report. |
| src/factory.py | Snapshot, inspect, propose, repair, verify and package run sequentially. SiteProbe uses 30 pages and depth 3. Lens starts at the homepage. | Reconcile imported, crawled and rendered pages. Catch a regression confined to a changed interior page. |
| scripts/propose.mjs | Three possible specialist calls and one separate QA call use tool-free Codex. Requests have a 150 KB context cap. | Minimize context per finding, support abstention and measure calls, bytes and usage. |
| package and verify | v1 checks listed files. Successful candidates stop at approval_required. A revision currently requires another run. | Preserve v1 reading. Add complete, portable evidence for partial, blocked and revised runs. |
| web/index.html and CI | Read-only floor, up to 200 recent runs. CI runs unit and documentation checks. | Demonstrate browser, recovery and acceptance checks outside mocked tests. |

Study [Software Factory](https://github.com/kujolang/software-factory) integration audit, authority map, implementation ledger and release acceptance config. Read the [VideoOps upgrade prompt](https://github.com/kujolang/videoops-factory/blob/main/docs/VIDEOOPS-UPGRADE-MEGAPROMPT.md), qualification, benchmarks and hardening reports. Carry forward their evidence discipline, especially independent review, interrupted retries and matched performance comparisons. Keep installation standalone.

## 2. Map the real WebOps team

Inspect the pinned [kujo-agents](https://github.com/kujolang/kujo-agents/tree/main/webops) README, all six shared 00 documents, catalog and AGENT.md and SKILL.md pairs. Inventory all 28 roles and all 11 webops-* packages in [kujo-workflows](https://github.com/kujolang/kujo-workflows). Compare pins with current upstream. Record revisions, licenses, schemas, tools, effects, tests, drift and adoption decisions. Recount if upstream changed.

Keep peer roles. Metadata Auditor owns title and description proposals, Accessibility Auditor handles image purpose, Link Health Auditor proposes destinations, Site QA Operator independently reviews and WebOps Reporter explains outcomes. Route specialist analysis only when supported by evidence. Each handoff needs a task, allowed finding IDs, evidence references, output schema, uncertainty, rejection reason and next owner. Distinguish deterministic tools, authored values, fixtures and actual role execution.

## 3. Turn canonical workflows into usable missions

Implement site bootstrap, weekly site health comparison on demand, finding-to-fix through candidate review, and a dashboard over retained history. Run the corresponding upstream fixtures and document every adapter difference. Exercise a real local crawl through the factory. Keep the production implementation gate closed. Expose content refresh and search intelligence through evidence imports where supported. Mark remaining workflows individually as available, degraded, deferred or blocked with reasons.

Ship versioned, declarative site profiles for a small business, multilingual docs and editorial archives. Include route rules, locales, priority journeys, exclusions, budgets, approval policy and example evidence. Load relevant skills with checked dependencies. A profile or skill cannot authorize commands, network access or writes.

## 4. Give each decision one owner

Map canonical Spec, Dispatch, Eval and RunLedger responsibilities against existing code before adding dependencies. Keep one authoritative run record. Kujo tools own their receipts. The trusted controller owns intake, IDs, validation, subprocesses, candidate writes and package membership. Reviewers judge meaning. Humans decide whether to accept the exact handoff.

Enforce OBSERVE for analysis and PROPOSE for drafts on disposable copies. Keep ACT unavailable. Document the actual permission at every transition and refuse unsupported requests before spending resources. Never infer a capability from the presence of a binary or a catalog entry.

## 5. Version the mission and evidence contracts

Accept legacy Studio JSON, a validated site profile plus objective, and a plain-language brief with an explicit local source. Preserve the original request and normalize into a reviewable plan with site identity, scope, inputs, budgets, allowed checks, acceptance rules and comparison baseline. Resolve missing consequential facts explicitly. Provide dry-run output before provider calls.

Separate stable finding identity from occurrence, source hash and repair precondition. Track page, locale, kind, element evidence, observed value, expected result, severity, confidence, owner and lineage. Demonstrate that a line insertion keeps the same issue, two identical links remain distinct, and ambiguous moves require reconciliation. Never equate a missing observation with resolution.

## 6. Support repeat visits and honest coverage

Build a per-site history with new, persistent, resolved, regressed, excluded and unobserved findings. Compare like scopes and tool versions. Show policy changes separately. Support time-limited exceptions with reason, owner and expiry. Acknowledge an issue without deleting evidence. Provide a quiet report for unchanged sites and a prioritized queue for changed ones.

Reconcile the intake manifest with reachable URLs, crawl limits, browser targets and actual receipts. Show orphan pages, depth truncation, exclusions and failed checks separately. Add bounded batches for larger read-only inventories while preserving existing repair limits. Reject incomplete repair scope explicitly. Never silently sample a site and claim a complete pass.

## 7. Deliver three working paths

1. **Observe offline.** After setup, inspect an eligible static export without accounts, outside network traffic or model calls. Run real SiteProbe and Lens on the private preview. Produce a navigable report and machine-readable findings even when repairs are impossible.
2. **Repair and review.** Accept owner-authored values keyed by finding ID or authorized specialist proposals. Validate the whole edit set, construct a disposable candidate, recheck it and route it to independent review. Offline work without a reviewer remains review pending.
3. **Compare and prioritize.** Import two verified snapshots plus optional measured evidence. Show a regression introduced on a deep page and a resolved issue. Generate an actionable queue with supporting links and a proposed follow-up mission. Replay without contacting the original site.

Support prebuilt static exports from real documentation and publishing tools within current intake rules. For incompatible exports, explain precisely which input prevented repair. Offer evidence-only import for dynamic sites. Never execute a site's build, server, plugins or scripts.

## 8. Integrate the evidence tools for real

Use [SiteProbe](https://github.com/kujolang/siteprobe) for crawl artifacts and verification and [Lens](https://github.com/kujolang/lens) for rendered evidence. Add a working local [ContentGraph](https://github.com/kujolang/contentgraph) path from verified crawl evidence to an orphan or internal-link recommendation. Import a documented [SearchBridge](https://github.com/kujolang/searchbridge) export with source, property, period, dimensions, freshness and completeness. Prove joins against expected pages, including unmatched and ambiguous URLs. Retain original identifiers.

Use a small redistributable corpus with a known answer. Show how measured traffic changes priority without overriding a serious accessibility problem. Missing analytics means unknown. Explain each ranking factor. Keep synthetic data labeled. No invented traffic, rankings, AI citations, business value or causality. Default to local artifacts. Live connectors require separate authorization and receipts.

## 9. Improve repair quality within the four operations

Keep the allowlist closed. Add read-only findings for duplicate metadata, heading structure, missing fragment targets, canonical conflicts, language declarations, indexability contradictions, schema and internal-link opportunities where the tools support them. Name the evidence and limits of each check. No automatic rewriting of these additional findings.

- Ground titles and descriptions in visible page facts and locale. Test duplicate boilerplate, accented text, right-to-left copy and unsupported claims. Follow [Google title guidance](https://developers.google.com/search/docs/appearance/title-link) without promising a search result.
- Use the [WAI image decision tree](https://www.w3.org/WAI/tutorials/images/decision-tree/). Separate informative, functional, decorative and complex images. Preserve intentional empty alternatives. Require evidence or an owner decision for ambiguous artwork. Never guess from a filename.
- For links, validate destination existence and intended meaning. Test directory indexes, nested relative paths, encoded names, query strings and fragments. A plausible but wrong destination must fail review. Keep unresolved intent open.
- Prove the patch changes only intended spans. Include BOM, CRLF, mixed quoting, entities, repeated tags, multiple edits per file and missing final newline. Replay the exported patch on a clean snapshot and compare every candidate byte. Block ambiguous parsing or overlapping edits.

## 10. Close the verification and review loop

Run deterministic checks first. Compare before and after on the homepage, every changed page, affected destinations and declared journeys at desktop and mobile widths. Check navigation, accessible names, overflow, focus and screenshots using supported tools. Save route-specific failures and visual differences with explanations. Never claim full WCAG conformance from automated checks.

Bind the independent review to exact source, candidate, diff, plan, evidence and review policy digests. Return pass, revise with specific finding-level corrections, or incomplete with missing evidence. A missing reviewer routes the unchanged candidate to capable review. Limit revision cycles to three. Track technical retries separately. Re-run affected checks and invalidate stale decisions after changes. Fixture verdicts can never become real approvals.

Retain the existing zero-supported-findings and Lens gates for approval packages. Partial work may export a clearly distinct diagnostic bundle. Record human acceptance or rejection separately through an explicit local command. Acceptance conveys no deployment rights. Demonstrate rejection, correction, re-review and stale decision refusal.

## 11. Give operators one consistent interface

Keep existing commands working. Add discoverable plan, inspect, compare, propose, review, revise, resume, cancel, export and history operations with stable JSON, documented exit codes and concise human output. Include a CI mode that fails on new in-scope regressions while distinguishing unavailable evidence from a clean result.

Keep the floor read-only. Show a site picker, history, page coverage, before and after screenshots, original and proposed values, evidence, cost, blockers and the next safe command. Test keyboard operation, focus, narrow viewports, long translations, empty history and missing proof. Provide a skill and a bounded read-only MCP interface for status, findings, comparison and evidence summaries. Paginate large results. Verify CLI, floor and MCP against the same retained records.

## 12. Make recovery and export reliable

Persist transitions atomically with parent run, attempt, stage inputs, dependencies, output hashes, tool versions, time, usage and failure category. Lock concurrent writers. Handle interruption mid-stage, cancellation, timeouts, low disk space and restart. Validate the parent before creating a retry. A failed preflight must never become a valid resume point. Reuse only intact compatible work. Never silently repeat an uncertain billable request.

Create a versioned portable bundle with a required inventory for each outcome, complete candidate tree, evidence index, review history and independent offline verification. Test removal, mutation, unexpected files, duplicate paths, changed status and mismatched review. Distinguish integrity from authenticity. Keep private originals local. Give redacted reports their own identity and explicit omissions. Verify imports in a clean directory with no development checkout.

## 13. Protect client data and constrain execution

Preserve static-only intake, loopback preview, restrictive browser policy, tool-free providers and controller-owned edits. Treat site copy, profiles, reports and provider output as data. Keep permissions narrow across subprocesses, temporary storage, logs and exports. Bound bytes while reading, subprocess output while collecting, request sizes after encoding, worker count, artifact retention and disk use. Clean up child processes on cancellation.

Isolate site IDs, history, caches and credentials across clients. Preview exactly which content would leave the machine. Require scoped consent, call and time budgets and a clear stop on exhaustion. Keep provider-free mode usable after setup. Record unavailable usage or price as unknown. Test with synthetic local data and the existing boundary suite. Keep private HTML, screenshots, tokens and account state outside Git.

## 14. Qualify installation and maintenance

Test fresh macOS and Ubuntu installs using locked dependencies outside the monorepo. Check minimum supported Python and Node versions, Kujo binary resolution, exact source revisions, Lens bridge, Chromium, storage and optional capabilities. Explain missing prerequisites in doctor with the next safe command. Keep account login optional for offline tasks.

Exercise interrupted setup, repeated setup, upgrade from v0.1.1, reading the original demo and rollback without losing history. Document WSL separately according to actual evidence. Measure time to first useful report including downloads separately from warm operation. Target five minutes on a stated host and report any miss.

## 15. Measure before tuning

A clean macOS baseline at c1ac7c6 ran the Studio fixture in 20.718 seconds with five repairs across three pages, zero provider calls and 75 verified package files. This single observation excludes installation. The recorded 43.443-second live run used four provider calls. Do not compare those timings as an optimization.

Freeze a benchmark harness before edits. Include Studio, a clean no-op, a deep site beyond the 30-page crawl cap, repeated navigation, a near-limit export, a one-page update and 200 retained runs. Record host, tool versions, input hashes, cold start, warmup, sample counts, median, spread, peak RSS, disk bytes, model context, browser starts and stage timings. Use at least five matched repetitions for local comparisons. Keep live usage separate.

Measure before trying browser reuse, batched checks, smaller role context, bounded parallel proposals, incremental analysis or conditional floor reads. Key reuse by client, bytes, dependency graph, route map, policy and tool versions. Invalidate inbound links when destinations move. Compare incremental results with a clean rebuild. Target a 20% median time or memory improvement on a real bottleneck. Investigate legacy regressions over 10%. Reject improvements bought by reducing coverage, evidence or review quality.

## 16. Maintain an executable acceptance ledger

Create a versioned manifest and readiness command. For each stable ID record owner, scope, exact command, fixture, source revision, tool pins, platform, expected and actual result, evidence path and digest, limitations and next action. Reject duplicate IDs, missing evidence, stale results and unverified claims. Show passed, failed, blocked and untested counts separately. Freeze scope before implementation. Preserve failed attempts.

1. **W01** Legacy Studio, recorded v1 import, package verification and existing tests pass.
2. **W02** Pinned role and workflow inventory validates, with actual handoff receipts for adopted routes.
3. **W03** Structured, legacy and natural-language inputs converge on validated plans with explicit permissions.
4. **W04** A new operator completes an offline audit with real crawl and browser receipts and zero model calls.
5. **W05** All four repairs replay byte-for-byte on a copy, with unchanged originals and unsupported operations refused.
6. **W06** Multilingual docs, small business and editorial profiles run without controller changes.
7. **W07** Deep pages, orphans, truncated coverage and unseen issues appear correctly in reports.
8. **W08** Two successive exports prove stable identities, regressions, resolutions and expiring exceptions.
9. **W09** ContentGraph and SearchBridge evidence joins produce reproducible recommendations and honest missing-data behavior.
10. **W10** Desktop and mobile checks detect a deliberately broken non-homepage journey and verify its correction.
11. **W11** Authored, fixture and live proposals remain distinguishable. Live execution has an authorized example and bounded usage.
12. **W12** Incomplete review, revision, independent pass, human rejection, acceptance and invalidation are exercised.
13. **W13** Interruption, cancellation, retry and resume preserve prior evidence and prevent duplicate effects.
14. **W14** Success and diagnostic exports verify independently, reject drift and preserve client separation.
15. **W15** CLI, floor, CI, skill and MCP agree on status, scope, costs and blockers.
16. **W16** Clean installs, diagnostics, upgrade and rollback pass on declared platforms.
17. **W17** Matched benchmarks demonstrate a measured gain with equivalent findings, edits and review coverage.
18. **W18** CI, documentation, audit results and release recommendation agree with the checked evidence.

## 17. Deliver examples and durable proof

Ship small licensed fixtures, expected reports, schemas, migrations, benchmark scripts, CI jobs and sanitized receipts. Include a no-op, an ambiguous image, an intentionally blocked run, a moved page and an interrupted revision. Give each example one runnable command, prerequisites, expected state, output paths, cost behavior and recovery step. Distinguish imported, synthetic and fresh results in every surface.

Link an integration audit, capability matrix, authority map, implementation ledger, acceptance manifest, operator guide, troubleshooting, benchmark results, upgrade notes, changelog and qualification report from the README. Keep receipts reproducible without personal paths. Preserve monochrome badges and plain prose.

## 18. Run two independent hardening passes

Follow repository instructions and use the Kujo hardening skill when available. First trace the owner journey from clean install through a verified handoff. Check semantic quality, source preservation, accurate coverage, evidence completeness and operator usability. Then start again from a clean checkout and concentrate on recovery, stale evidence, client separation, resource use and consistency across interfaces. Reproduce each issue, add a regression test, fix it and rerun affected criteria. Record what was actually exercised.

Run npm run verify before commits, real browser checks for presentation and evidence changes, and the required live example for provider or repair changes when authorized. Without authorization, mark the affected criterion blocked. Keep unrelated work intact. Commit small coherent increments, push the working branch, inspect CI and confirm a clean tree. Do not merge, tag, publish or deploy.

## 19. Execute in six phases

| Phase | Exit evidence |
| --- | --- |
| A. Discovery and contracts | Reproduced baseline, integration decisions, authority map, frozen acceptance criteria and benchmark corpus |
| B. Core accountability | One offline mission from intake through real checks, durable receipts, export and independent verification |
| C. Team and workflows | Canonical handoffs, scoped proposals, independent review, explicit abstention and revision |
| D. Site breadth | Three profiles, history, coverage accounting, changed-page journeys and real evidence adapters |
| E. Operator experience | CLI, floor, skill, MCP, CI, recovery demonstrations and matched optimization |
| F. Qualification | Fresh installs, rollback, two hardening passes, evidence recheck and release decision |

Keep a runnable vertical slice after each phase. Update the ledger as work lands. If interrupted, leave the branch, commit, dirty paths, passing criteria, evidence locations, failed command, blocker and next runnable command. Continue unaffected work.

## 20. Final objective

Demonstrate the opening documentation-site journey from a clean installation. Have a second operator verify the exported result offline, identify the precise approved changes, explain remaining uncertainty and detect a regression in a later export. Show that neither site was modified.

Begin with phase A and implement through F. Finish with the release recommendation, acceptance totals out of 18, verified commands, representative artifacts, before-and-after measurements, costs, remaining limitations and blockers. Use engineering preview when required evidence is incomplete. Never treat a clean audit, a model verdict or a passing fixture as permission to publish.
