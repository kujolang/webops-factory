# Changelog

## 0.2.0 - 2026-12-31

- Add offline inspection, candidate review, portable evidence, comparison, local site history and read-only MCP.
- Add pinned ContentGraph, optional SearchBridge file imports and changed-route checks.
- Preserve exact edit spans and reuse destination checks across query variants.
- Verify source snapshots, route coverage and packet contents before review, recovery and export.
- Reduce peak memory during audits and comparisons. Set WEBOPS_BROWSER_WORKERS=1 for sequential checks on smaller machines.
- Use Kujo 1.12.0 and retain the original demo and v1 commands.

## 0.1.1 - 2026-12-23

- Verify compatibility with the official Kujo 1.11.0 release.
- Align HTML repair offsets with parser newline handling and reuse link lookups within each page. Verification covers local fixtures. Live model, deployment and engine qualification remain separate.
