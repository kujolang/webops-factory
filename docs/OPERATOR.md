# Local operator handbook

## Install and inspect

Use macOS or Linux with Git, Python 3.10+ and Node 26.12.1 through 26.x. Run npm ci, npm run setup and npm run doctor from this checkout. Installation fetches pinned sources and Chromium. The following inspections work locally after setup. No login or provider is needed. Use a private workspace.

```sh
python3 src/factory.py plan examples/docs.json
python3 src/factory.py inspect examples/docs.json --search examples/search.json
python3 src/factory.py inspect examples/next.json
python3 src/factory.py history --site field-guide
python3 src/factory.py compare OLD_ID NEXT_ID --ci
npm start
```

Replace OLD_ID and NEXT_ID with the two returned IDs. The comparison returns 1 for new or regressed issues and 2 for missing coverage, incompatible policy or invalid evidence. It returns 0 when there are no new actionable findings in the compared static scope. Add --earlier ID for a third, older snapshot to distinguish recurrence. Reports retain advisory checks, excluded pages, crawl gaps and rendering coverage separately. A page absent from the newer export remains unobserved. The example resolves an old link but introduces a broken timetable link on fr/index.html. The homepage alone cannot demonstrate that change.

Open http://127.0.0.1:4383 and select a site, then a run. Expand Original and Candidate to inspect the rendered routes. Open report.json for all priorities and the complete coverage inventory. SiteProbe is limited to 30 pages and depth 3. Lens and the local keyboard and link checks target the homepage and journeys plus affected pages during repair. The local check samples the first tab stop and at most 60 distinct URLs per page. Skips are retained. Screenshot hashes identify visual changes that need interpretation. No claim of accessibility conformance follows from these checks.

## Bring a static export

```sh
python3 src/factory.py inspect 'Check the French guide' --source examples/docs
python3 src/factory.py inspect examples/archive.json
python3 src/factory.py propose examples/studio.json --fixture
python3 src/factory.py propose examples/docs.json --values examples/owner.json --author Owner
```

The archive has no repairable issues and includes an orphan advisory. The Studio rehearsal exercises all four operations with five seeded edits. A rehearsal cannot pass independent review. The authored guide changes three values and remains pending review. All four commands spend zero provider calls. Output lives under .runtime/runs/ID. Retain the complete folder, including state.json, packet.json, intake.json, report.json, before/, candidate/ if present, and evidence/.

Copy a profile and change site relative to its JSON file. Use a unique siteId for each client and site, consistent across exports. Without one the absolute directory determines identity. Version 1 accepts title, objective and site plus siteId, locales, journeys (exact HTML paths), excluded (exact files removed after validation for inspections only), property, providerLimit (0–4), fixtureValues and exceptions. Each exception needs identity, owner, reason and an ISO expires date. An active exception acknowledges an issue in comparison. It never bypasses a repair gate. Missing or ambiguous page moves require manual reconciliation. Inspection supports four inventory batches of 120 files within the same total 8 MB cap. Repairs retain the original 120-file cap. Scripts, framework execution, authenticated pages and native Windows remain unsupported. Use a compatible export or compare previously verified reports.

Search imports use the [example envelope](../examples/search.json) with SearchBridge search-performance rows, date range, source, site, exact property, dimensions, completeness and synthetic label. Use --search PATH on inspect or propose. Unknown clicks stay null. Query strings and fragments are ambiguous. Unmatched URLs retain their identifiers. Clicks break ties within tiers, below image alternatives and broken links. Consult the original measurement period before using an old import. ContentGraph recommendations are leads for manual checks.

## Review the exact candidate

Copy snapshot from report.json and use the current findings' IDs in an owner values file like [owner.json](../examples/owner.json). Every edit needs findingId, value and reason. Keep uncertain artwork open until its owner can describe the intended function. Never invent a destination. Apply all proposals to the candidate only. Check patches/repairs.diff, candidate bytes, before and after route screenshots and unresolved advisories.

```sh
python3 src/factory.py status ID
python3 src/factory.py review ID revise --actor Reviewer --reason "Correct the map description" --digest PACKET_SHA
python3 src/factory.py revise REVISION_REQUEST_ID --values corrected.json --actor Owner
python3 src/factory.py review NEW_ID pass --actor Reviewer --reason "Checked the exact French copy and map" --digest NEW_SHA
python3 src/factory.py review REVIEWED_ID accepted --actor Owner --reason "Accept for manual handoff" --digest REVIEWED_SHA
python3 src/factory.py export ACCEPTED_ID /new/private/folder
python3 src/factory.py verify-bundle /new/private/folder
```

These examples use two people. Actor names are local attestations without login verification or signatures. Record only decisions actually made. Use rejected to decline an independently reviewed candidate. Always take the next ID and SHA from the last receipt. Decisions keep the parent immutable, require the original source to match and never publish. Revisions stop after three cycles. A rejected or incomplete bundle is diagnostic evidence. Only an accepted packet represents an owner decision. Export --redact writes a separate counts-only summary without approval or source material. Run verify-bundle from an installed checkout on an offline machine. The original development directory and login are unnecessary.

### Solo owner with an independent agent

One human can author a repair and decide whether to accept it after a separate agent has reviewed the exact candidate. Assign an agent that did not write the proposal or perform the repair. Give it the verified packet ID, digest, original, candidate, diff, before and after screenshots, and the remaining findings. Keep the review local when the assets require it. Stop if the reviewer cannot assess required evidence. Use revise for a specific defect. Preserve its actual reason and identity.

The operator can record the agent’s explicit verdict. Replace every placeholder with the reviewer’s own evidence. Only use pass if the reviewer passed the exact patch.

```sh
python3 src/factory.py review ID pass --actor AGENT_ID --actor-type agent --provenance 'Independent review session reference and scope' --reason 'Reviewer observations on this exact candidate' --digest PACKET_SHA
python3 src/factory.py status REVIEWED_ID
```

A pass leaves the candidate at approval_required. Only a human owner can accept or reject it. The owner may be the original author and must differ from the reviewer. Record a relayed chat decision only with explicit owner authorization covering the exact reviewed candidate and scope. Verify that the reviewed candidate and repair match the authorization. If either changed, obtain a new decision. Never infer acceptance from delegation. Use a short factual provenance reference without private chat content.

```sh
python3 src/factory.py review REVIEWED_ID accepted --actor OWNER_ID --actor-type human --provenance 'Owner decision reference and exact scope' --reason 'Owner reason for local acceptance' --digest REVIEWED_SHA
python3 src/factory.py status ACCEPTED_ID
```

Both steps require provenance in the agent workflow. Status shows the actor type, timestamp, reviewed packet digest and provenance in review and decision. The packet retains the evidence binding. Historical packets remain readable. If the controller changed, create a new proposal before requesting review. The CLI does not call a model or grant deployment authority.

## Recover and automate

Use cancel ID for a running v2 mission. Cancellation takes effect at checkpoints. Use resume ID for a cancelled or blocked offline run. Resume validates the parent and starts a fresh attempt with new checks, keeping the previous evidence. No completed evidence or provider charge is silently reused. When the toolchain changes, re-plan. Use a new profile for a corrected missing route. A lock conflict means wait for the other writer on that site. Check disk space and browser availability before retrying. Keep .runtime private and retain previous versions until rollback is verified.

The stdio command python3 src/factory.py mcp exposes history, status, findings, compare and evidence. Results are read-only, with offset pagination in groups of up to 20 for lists. History is limited to the most recent 200 runs. Connect only to trusted local clients. See the [skill](../skills/webops/SKILL.md).

Only after consent, preview the outbound source with python3 src/factory.py plan examples/studio.json --preview-live. The preview contains private text. The separate propose examples/studio.json --live command sends scoped context and generated edits to Codex, up to four role calls, subject to account terms. Usage receipts live in proposals/. Unknown cost remains null. Never resume an uncertain provider call automatically. Keep all credentials outside exports.

## Upgrade and rollback

Install in a separate folder. Keep the v0.1.1 installation intact. Copy the private legacy run folders you need, preserving their names, and use verify ID on v1 packages. Use verify-bundle for v2. Return to the original checkout to roll back. It cannot interpret v2. The automated exercise bash scripts/portability.sh needs the v0.1.1 Git tag. It creates disposable installations and checks both histories. If setup was interrupted, confirm the process has exited and preserve the stale setup.lock directory outside .runtime before retrying. Never discard edited pins.

## Comparison and retry behavior after hardening

Compare inspects the original reports in both packets. Exit 2 takes precedence when any supplied policy differs, a previously imported page is absent, or a remaining page loses crawl or browser coverage. See lostCoverage for the affected paths. A new Lens error, viewport overflow or missing-link check failure appears in browserRegressions and returns 1 even without a new static finding. These are changes in failed checks per route and viewport. The exact link lists remain in each report. A changed check scope can require a fresh baseline.

Resume and revision compare the newly captured file list and bytes with the parent intake when available. If the export changed, inspect it as a new mission. Fixture runs cannot be revised into authored decisions. Start a new authored mission with independently supplied values. Existing packets remain readable. The controller version check still requires new missions before reviewing or continuing packets made by an earlier implementation.

MCP lists return **up to** 20 rows. Use nextOffset until it is null. For a large browser record, summaryOnly indicates that the response includes counts and screenshot digests. Open the run's report.json under coverage.rendered for the detailed URL lists. Comparison rows also include coverageLost and browserRegression. No provider access is required.

## During a mission

A running v2 mission can report provisional counts through status and MCP. A null packet means the evidence is still unsealed. Wait for a verified digest before acting on the result. Cancellation is cooperative between evidence tools. An in-flight tool can finish first.

If the floor loses its history or cannot read it, it clears the previous evidence. A later successful poll restores the selected run if available. Zero supported findings still requires checking coverage and advisories.

Export into a new directory outside the source and runs. The destination appears after staging finishes. Full exports must verify against the requested receipt. Redacted summaries have their own digest and omit evidence. After a failed copy, retry with the same destination if it remains absent.

## Run with less browser memory

On a memory-constrained machine, run one local browser check at a time for a v2 mission.

```sh
WEBOPS_BROWSER_WORKERS=1 python3 src/factory.py inspect examples/docs.json
```

The default is 2. Only 1 and 2 are accepted. One worker keeps the same Lens routes, viewports and journey checks. It trades longer inspections for fewer simultaneous browser processes. The setting applies to the invocation above, leaves provider execution unchanged and does not cap Chromium memory. See the [measured tradeoff](audits/repository-hardening.md).
