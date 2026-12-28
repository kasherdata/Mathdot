# Native agent compatibility: initial design and baseline
2026-12-27 | Research proposal; no engine code or transport implemented. Base tested for source inspection: Mathdot 4.8, 7b3003cc.

## Why not simply bundle another addon?
Existing integrations already provide useful live inspection, editing, testing, and screenshots. Native packaging alone is not novel. Goal: agent workflows that are more reliable, observable, and economical at large-game scale, not merely a longer tool list.

### Public comparison (documentation claims, not independently run yet)
| Project | License status observed | Relevant advertised capability |
| --- | --- | --- |
| [Coding-Solo](https://github.com/Coding-Solo/godot-mcp) | MIT | CLI editor/game launches and debug output, basic scene operations |
| [Sods2](https://github.com/Sods2/godot-mcp) | MIT | Node bridge and editor addon; live scene editing, script/debugger/profiling, tests; bridge end-to-end suite |
| [hybridindie](https://github.com/hybridindie/godot-mcp) | MIT | Editor-first mutations/undo, validated tool contracts, persistence reporting, selective toolsets, game-specific vocabulary and QA |
| [rackrot](https://github.com/rackrot/godot-mcp) | MIT | MCP directly in 4.7 editor; undo-integrated live edits, headless validation; README currently says Windows setup unsupported |
| [Beckett Lite](https://github.com/beckettlab/beckett-godot-mcp) | MIT for Lite; separate commercial Full edition | In-editor server, reflection, screenshots, live observation, edit previews/batches, rollback; not all advertised features are open-source |
| [OREBRON](https://github.com/OREBRON/godot-mcp) | Unverified; do not reuse code until explicit license is established | Go executable plus addon, structured test output, agent evaluation with deterministic graders, live scene/game queries |

Before reusing a permissible implementation, pin the exact revision, inspect the license at that revision and any third-party notices, preserve required attribution, and run its declared tests. No external implementation code has been incorporated in this proposal.

## Intended architecture
1. An optional editor-only native service, initially read-only and with no network listener. It returns bounded, typed snapshots of the *edited* scene, resource/import readiness, and structured diagnostics. Read-only means no generic script evaluation, property getters of arbitrary attached scripts, app launches, writes, or project code execution by the service. Explicitly distinguish saved versus unsaved and editor versus test-run state.
2. A standard local stdio MCP adapter launched explicitly by its client; [MCP architecture](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture) and [tool schemas](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) are the interoperability reference. Start by exposing scene summary, bounded subtree query and snapshot delta. A transport-first implementation must not start listening automatically. Keep MCP framing separate from editor-native services; opt-in, no service in exported runtime or ordinary editor use. No arbitrary command, filesystem search, or unrestricted reflection execution tools.
3. Versioned typed, narrow editor operations later, in owner-authorized scenes: preview, conflict check, then commit through EditorUndoRedoManager. Reject stale revisions rather than silently overwriting collaborator or user's edits. Start with a narrow allowlist of built-in node/property operations; save is an explicit separate operation. Avoid claiming arbitrary editor side effects are transactional; any unsupported non-reversible change is out of scope.
4. Game QA on explicitly selected trusted disposable fixtures: structured assertions and evidence, standard engine input actions, fixed seed/tick stepping where possible, screenshots where a rendering device exists. A replay is a trace, not a guarantee of exact state recovery across platform/physics differences. No game-specific debug hooks in player exports. Provide honest gates for headless versus actual rendering.
5. Longer-term: graph dependency validation, stable scene-local identities/epochs, diagnostic links for malformed content, revision-aware independent collaborators, scoped evidence-backed test recipes. Evaluate whether editor-owned change notifications and hierarchical summaries can avoid repeated whole-project scans. Require measured accuracy, not model guesses.

Source inspection: [EditorInterface](https://github.com/kasherdata/Mathdot/blob/7b3003cc01a4694a49992a6cd53f0836fcdbc78d/editor/editor_interface.h) already exposes resource filesystem, selection, undo manager and viewports. [EditorUndoRedoManager](https://github.com/kasherdata/Mathdot/blob/7b3003cc01a4694a49992a6cd53f0836fcdbc78d/editor/editor_undo_redo_manager.h) already maintains histories; use these rather than invent a competing undo system. [Godot 4.8 EditorInterface documentation](https://docs.godotengine.org/en/4.8/classes/class_editorinterface.html).

## First mathematical experiment: revision deltas
Synthetic in-memory deterministic ASCII JSON model of 10,000 nodes, 100 revisions with 1/5/20/50/100 edits cycled plus occasional insertion/removal. Each node has integer ID, parent ID, class, name, three integer coordinates, visibility. At every revision compare exact JSON per node with the previous snapshot, emit upserts and removed IDs, apply to a client mirror, then compare every surviving node to a freshly rebuilt reference. Seeded 32-bit LCG (seed=1, multiplier 1664525, increment 1013904223).
- 999,838 per-node equality checks; zero discrepancies.
- Full snapshot (100 refreshes, excluding shared initial snapshot): 99,293,320 ASCII bytes.
- Corresponding delta messages: 366,098 bytes (271.22x smaller in this deliberately sparse-edit workload). Largest delta: 101 changed/removed nodes.
- These are message sizes, not tokens or real network/CPU timing. The prototype still scans the whole scene and is not the native service; dense rewrites could approach full snapshot size. Client revisions and session epochs must detect gaps and force bounded resynchronization rather than applying a wrong base.

## Acceptance benchmark before merge
Use identical trusted fixtures across existing integrations and candidate. Record version/license, setup steps on Windows/Linux, successful operations (verified via saved and live scene), undo/resave integrity, stale revision handling, correct diagnostics, response bytes, calls/task, wall time and actual game test outcomes. No API billing unless separately approved. Native fixture should cover inherited/instanced nodes, editable children, rename/reparent/delete, stale IDs, scene switch and reopening, unsaved work, large scenes, ordering, capped response sizes, and read-only no mutation. Execute test harnesses only in disposable authorized projects; do not modify user projects. Real GPU screenshots/device tests are separate. No claims of superior agent reliability until measured.
