# Release qualification · 18 passed, 0 blocked

All 18 criteria passed within the scopes in the [acceptance index](acceptance.json). The implementation at 5bb25fa passed [Ubuntu verification](https://github.com/kujolang/webops-factory/actions/runs/53067953276). The live Studio retry used a clean checkout of 0c32000 with the same controller. Release recommendation is ready for maintainer review. The Studio candidate still requires owner approval. No site was published and no human decision was recorded for this run.

## Post-qualification hardening

The [hardening record](audits/repository-hardening.md) covers the changes after d69eda6. Offline examples and the decision simulation were rerun. The original W11 provider evidence remains historical. Its private packet and role checksums were reverified offline. The provider adapter, request routing, four repair operations and installed dependencies are unchanged. The second follow-up also checked provisional status, interrupted exports, inconsistent outcomes and empty floor history. The performance pass measured three-page browser work and history reads with matching output digests. The memory pass requalified offline scenarios locally with WEBOPS_BROWSER_WORKERS=1. The report and comparison passes repeated the offline scenarios with the default pair of workers. All follow-ups reused the verified live receipt offline.

## Solo-owner review check

The update at 3f9ddf3 was verified locally with 74 tests and eight new offline receipts. The temporary store exercised a human rejection, revision by the owner, attributed agent review and a distinct human acceptance. It rejected author self-review, agent acceptance, missing provenance, reviewer self-acceptance and stale digests. The retained authored example still awaits review. The historical W11 receipt was reverified against its original private packet offline. No provider ran for this update.

## Reproduce

Run these commands from a clean checkout after installing the prerequisites. The readiness check returns 0 only when all 18 criteria pass. CI verifies the retained live receipt offline. It never invokes a provider. The separate index check validates provenance without asserting release readiness.

```sh
npm ci
npm run setup
npm run doctor
npm run verify
npm run demo
python3 scripts/contracts.py
python3 scripts/qualify.py
python3 scripts/verify-evidence.py
bash scripts/portability.sh
python3 scripts/readiness.py --validate-index
python3 scripts/readiness.py
```

With npm start running in another terminal, run npm run verify:floor after the demo and qualification. Installation needs network access. The offline tests make no provider calls. Qualification retains synthetic and public examples in the private history. Cross-check the [recorded checksums](qualification-runs.json) against the original run directories only. A new run receives different timestamps, ports and hashes.

## Evidence

- W01–W03 · 70 unit and integration tests passed locally. The original 75-file demo verified. All 28 contract pairs, ten upstream offline fixtures and four dashboard tests passed. Studio's three assignment sets match their labeled fixture responses. Plans accept legacy, profile and explicit local brief forms.
- W04–W08 · Fresh macOS x86_64 installation reached an account-free archive report in 35 seconds with warm caches. The Studio rehearsal reduced five supported findings to zero. The French example reduced three to zero. Git applied both exported patches to pristine copies with identical resulting bytes. A 36-page chain reported incomplete coverage. Comparison found the timetable regression and resolved metadata. Expired exceptions return to the queue.
- W09–W10 · SearchBridge-format synthetic rows joined to the French page with 12 clicks. One ambiguous and one unmatched row stayed separate. Real ContentGraph build and orphans commands consumed verified crawl evidence. The two viewport checks recorded the missing timetable link on the interior page. The corrected guide and its destination passed. The fixture illustrates coverage, not exhaustive usability or visual approval.
- W11 · The initial run 20270101T012912Z-4aaece51 stopped at the first provider attempt without returning a proposal. Its 66-file diagnostic packet verified. The separately authorized clean retry 20270101T013119Z-c0919583 completed all four Codex calls in 51.044 seconds. Metadata, link health and accessibility specialists supplied five edits across the three-page export. Site QA passed the exact patch without findings. Both viewports passed on the homepage and services page. Git replay matched every candidate byte. The original and exported 136-file packets share the same SHA-256 in the [sanitized receipt](qualification-runs.json). The successful run reported 57,495 input and 688 output tokens. Cost and usage for the first failed attempt are unknown. The local floor passed with this live run selected. Use python3 scripts/live_receipt.py PACKET_DIRECTORY to verify the original private evidence. A new provider run requires fresh consent.
- W12–W14 · A disposable simulation demonstrated stale refusal, independent pass, owner rejection, rework and acceptance. The retained owner candidate remains pending review. Cancellation, restart, duplicate refusal, extra-file and drift rejection, cross-site comparison refusal and blocked diagnostic export passed. An interrupted checkpoint is separately tested with an advisory lock.
- W15–W16 · The CLI and stdio MCP agreed on eight packet summaries. The skill's commands resolved. Playwright checked the local floor, mobile width, keyboard selection, screenshots and affected-page links. Side-by-side v0.1.1 installation, repeated setup, import, rollback and verification passed on macOS and Ubuntu. No external MCP host or Windows environment was tested.
- W17–W18 · See the [matched benchmarks and hardening passes](audits/repository-hardening.md), [scope and integration record](IMPLEMENTATION-LEDGER.md) and [operator handbook](OPERATOR.md). Static audit medians improved. The additional browser work costs time. Never compare a recorded live runtime directly with a fixture duration.

For future requalification retain failed runs, rerun affected tests and review each changed receipt before updating the index. A fresh digest alone cannot promote a blocked criterion.
