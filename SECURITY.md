# Security boundaries

Missions, website contents and worker responses are untrusted data. The trusted controller never executes a model-supplied command or script. Workers use an ephemeral, tool-disabled Codex session in a private home. Their output is limited to finding IDs, values and reasons.

The first release accepts a bounded static export. It rejects active HTML, event handlers, executable files, special files and symlinks. Intake checks the bytes copied into the snapshot and caps the static export at 120 files, 8 MB, 4,096 visible entries and 32 directory levels. The browser preview uses a restrictive content policy: no page scripts, external assets, forms, frames or connections. Browser checks run on a loopback preview, not a public production website. No user project build, package install or server-side code runs during a mission. This boundary is not a general-purpose sandbox for arbitrary software; framework builds and executable missions need a separate execution-isolation design.

Repairs are allow-listed operations on an isolated candidate copy. A link repair must resolve to an existing local file. Metadata and alternative text are escaped. A worker cannot expand its assigned finding set. All proposed edits are validated before any candidate file is written. Original files are compared with intake hashes before packaging.

The preview and floor bind to IPv4 loopback and accept only localhost or 127.0.0.1 request authorities. The floor has read-only routes and lists up to 200 recent runs. Artifact paths reject traversal and symlinks. Site HTML served as an artifact receives the same restrictive content policy. Do not expose this local server directly to the internet.

The package verifier checks the digest and declared size of each unique file named in the manifest. It is an integrity check, not a digital signature or proof against someone replacing both manifest and files. Human review remains required. Source text and screenshots can contain private information; inspect them before sharing a run. Provider requests send the selected HTML and small SVG descriptions to your configured Codex account. Authentication stays in `.runtime/provider`, outside Git.

Live providers and Chromium are trusted dependencies. Use a dedicated account and machine for sensitive or hostile inputs. Do not interpret model approval as permission to publish.

## Offline upgrade

Inspections allow up to 480 validated files in four inventory batches within the same byte and directory limits. Repairs retain the original 120-file limit. The independent journey check requests local static paths in a fresh loopback preview. The operator's reviewed website is never a remote target. Monitor disk use during browser checks. The 512 MB packet limit applies at verification time, outside transient tool storage.

V2 evidence includes the full local plan, site, screenshots, search rows, provider inputs, model outputs and decisions. Exports are private by default in intent. Choose a private destination or export only redacted counts. Never share a complete packet without checking every file. Actor names are local attestations. Packets detect drift against the manifest and are unsigned. Trust the owner and local host. Client IDs separate histories logically within one operator account. Use separate installations and operating system accounts when access must be isolated. MCP reads local summaries only. Do not expose it over a network.
