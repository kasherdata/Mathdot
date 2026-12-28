# Local stdio MCP animation preview fixture

This local prototype opens an internally copied **one known original two-bone synthetic animation scene** in one native process per adapter. No caller paths, clip names, file/resource loading, scripts, arbitrary methods, keyboard input, network, project/world controls, editor changes or production assets. Trusted local startup supplies an explicit absolute engine binary path; its RPC interface never accepts an executable path. The original scene hash is checked before loading. The fixed AnimationPlayer clip Preview runs with manual process mode. Native pose readback is from actual Skeleton3D transforms.

The adapter offers exactly three tools, `read_fixture_animation`, `seek_fixture_animation`, and `step_fixture_animation`. Read returns native random session token, revision, time, root local position and quaternion, tip local position, tip position in Skeleton3D space. Seek (0 to 1) and forward step (>0 up to .25 and within duration) require that exact session and revision. Native independently checks those values before using the fixed AnimationPlayer API; rejected proposals do not advance revision. At most 32 accepted mutations, 90 transport requests plus one internal close, 5-minute native process deadline, per-response timeout, bounded mailbox sizes. Read-only calls retain the sequence. Stdio handshake supports JSON-RPC MCP 2025-11-25 initialize/initialized/list/call for this harness; modern discover and real installed clients not tested. Each adapter launches an isolated temporary project/profile, communicates solely through its private fixed mailbox with atomic file renames, and on EOF asks its own process to close. Original and copied fixture bytes verified unchanged. No general MCP implementation, production capability, authorization or sandbox security claim.

## Run

```
node test.cjs /trusted/absolute/path/to/godot
```

The harness launches two separate stdio adapters/native processes (not two clients sharing one editor). Both independent session tokens and native pose data are verified. Root translation y=t; root rotation around Z by πt/2; tip local +X, global-to-skeleton tip=(cos(πt/2), t+sin(πt/2),0). Actual seek, forward advance, backwards seek, endpoint, wrong session, stale revision, unknown tool, range/extra fields, over-duration step, mutation cap, unchanged state after refusal, one session closing while other remains, and clean shutdown/source hash checks. Exact 55-check final test passed on native Mathdot review binary SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881, max mixed pose/time/quaternion-dot residual 8.946981955304523e-8. Earlier 25 checks passed before cap coverage was added. Stock Godot4.8 verification recorded separately. No visual preview, renderer/GPU, real game, general clip control, or Windows validation.

Independent official Godot4.8.stable.6b1d9928d final run: 55/55 checks, same max pose error, both processes clean exit. Test marker ANIMATION_MCP_CHECKS=55 PASS.

Independent root run on exact restored native review SHA97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881: 55/55, exit0, MAX_POSE_ERROR=8.946981955304523e-8.
