# Architecture

The controller snapshots a bounded static site, runs a deterministic audit and real SiteProbe/Lens checks, requests specialist proposals, applies trusted edits to a copy, repeats the checks, and requests independent model review. Each stage updates a local state receipt for the visual floor.

Metadata Auditor owns titles and descriptions. Link Health Auditor owns local destinations. Accessibility Auditor proposes image alternatives. Site QA Operator independently reviews the patch. These are separate tool-free model calls using the pinned canonical role contracts. They run sequentially and do not claim concurrent execution.

The controller owns paths, file writes, input limits, patch construction, tool commands and hashes. A model controls only values for assigned findings and its review judgment. The HTML audit and repair code do not execute source scripts. SiteProbe supplies broader crawl evidence; Lens supplies browser, link, accessibility and screenshot evidence. A successful package requires zero supported findings, a passing Lens error threshold and a passing independent review with no findings.

The visual floor is a read-only projection of run artifacts. It polls state and displays actual completed, waiting or blocked stages. Before-and-after screenshots come from Lens. Values in the repair view come from retained proposals. Extra crawl warnings remain visible, even when the supported repairs pass.

Canonical workflow reuse is explicit: the new adapter follows webops-finding-to-fix's stages and PROPOSE boundary. It adds this release's trusted repair operations rather than pretending the existing kit executes arbitrary site fixes. The legacy runner omits graph and measurement imports. Production deployment, scheduling, framework builds and authenticated crawling remain outside both paths.

## Preview path

The CLI delegates v2 commands to operator_cli.py. mission.py owns stage transitions, the per-site writer lock and immutable parent links. Observations combine deterministic parser findings with separately attributed tool results. The preview runs SiteProbe, Lens, a bounded Playwright navigation check and ContentGraph. SearchBridge is a local JSON import only. The reporter is deterministic. It never counts a model role as executed because a catalog entry was present.

Packet inventory binds the candidate, exact source, plans, evidence, requests, responses and patches to the review. A review or human decision creates a child packet. A local successor marker prevents repeated transitions. An interrupted offline attempt restarts the checks. Provider attempts require a new explicit decision. The CLI, read-only MCP and floor read the state records. The floor is a projection. Use the verifier before acting on a decision.

## Local performance bounds

Each v2 observation shares one loopback preview. After SiteProbe verifies the crawl, the controller runs the sorted Lens checks and one Playwright journey scan in pairs. Only two browser commands per observation can be in flight. Each writes separate receipts. The controller checks for cancellation before each dispatch and joins both commands before advancing or closing the preview. Extra repair destinations receive a separate check on the original site. ContentGraph follows browser checks. Provider calls and legacy evidence collection remain sequential.

The history reader opens the runs directory once per request and reads up to 200 current state files relative to directory descriptors. It keeps no history cache across polls. The 64 KiB state limit, newest-first ordering and exclusion of links remain in force.

Set WEBOPS_BROWSER_WORKERS=1 to dispatch those local checks sequentially. The default remains 2. Both paths check for cancellation before dispatch. The controller streams verified SiteProbe JSONL one record at a time and retains successful route names for coverage. It computes the interior page set once for graph recommendations.

Static observations keep the current page's audit tags, including arbitrary elements with fragment IDs, and the findings and cross-page evidence needed for the report. Source offsets follow the parser's increasing line numbers using a single newline iterator. The full tag mode remains available for repair boundaries.

JSON receipts are written to a temporary file in batches of up to 2,048 encoder tokens. A single string may exceed the size of a typical batch. The completed file replaces the previous receipt atomically. Raw text and JSON formatting retain their existing byte conventions.

SearchBridge prioritization builds a page set once per report. It remembers successful URL matches only during that call, up to the number of imported pages. Each measurement still undergoes date and click validation. Ambiguous and unmatched rows retain their original order and multiplicity.

A report reader uses the report decoded during packet verification. Each request still verifies the complete packet and local run identity. Comparison keeps the fields needed for coverage, policy, finding identities, acknowledgments and recurrence before loading the next snapshot. The MCP reader counts comparison groups and copies only rows intersecting the requested window. Each page still recomputes the comparison from current evidence. No report cache survives a request.
