# Windows native MCP verification, 2026-12-28

Tested the existing Windows Mathdot 4.8 editor from d58d0133b plus three repaired Vulkan shader includes, native SHA256 74658cd7925cbb0f5ed38fe40aca701550cf2e45ba40654b6f925186f08132c0. For stock-compatible fixed fixtures only, copied from review/native-mcp-import-animation-terrain commit 5510642a2f51ee7f0d4aaac6c420f1b9928ef9ec in a separate sparse checkout.

- native-animation-mcp-fixture: `node test.cjs <trusted absolute console.exe>` exit0 `ANIMATION_MCP_CHECKS=55 PASS MAX_POSE_ERROR=8.946981955304523e-8`. Real two independently owned native runtime sessions, fixed synthetic animation seek/step, revisions and cleanup.
- native-terrain-mcp-fixture: same command exit0 `TERRAIN_MCP_NATIVE_CHECKS=21 PASS`. Actual stock editor plugin, native copy-on-write shape transaction, physics readback, undo/ownership gate.

These are fixed synthetic local protocol fixtures, not general production MCP access or compiled native editor extension coverage. The compiled material/scene/snapshot/position classes and unified studio reside on separate review branches; compile and test their matching review binary before claiming Windows compatibility. The release dual-era Python transport explicitly refuses Windows due to POSIX-owned process-group semantics: do not bypass this gate or interpret it as a missing Godot capability; separately design and review a native Windows ownership/lifetime implementation. No production assets, default merge, or general remote execution test.

## Matched compiled review editor on Windows (06:55–06:58 ET)

Separate clone of review/native-release-mcp-dual-era at a577927f0788b906f9abc40ec506affe2885e338, 4.8.stable.custom_build.a577927f0, native editor SHA256 989e8ec2d55326721f98067fd35e97264890f3f83039af8b051cafebd6504c27. Full Windows x86_64 editor compile with accesskit=no, d3d12=no, MSVC/SDK, 15m01.50s. No changes to working default checkout or games. All below exact fixed source test invocations exited zero.

| Fixed review fixture | Actual Windows marker / checks |
|---|---|
| unified-fixture-studio | 33 PASS, MAX_POSE_ERROR=8.946981955304523e-8, preview_advance_bracketed_import=true |
| native-material-profile-studio | 28 PASS, profiles=2 |
| native-agent-live-playtest/test_playtest_adapter.cjs | 19 PASS |
| native-agent-live-playtest/test_native_live_port.cjs | 10 PASS |
| native-agent-live-playtest/test_live_playtest_adapter.cjs | 21 PASS |
| native-material-mcp-fixture | 21 PASS |
| native-material-mcp-two-client | 27 PASS, max_overlapping_apply=2 |
| native-material-mcp-import-barrier | 34 PASS, max_overlapping_apply=2, host_barrier_refusals=2, active_read_pairs=1, verified_grid_triangles=131072 |
| local-readonly-mcp/test_live.cjs | 14 PASS |
| local-readonly-mcp/test_lock.cjs | 4 PASS |
| local-readonly-mcp/test_adapter.cjs | 70 PASS (protocol/validation; platform conditional assertion count differs from Linux) |

281 checks, 211 in native-involving suites plus 70 standalone protocol/validation; 11 suites. Combined with earlier stock-compatible two fixtures 76 =357 checks. The compiled review branch remains separate; no assertion that already-built default Windows engine includes these native editor extensions or that arbitrary real game project/installed external clients work. Release Python transport remains explicit POSIX-only, not tested or bypassed.

Separate actual default Windows native standalone release-pack 23/23 (two semantic-valid 3716-byte PCKs, distinct hashes, expected negative cases accepted) and project validation 25/25; these are underlying native fixtures, **not** Windows release MCP transport tests. No shipped app or deployment.
