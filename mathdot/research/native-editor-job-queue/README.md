# Native editor import / typed write coordination proof

This extends the preceding [native import concurrency fixture](../native-mcp-import-prototype/README.md) with an explicit fixture-only editor main-thread write coordinator. It does not expose an MCP write RPC or permit concurrent mutations of a real project. The two write jobs are authored by the test harness; independent MCP clients observe the actual native importer and the same editor state.

A real 73,728-triangle grid is imported through EditorFileSystem in one windowless editor. Two typed position transactions with the same optimistic token queue while native scanning/importing is active. The coordinator waits for verified imported geometry and scanner idle; no mutation enters the native transaction while importing. The first job commits exactly one native, unsaved undo action; the second is rejected stale, and original scene bytes remain identical. This fixture intentionally has no running game in the editor: the existing typed transaction refuses active editor play. The preceding import prototype separately proved actual game advancement during import; the live playtest prototype separately proved isolated game advancement while another copy is edited/restarted.

```
node test_jobs_live.cjs /absolute/path/to/Mathdot
```

Actual native Linux candidate SHA-256 b83b104c148667cb9df27886fab8c984e27608767ede4b19e9658a6de054ea2d: 26/26 native checks, 15/15 MCP host checks; nine bracketed pairs of active import reads; one verified import generation, one actual blocked write attempt while importer active, one transaction applied after readiness, one stale job, no fatal error, zero saved scene-byte changes. Both MCP clients saw the same ready import revision and editor publication was removed on exit. This is a bounded proof of scheduling and conflict handling, not a finished arbitrary editor job API, shared-world hot-reload or production/game/GPU validation.
