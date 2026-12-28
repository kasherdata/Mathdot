# Windows native MCP verification, 2026-12-28

Tested the existing Windows Mathdot 4.8 editor from d58d0133b plus three repaired Vulkan shader includes, native SHA256 74658cd7925cbb0f5ed38fe40aca701550cf2e45ba40654b6f925186f08132c0. For stock-compatible fixed fixtures only, copied from review/native-mcp-import-animation-terrain commit 5510642a2f51ee7f0d4aaac6c420f1b9928ef9ec in a separate sparse checkout.

- native-animation-mcp-fixture: `node test.cjs <trusted absolute console.exe>` exit0 `ANIMATION_MCP_CHECKS=55 PASS MAX_POSE_ERROR=8.946981955304523e-8`. Real two independently owned native runtime sessions, fixed synthetic animation seek/step, revisions and cleanup.
- native-terrain-mcp-fixture: same command exit0 `TERRAIN_MCP_NATIVE_CHECKS=21 PASS`. Actual stock editor plugin, native copy-on-write shape transaction, physics readback, undo/ownership gate.

These are fixed synthetic local protocol fixtures, not general production MCP access or compiled native editor extension coverage. The compiled material/scene/snapshot/position classes and unified studio reside on separate review branches; compile and test their matching review binary before claiming Windows compatibility. The release dual-era Python transport explicitly refuses Windows due to POSIX-owned process-group semantics: do not bypass this gate or interpret it as a missing Godot capability; separately design and review a native Windows ownership/lifetime implementation. No production assets, default merge, or general remote execution test.
