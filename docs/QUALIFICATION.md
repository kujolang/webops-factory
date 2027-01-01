# Engineering preview · 17 passed, 1 blocked

Implementation 5bb25faa118f453f3001f86847b2c301d00a13f8. The [Ubuntu verification run](https://github.com/kujolang/webops-factory/actions/runs/53067953276) passed. The offline evidence supports W01–W10 and W12–W18 within the bounds in the [acceptance index](acceptance.json). The authorized W11 attempt stopped before the first proposal. The old Studio recording and new fixture cannot supply that proof. Full release remains blocked. No site was published and no person approved a candidate during qualification.

## Reproduce

Run these commands from a clean checkout after installing the prerequisites. The unflagged readiness check must return 1 while any criterion is blocked. The separate index check validates provenance without asserting release readiness.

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

- W01–W03 · 41 unit and integration tests passed locally. The original 75-file demo verified. All 28 contract pairs, ten upstream offline fixtures and four dashboard tests passed. Studio's three assignment sets match their labeled fixture responses. Plans accept legacy, profile and explicit local brief forms.
- W04–W08 · Fresh macOS x86_64 installation reached an account-free archive report in 35 seconds with warm caches. The Studio rehearsal reduced five supported findings to zero. The French example reduced three to zero. Git applied both exported patches to pristine copies with identical resulting bytes. A 36-page chain reported incomplete coverage. Comparison found the timetable regression and resolved metadata. Expired exceptions return to the queue.
- W09–W10 · SearchBridge-format synthetic rows joined to the French page with 12 clicks. One ambiguous and one unmatched row stayed separate. Real ContentGraph build and orphans commands consumed verified crawl evidence. The two viewport checks recorded the missing timetable link on the interior page. The corrected guide and its destination passed. The fixture illustrates coverage, not exhaustive usability or visual approval.
- W11 · The authorized Studio run 20270101T012912Z-4aaece51 completed the local checks. The first specialist attempt failed without a proposal. The factory recorded one attempt against a four-call limit. Provider billing and the underlying cause are unknown. Both login status checks reported ChatGPT, which does not prove model access. No review or candidate was produced. The [sanitized receipt](qualification-runs.json) references a verified 66-file diagnostic packet. Run python3 scripts/live_receipt.py PACKET_DIRECTORY to check local evidence without copying private inputs. A complete retry needs its own four-call budget.
- W12–W14 · A disposable simulation demonstrated stale refusal, independent pass, owner rejection, rework and acceptance. The retained owner candidate remains pending review. Cancellation, restart, duplicate refusal, extra-file and drift rejection, cross-site comparison refusal and blocked diagnostic export passed. An interrupted checkpoint is separately tested with an advisory lock.
- W15–W16 · The CLI and stdio MCP agreed on eight packet summaries. The skill's commands resolved. Playwright checked the local floor, mobile width, keyboard selection, screenshots and affected-page links. Side-by-side v0.1.1 installation, repeated setup, import, rollback and verification passed on macOS and Ubuntu. No external MCP host or Windows environment was tested.
- W17–W18 · See the [matched benchmark and two hardening passes](audits/repository-hardening.md), [scope and integration record](IMPLEMENTATION-LEDGER.md) and [operator handbook](OPERATOR.md). Static audit medians improved. The additional browser work costs time. Never compare a recorded live runtime directly with a fixture duration.

For future requalification retain failed runs, rerun affected tests and review each changed receipt before updating the index. A fresh digest alone cannot promote a blocked criterion.
