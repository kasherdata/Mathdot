# Tools, tests and agent work

82 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="c-regex-linear"></a>
**Optional finite-state text search (brief 96).** Text search with a finite automaton that can't run out of steps as backtracking does. Optional.  
*From its notes:* Godot uses a backtracking regular-expression engine, and can exhaust its matching budget before finding a real match. … The existing Mathdot bug fix reports that error but does not recover the match. … A failed compile clears the old automaton. … 100,000-character positive/negative examples took 18.2/22.9 ms from script, and the nested-empty-loop negative took 51.8 ms.  
*Sources:* [doi 10.1145/363347.363387](https://doi.org/10.1145/363347.363387), [jmeiners.com/efficient-programming-with-components/papers/re](https://www.jmeiners.com/efficient-programming-with-components/papers/regular-expressions.pdf), [swtch.com/~rsc/regexp/regexp1.html](https://swtch.com/~rsc/regexp/regexp1.html)  
*Where:* [`mathdot/checks/regex-linear`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/checks/regex-linear), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### On a branch (3)

<a id="c-look-test"></a>
**Look test: the same place in Godot, in Mathdot and path traced.** The same yard and hall in Godot, Mathdot and a path tracer, with one script, so any change can be judged against the right answer.  
*From its notes:* A sunny yard, and a hall behind it that only gets light through its arches. … One script builds it, so everybody sees the same thing. … debug=18 shows the buffer of bounced light, nosun=1 and nosky=1 turn off one light. … Leave out scu_build=all before you hand in a change, because it can hide a missing #include.  
*Sources:* [github.com/KhronosGroup/glTF-Sample-Assets](https://github.com/KhronosGroup/glTF-Sample-Assets)  
*Related:* [cutscene-dof-ordinary-gate](camera.md#cutscene-dof-ordinary-gate)  
*Where:* [`mathdot/checks/look-test`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/checks/look-test), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

<a id="owned-agent-chatroom"></a>
**Local owned-project collaboration room (review-only MVP).** A small message room for agents that work on one project.  
*From its notes:* Blender remains a separate headless asset tool. … This is a prototype room service model, not a native editor class or MCP endpoint. … The trusted local fixture supplies fixed project/session IDs and member names; each member receives a separate in-process capability with its own bound identity. … Torn record/oversize/wrong header fail closed.  
*Related:* [native-material-mcp-two-client](#native-material-mcp-two-client), [native-owned-scene-authoring](#native-owned-scene-authoring)  
*Where:* [`mathdot/research/owned-agent-chatroom`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/owned-agent-chatroom), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="owned-project-staged-publication"></a>
**Owned P0 artifact publication and recoverable receipts — research-only.** Save agent results step by step, so a crash leaves nothing half written.  
*From its notes:* No MCP endpoint, arbitrary path/command/script/remote service. … Cloud-only execution; no PC hardware or game. … The original independent model.js is retained as preliminary simulated CAS vocabulary only: exact source run in hosted V8, 27 assertions, 500 interleaved schedules, zero failures. … A failed write/readback seals; never publish merely because the file exists.  
*Sources:* [git-scm.com/docs/git-update-ref](https://git-scm.com/docs/git-update-ref), [sqlite.org/atomiccommit.html](https://www.sqlite.org/atomiccommit.html)  
*Where:* [`mathdot/research/owned-project-staged-publication`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/owned-project-staged-publication), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Works on paper (5)

<a id="agent-scheduler-model"></a>
**Local agent resource scheduling model.** Model of how several agents share one PC: declare what you read and write, run what doesn't collide.  
*From its notes:* Pure in-memory scheduling model; it does not import real assets, acquire OS locks, execute commands or mutate Godot. … The local host admits typed jobs against a fixed logical resource catalog and dependency closure with explicit expected revision maps. … Overlapping writes conflict with reads/writes; disjoint work may bypass FIFO. … Cancellation of a staged import in the model doesn't publish a revision, releases locks, and dependent play fails instead of silently using partial data.  
*Related:* [bosun-mathlab/recoverable-scene-transactions](#bosun-mathlab-recoverable-scene-transactions), [native-import-concurrency](#native-import-concurrency)  
*Where:* [`mathdot/research/agent-scheduler-model`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/agent-scheduler-model), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="bosun-mathlab-recoverable-scene-transactions"></a>
**Recoverable scene transactions — small synthetic fixture.** Edits by several agents as safe, repeatable, undoable transactions. Small model.  
*From its notes:* This independently authored example is a local generic three-cell model, not an engine integration or a service. … It demonstrates durable operation idempotency, invisible staging, atomic publication, and compensating undo without rewinding unrelated edits. … Unknown does not prove either success or failure. … A local MCP host that already validates fixed descriptors, rejects reused request IDs and poisons ambiguous transport failures should keep these safeguards.  
*Related:* [agent-scheduler-model](#agent-scheduler-model)  
*Where:* [`mathdot/research/bosun-mathlab/recoverable-scene-transactions`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/bosun-mathlab/recoverable-scene-transactions), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="frontier-uv-overlap-axis-selector"></a>
**Conditional exact UV overlap QA: projection-count dispatch (HOLD).** Find overlapping UV triangles faster by picking the best sweep direction; 94 % less work for long diagonals.  
*From its notes:* For offline validation of UV triangles on a declared integer grid, find pairs whose interiors have positive-area intersection; shared edge/vertex contact is not an overlap. … Intentional UV mirroring/stacking, UV wrap, atlas islands across UDIM, padding and chart identity are not determined here. … BVH 32,824,128; hybrid 23,168,373 (-32.2% vs x/y, -29.4% vs BVH). … Dense hybrid runtime 454 ms vs x/y 396 ms; nested hybrid 1194 vs x/y 1173 and BVH1147; no general replacement.  
*Sources:* [cs.princeton.edu/courses/archive/spr01/cs598b/papers/cohen95](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/cohen95.pdf), [cs.cornell.edu/courses/cs667/2005sp/readings/gottschalk96.pd](https://www.cs.cornell.edu/courses/cs667/2005sp/readings/gottschalk96.pdf)  
*Where:* [`mathdot/research/frontier-uv-overlap-axis-selector`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-uv-overlap-axis-selector), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="gltf-local-origin-precision-qa"></a>
**glTF skin asset precision: source-local authoring versus far-origin baked coordinates.** Characters exported far from the origin lose vertices: 24 points became 15 at a million units. Export near the origin.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d GLTFDocument import, actual Skeleton3D/Skin/ArrayMesh and actual AnimationPlayer pose; … CPU weighted transform with actual native inputs, not rendered skinning. … Equivalent far-baked representation p_w=T p, J_w=T J, B_w=B T^-1. … Recommend explicit authoring coordinate safety QA, source-local export with separate world placement only, no automatic import/rewrite.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)  
*Where:* [`mathdot/research/gltf-local-origin-precision-qa`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/gltf-local-origin-precision-qa), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="picture-quality-checks"></a>
**Round eighteen checks: better picture at the same cost.** The test scripts for those seven, among them mipmaps fitted to how the card reads them, and TAA filters.  
*From its notes:* tex.py, mip.py: brief 135, texels and mipmaps fitted to the card's own read. fit in tex.py is the whole method. … mip2.py: brief 135 against sharpened mipmaps at eleven strengths, written from the maths and not taken from any engine. … taa.py, taa2.py, taa3.py, kern.py: brief 136. kern3.py is the final table (accuracy and steadiness). taa2.py and taa3.py hold the "read the history once" idea, which lost when zooming or turning.  
*Where:* [`mathdot/research/picture-quality/checks`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/picture-quality/checks), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Idea (1)

<a id="offline-gpu-math-workshop"></a>
**Mathdot offline GPU mathematics workshop (AMD + NVIDIA research proposal).** Plan to use graphics cards for heavy offline math (fitting textures, tables), next to the game renderer.  
*From its notes:* Research proposal, not a tested GPU implementation. … Keep the real-time renderer on its existing graphical API; a separate offline compute tool can spend seconds or minutes on a mathematical problem and then write ordinary assets, tables or verified reports. … No CUDA or ROCm runtime dependency should be imposed on a shipped game. … Benchmark it where appropriate rather than assume it is faster/slower than either vendor-native SDK.  
*Sources:* [docs.godotengine.org/en/stable/tutorials/rendering/renderers](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html), [rocm.docs.amd.com/projects/install-on-windows/en/latest/refe](https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html), [rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compa](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html), [rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_porting_](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_porting_guide.html) and 2 more in the notes  
*Where:* [`mathdot/research/offline-gpu-math-workshop`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/offline-gpu-math-workshop), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Record (1)

<a id="photorealism-frontier"></a>
**Mathdot photorealism frontier — research and demonstration program.** Dots' research program for more geometry, better edges, sharper textures and more real light.  
*From its notes:* Quality can cost speed as an optional setting. … This branch contains planning and testable independent research, not production implementation. … A model that wins only on static neutral edges is a specialist, not a general AA replacement. … Public NVIDIA Random-Access Neural Compression of Material Textures authors report 16× more texels under their compared storage budget, costly anisotropic decode caveat.  
*Sources:* [arXiv 2609.39200](https://arxiv.org/abs/2609.39200), [advances.realtimerendering.com/s2021/index.html](https://advances.realtimerendering.com/s2021/index.html), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction), [research.nvidia.com/publication/2024-07_area-restir-resampli](https://research.nvidia.com/publication/2024-07_area-restir-resampling-real-time-defocus-and-antialiasing) and 10 more in the notes  
*Where:* [`mathdot/research/photorealism-frontier`](https://github.com/kasherdata/Mathdot/tree/3b53d2a0acb59651fa1fede6ef7bf8ba168ebdce/mathdot/research/photorealism-frontier), branch `review/grumbus-photorealism-frontier`, commit 3b53d2a0ac, 2026-12-31

## Only for Godot

### Built (3)

<a id="c-render"></a>
**Render.** Shared render test scripts, no write-up.  
*Related:* [c/particles](nature.md#c-particles), [c/bosun-lifting](math.md#c-bosun-lifting)  
*Where:* [`mathdot/checks/render`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/checks/render), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-scene-3d-primitives"></a>
**Native owned scene 3d primitives.** Agents can build small 3D levels: floors, ramps, walls, a player body, goals, camera and lamp, as one undo step.  
*From its notes:* MathdotOwnedScene could build 2D rectangles, labels and empty 3D nodes. … Now it can also build a small 3D level: floors, ramps, walls, a player's body, goals, a camera and a light. … Everything still goes through the same single apply, one undo step and one save. … All take kind, name, parent, position (metres, up to 100 each way) and rotation (radians, up to 6.2832 each way).  
*Where:* [`mathdot/research/native-owned-scene-3d-primitives`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-scene-3d-primitives), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-scene-authoring"></a>
**Native owned blank project and typed scene authoring pilot — review only.** Agents build a new scene from checked parts, off unless the project turns it on.  
*From its notes:* Motivated by the Coin Corridor actual MCP component proof: fixed 8-tool catalog could save one pickup move but could not create/select original project or author nodes/UI. … First priority is a real trusted local blank project lifecycle and typed native tree authoring path. … Native build/tests pending by this lane; no PC work. … Project/settings/root/history/typed scene/disk failure seals or refuses; active editor busy/import transient refuses.  
*Related:* [owned-agent-chatroom](#owned-agent-chatroom)  
*Where:* [`mathdot/research/native-owned-scene-authoring`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-scene-authoring), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### On a branch (42)

<a id="c-together"></a>
**All new picture features in one build, third round.** All new picture features in one build with a list of timing rows for Direct3D 12 and Vulkan.  
*From its notes:* This branch, review/claude-cloud-visible-gi-3, is review/claude-cloud-together-3 (7aa5a6e2) plus the third version of the bounced light. … It was timed on the PC, and it now has the index mark that the PC's Claude found, so both drivers should give the same picture. … It is worth another run when the PC is free, because four small repairs were taken out since, and two faults repaired: … Is new still as cheap as last time (4.19 ms for hall on Direct3D 12, 4.25 ms on Vulkan)?  
*Where:* [`mathdot/checks/together`](https://github.com/kasherdata/Mathdot/tree/d375c426ab28271d484fa24f022cc75e823e04ed/mathdot/checks/together), branch `review/claude-cloud-visible-gi-3`, commit d375c426ab, 2026-12-31

<a id="headless-preview-callbacks"></a>
**Headless preview callback and retained-resource regression.** Editor without a window: preview requests never answered and kept resources in memory. After the repair 515 of 515 answered and about 64 MB less retained in the test.  
*From its notes:* In the normal headless display driver, EditorResourcePreview.start() returns without starting a worker. … On unmodified code, requests still entered the queue; edited resources remained strongly referenced for the lifetime of the preview singleton and callbacks never fired. … Before: exit 1, 0/515 callbacks, 256 retained refs, 771 failures; … After: exit 0, 515/515 callbacks, 0 retained refs, zero failures; baseline 495009408 B, after 495534314 B.  
*Related:* [headless-editor-tests](#headless-editor-tests), [headless-save-preview](#headless-save-preview)  
*Where:* [`mathdot/research/headless-preview-callbacks`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/headless-preview-callbacks), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="headless-save-preview"></a>
**Headless scene save / preview regression.** Saving a scene without a window gave an error from the thumbnail; the repair skips the thumbnail there.  
*From its notes:* A command-line editor has no rendered viewport to read back. … The previous scene-save path attempted dummy texture readback during thumbnail creation, emitting an error despite saving correctly. … The narrowly scoped fix skips preview generation when in command-line editor mode; it retains the existing native scene-save and dependency behavior. … Stable SHA-256 #: 4/4 but error Parameter "t" is null from dummy rendering texture readback.  
*Related:* [headless-preview-callbacks](#headless-preview-callbacks)  
*Where:* [`mathdot/research/headless-save-preview`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/headless-save-preview), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="local-readonly-mcp"></a>
**Local read-only Mathdot MCP prototype.** First tool that lets an agent look at the running editor without changing anything.  
*From its notes:* A native editor snapshot and native run observer are connected to independent local MCP stdio clients using an explicitly-enabled project editor plugin and a fixed project-local atomic metadata publication. … No editor window is required for the test. … Native capture failure is unavailable, not stale substituted data. … One publisher per trusted project directory, explicit mathdot/agent_bridge/publish_read_only_snapshot=true setting and enabled plugin.  
*Sources:* [modelcontextprotocol.io/specification/2025-11-25/basic/lifec](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [modelcontextprotocol.io/specification/2026-07-28/server/disc](https://modelcontextprotocol.io/specification/2026-07-28/server/discover), [modelcontextprotocol.io/specification/2026-07-28/basic/versi](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)  
*Related:* [native-editor-run-snapshot](#native-editor-run-snapshot), [native-animation-preview](#native-animation-preview)  
*Where:* [`mathdot/research/local-readonly-mcp`](https://github.com/kasherdata/Mathdot/tree/92f68c9a7720c53fb6ca4393d03e71cb3edffe06/mathdot/research/local-readonly-mcp), branch `review/local-readonly-mcp`, commit 92f68c9a77, 2026-12-27

<a id="native-agent-live-playtest"></a>
**Native agent playtest / edit / replay proof.** Agents play, edit, save and restart a test game through the engine itself.  
*From its notes:* This is a separate, explicitly launched local MCP disposable fixture-only testing transport. … The launcher supplies a trusted absolute local Mathdot executable, never an RPC argument. … It refuses stale revisions or values and seals the disposable session if an edit unexpectedly fails after possible persistence. … Dynamic typed test plan baseline 7/8, same intended failure.  
*Where:* [`mathdot/research/native-agent-live-playtest`](https://github.com/kasherdata/Mathdot/tree/3d58fd59c7298aaf4072f0a40718ffcec3d99773/mathdot/research/native-agent-live-playtest), branch `review/native-editor-job-queue`, commit 3d58fd59c7, 2026-12-27

<a id="native-agent-playtest"></a>
**Native agent playtest / edit / replay proof.** Earlier version of the same proof.  
*From its notes:* This is a separate, explicitly launched local MCP disposable fixture-only testing transport. … The launcher supplies a trusted absolute local Mathdot executable, never an RPC argument. … It refuses stale revisions or values and seals the disposable session if an edit unexpectedly fails after possible persistence. … Dynamic typed test plan baseline 7/8, same intended failure.  
*Related:* [native-direct-binary-material-variants](materials.md#native-direct-binary-material-variants)  
*Where:* [`mathdot/research/native-agent-playtest`](https://github.com/kasherdata/Mathdot/tree/eb1cfb83676a3ded7986bd772d8b276c85bc7205/mathdot/research/native-agent-playtest), branch `review/native-agent-playtest`, commit eb1cfb8367, 2026-12-27

<a id="native-animation-fixture"></a>
**Fixed native animation edit experiment.** Agent tool test: change one animation key with undo.  
*From its notes:* Original synthetic two-node Skeleton3D/AnimationPlayer scene generated by generate.gd. … One bone ("Root"), two one-second Animation resources ("Rise" and "Control"), each with one native typed position track. … Result marker NATIVE_ANIMATION_EDIT_CHECKS=20 FAILED=0. … Independent second fresh-copy official run: 20/20, exit0, no ERROR.  
*Related:* [native-animation-mcp-fixture](#native-animation-mcp-fixture), [native-editor-position](#native-editor-position), [native-animation-preview](#native-animation-preview)  
*Where:* [`mathdot/research/native-animation-fixture`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-animation-fixture), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-animation-inventory"></a>
**Read-only native animation inventory and candidate eligibility.** Agent tool: list animations and say which may be edited.  
*From its notes:* This is an independently tested native GDScript inventory for a trusted launcher that has already obtained an authorized animation scope, AnimationPlayer and Skeleton3D. … The fixture itself loads only two exact known original synthetic PackedScene resources by fixed name and SHA-256. … Oversized global structure/labels fail closed, oversized per-track key counts are reported with warnings and no key inspection. … Both duplicate inventory captures compare exactly.  
*Related:* [native-animation-mcp-fixture](#native-animation-mcp-fixture), [native-animation-fixture](#native-animation-fixture), [native-animation-time-oracle](animation.md#native-animation-time-oracle)  
*Where:* [`mathdot/research/native-animation-inventory`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-animation-inventory), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-animation-mcp-fixture"></a>
**Local stdio MCP animation preview fixture.** Agent tool: preview one test animation.  
*From its notes:* This local prototype opens an internally copied one known original two-bone synthetic animation scene in one native process per adapter. … No caller paths, clip names, file/resource loading, scripts, arbitrary methods, keyboard input, network, project/world controls, editor changes or production assets. … Independent official Godot4.8.stable.6b1d9928d final run: 55/55 checks, same max pose error, both processes clean exit. … Test marker ANIMATION_MCP_CHECKS=55 PASS.  
*Related:* [native-animation-preview](#native-animation-preview), [native-animation-fixture](#native-animation-fixture), [native-animation-inventory](#native-animation-inventory)  
*Where:* [`mathdot/research/native-animation-mcp-fixture`](https://github.com/kasherdata/Mathdot/tree/7bfecda3760df8d0405e757d108ad04a6bf45a72/mathdot/research/native-animation-mcp-fixture), branch `review/native-material-profile-studio`, commit 7bfecda376, 2026-12-28

<a id="native-animation-preview"></a>
**Native fixed animation preview/inspection fixture.** Agent tool: look at one animation at a chosen time.  
*From its notes:* This original fixed two-bone Skeleton3D and one-track-pair AnimationPlayer scene is loaded only from its exact known resource path and checked against its fixed SHA-256 before instantiation. … No caller-specified scene, clip, script, property, method, resource path, or arbitrary input. … Actual native official Godot4.8.stable.6b1d9928d: 54/54 checks, exit0, no errors, maximum pose error 1.2287812e-7 (mixed maximum of position distance, time and quaternion dot residual).  
*Related:* [native-animation-mcp-fixture](#native-animation-mcp-fixture), [native-animation-fixture](#native-animation-fixture), [native-animation-inventory](#native-animation-inventory)  
*Where:* [`mathdot/research/native-animation-preview`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-animation-preview), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-animation-regression"></a>
**Deterministic native animation regression QA.** Agent tool: notice when an animation has changed; small shifts are found, equal ones pass.  
*From its notes:* Four original tiny fixed two-bone Skeleton3D/AnimationPlayer synthetic scene variants are committed, each with its own exact SHA-256 revision checked before the native load and after the run. … Equivalent rekey adds matching halfway position and rotation keys while preserving the intended motion. … Shifted changes the final root translation by +0.1m. … Equivalent extra rekey no regression: maximum position error 1.3328e-7, time error zero.  
*Related:* [native-animation-mcp-fixture](#native-animation-mcp-fixture), [native-animation-fixture](#native-animation-fixture)  
*Where:* [`mathdot/research/native-animation-regression`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-animation-regression), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-capability-consolidation"></a>
**Fixture capability negotiation and proposal validation (no write API).** Agent tools say which edits they allow and check a proposal; writes nothing.  
*From its notes:* This source follows the exact review/native-structural-scene-edit native shape: opaque 32-hex token, Node2D-only projection, 1 structural operation and up to 16 operations total, exact position expectations, no repeated ID, leaf-only move/remove, exact fixture root, names Probe_ and finite bounded coordinates. … Separate observer epoch/revision and structural edit token must never be conflated. … Its three added tools are read-only and explicitly advertise nativeApply:false.  
*Related:* [native-editor-job-queue](#native-editor-job-queue)  
*Where:* [`mathdot/research/native-capability-consolidation`](https://github.com/kasherdata/Mathdot/tree/54b1b86af20559069535207ec16b62f7823dacdd/mathdot/research/native-capability-consolidation), branch `review/native-capability-schema`, commit 54b1b86af2, 2026-12-28

<a id="native-editor-job-queue"></a>
**Native editor import / typed write coordination proof.** Agent tools: imports and edits take turns in one editor.  
*From its notes:* This extends the preceding native import concurrency fixture with an explicit fixture-only editor main-thread write coordinator. … It does not expose an MCP write RPC or permit concurrent mutations of a real project. … The two write jobs are authored by the test harness; independent MCP clients observe the actual native importer and the same editor state. … A real 73,728-triangle grid is imported through EditorFileSystem in one windowless editor.  
*Related:* [unified-fixture-studio](#unified-fixture-studio), [periodic-uv-editor-authoring-helper](textures.md#periodic-uv-editor-authoring-helper), [native-editor-run-snapshot](#native-editor-run-snapshot)  
*Where:* [`mathdot/research/native-editor-job-queue`](https://github.com/kasherdata/Mathdot/tree/3d58fd59c7298aaf4072f0a40718ffcec3d99773/mathdot/research/native-editor-job-queue), branch `review/native-editor-job-queue`, commit 3d58fd59c7, 2026-12-27

<a id="native-editor-position"></a>
**Fixture-only native typed position editing.** Agent tool: move one object, with undo, in a test scene.  
*From its notes:* This is a deliberately narrow proof of editor-owned undoable changes, not a general scene editing API or an MCP write tool. … Only the selected synthetic scene at res://mathdot_position_fixture.tscn with exact root name MathdotPositionFixture and root native Node is eligible; this filename/name check is a fixture scope gate, not a security boundary. … Bounded tree 512 nodes/depth32, batch 1..16. … It verifies original fixture file bytes unchanged and never calls save_scene.  
*Related:* [native-animation-fixture](#native-animation-fixture), [native-structural-scene-edit](#native-structural-scene-edit), [native-editor-run-snapshot](#native-editor-run-snapshot)  
*Where:* [`mathdot/research/native-editor-position`](https://github.com/kasherdata/Mathdot/tree/eb1cfb83676a3ded7986bd772d8b276c85bc7205/mathdot/research/native-editor-position), branch `review/native-agent-playtest`, commit eb1cfb8367, 2026-12-27

<a id="native-editor-run-snapshot"></a>
**Native editor run observer (experimental).** Agent tool: see which games the editor has started, reading only.  
*From its notes:* This editor API is a bounded, read-only observation of the editor's own existing launch records and debugger peer reports. … It does not launch, stop, kill, probe, or communicate with game processes. … Duplicate IDs or multiple peer matches fail closed. … This strongly implicates a pre-existing deferred documentation-cache lifecycle path, not use of the run observer; no stack trace beyond the null singleton error is available.  
*Related:* [periodic-uv-editor-authoring-helper](textures.md#periodic-uv-editor-authoring-helper), [local-readonly-mcp](#local-readonly-mcp), [native-editor-snapshot](#native-editor-snapshot)  
*Where:* [`mathdot/research/native-editor-run-snapshot`](https://github.com/kasherdata/Mathdot/tree/2fed6d5671fab1b9b56ac8c38c7c423e83b5b3a0/mathdot/research/native-editor-run-snapshot), branch `review/editor-doc-lifecycle`, commit 2fed6d5671, 2026-12-27

<a id="native-editor-snapshot"></a>
**Native selected-scene snapshot service (experimental).** Agent tool: read the structure of the open scene, with hard limits.  
*From its notes:* This standalone editor-only class is a first native component of the proposed local agent interface. … It has no MCP transport, external connection, editing operations, or game process management. … Hard caps: 4096 noninternal nodes, 128 edges of depth, 256 UTF-8 bytes per name/class, 1 MiB serialized full-response bytes. … Stock Godot is expected to fail the native class-presence assertion.  
*Related:* [native-editor-run-snapshot](#native-editor-run-snapshot)  
*Where:* [`mathdot/research/native-editor-snapshot`](https://github.com/kasherdata/Mathdot/tree/2fed6d5671fab1b9b56ac8c38c7c423e83b5b3a0/mathdot/research/native-editor-snapshot), branch `review/editor-doc-lifecycle`, commit 2fed6d5671, 2026-12-27

<a id="native-game-diagnostics"></a>
**Bounded game diagnostics fixture.** Agent tool: a fixed test run that reports time, errors and checksums.  
*From its notes:* This is not a generic command or log reader, only an explicitly launched synthetic replay. … GPU timing/memory are null, never fabricated from the headless renderer. … The runner compares only the explicitly scoped elapsed-work median for regression scoring (illustrative 25% threshold, deliberately exceeded by the 10× workload). … Median paired scoped elapsed-time slowdown 10.05x and 8.73x respectively, identical 80 measured process and physics callbacks.  
*Related:* [native-owned-game-event-log](#native-owned-game-event-log)  
*Where:* [`mathdot/research/native-game-diagnostics`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-game-diagnostics), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-import-asset-proof"></a>
**Bounded native GLB import and readiness proof.** Agent tools: import a small model and report when it is ready.  
*From its notes:* Never pass actual game assets to this proof. … No GPU, network, arbitrary input path, external URI resolution or script/method execution interface. … The Python generator authors one embedded GLB: a triangle with 3 UVs, a 2×2 original PNG, a material, one RootJoint bind, normalized skin weights, and one 1-second linear translation clip. … The strict fixture-only gate accepts the exact expected authored JSON and binary payload (not a general-purpose glTF validator).  
*Related:* [native-import-concurrency](#native-import-concurrency)  
*Where:* [`mathdot/research/native-import-asset-proof`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-import-asset-proof), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-import-concurrency"></a>
**Native model import concurrency probe (local read-only MCP).** Agent tools: a model import while a game runs and two agents read along.  
*From its notes:* This disposable synthetic fixture verifies actual Godot model import while one separate game process runs and two independent local MCP clients inspect stable editor metadata. … It does not implement an unrestricted import or scene-write tool. … It generates a tiny original embedded-buffer glTF triangle (or optional planar 192×192 grid: 37,249 source vertices, 221,184 indices, 73,728 triangles, unit area) inside its own copied test project only.  
*Related:* [native-material-mcp-import-barrier](#native-material-mcp-import-barrier), [native-import-asset-proof](#native-import-asset-proof), [agent-scheduler-model](#agent-scheduler-model)  
*Where:* [`mathdot/research/native-import-concurrency`](https://github.com/kasherdata/Mathdot/tree/3d58fd59c7298aaf4072f0a40718ffcec3d99773/mathdot/research/native-import-concurrency), branch `review/native-editor-job-queue`, commit 3d58fd59c7, 2026-12-27

<a id="native-material-edit"></a>
**Fixture-only native material / light edit.** Agent tool: change color, roughness, metal and lamp strength in a test scene.  
*From its notes:* Fixed synthetic scene root and three direct children, exact native classes. … No arbitrary path/property/method, no scene resources loaded by API, no writes. … Only target's StandardMaterial3D override (color, roughness, metallic) and Lamp light_energy (0..16); exact Variant color/float types, finite bounded values and exact old values. … Projected token includes root/node and material identity, editable fields plus protected shared control material.  
*Related:* [native-animation-fixture](#native-animation-fixture)  
*Where:* [`mathdot/research/native-material-edit`](https://github.com/kasherdata/Mathdot/tree/28302a3978fa8cc47cd5f305e89adfdd7678fd82/mathdot/research/native-material-edit), branch `review/native-material-edit`, commit 28302a3978, 2026-12-28

<a id="native-material-mcp-fixture"></a>
**Native material fixture MCP (local, disposable, experimental).** The same through a local tool server.  
*From its notes:* This is a separate fixture integration, not a general project editing API. … It accepts JSON-RPC over stdio, MCP 2025-11-25 initialization, tools/list, and only three fixture-specific calls: read, one four-field native material/light edit, and undo that one edit. … A fixed internal mailbox exchanges bounded serial messages with the fixture plugin. … Both original and copied fixture files must remain byte-identical; editor must exit 0, with no ERROR lines.  
*Related:* [native-terrain-mcp-fixture](#native-terrain-mcp-fixture), [native-release-mcp-dual-era](#native-release-mcp-dual-era), [native-owned-scene-stdio-host](#native-owned-scene-stdio-host)  
*Where:* [`mathdot/research/native-material-mcp-fixture`](https://github.com/kasherdata/Mathdot/tree/247601aaeb69e9776a138cf50b1d3b25942257ee/mathdot/research/native-material-mcp-fixture), branch `review/native-material-mcp-fixture`, commit 247601aaeb, 2026-12-28

<a id="native-material-mcp-import-barrier"></a>
**Shared native editor import/read/material-edit barrier (disposable fixture).** The same while an import runs.  
*From its notes:* Continuation of the original two independently initialized local stdio material MCP clients. … Requires exact Mathdot native editor class from review/native-material-edit #. … Two separate MCP adapter child PIDs use local stdin/stdout; the fixed internal IPC broker serializes their calls, revalidates exact schemas and imposes a shared edit barrier. … Original fixture and copy bytes unchanged, native log no ERROR, editor exits 0.  
*Related:* [native-import-concurrency](#native-import-concurrency), [native-microdetail-suite](#native-microdetail-suite)  
*Where:* [`mathdot/research/native-material-mcp-import-barrier`](https://github.com/kasherdata/Mathdot/tree/7bfecda3760df8d0405e757d108ad04a6bf45a72/mathdot/research/native-material-mcp-import-barrier), branch `review/native-material-profile-studio`, commit 7bfecda376, 2026-12-28

<a id="native-material-mcp-two-client"></a>
**Two independent local MCP stdio clients, one disposable native editor.** The same with two agents at once.  
*From its notes:* Original synthetic material fixture and native class: review/native-material-edit #. … This is a local test multiplexer, not a remote or general project-editing server. … Both close cleanly, native source and temporary fixture bytes are unchanged, editor exits 0 with no ERROR in native log. … Two actual native runs: 27/27 checks passed both; exact final gate reported max_overlapping_apply=2.  
*Related:* [owned-agent-chatroom](#owned-agent-chatroom)  
*Where:* [`mathdot/research/native-material-mcp-two-client`](https://github.com/kasherdata/Mathdot/tree/6a9b25f9de8d5a0d5bf83c27480a5a9f316fde9b/mathdot/research/native-material-mcp-two-client), branch `review/native-material-mcp-two-client`, commit 6a9b25f9de, 2026-12-28

<a id="native-material-profile-studio"></a>
**Trusted local fixed material fixture profiles.** The same with two different test scenes.  
*From its notes:* Source uses existing native class MathdotEditorMaterialEdit from review/native-material-edit #, unchanged. … A single reusable fixture host/plugin handles two different original synthetic scenes: … Two fresh actual native runs: 28/28 checks each, profiles=2. … Second worker run and independent root run both pass 28/28 profiles=2 on exact same restored native engine, clean exit.  
*Where:* [`mathdot/research/native-material-profile-studio`](https://github.com/kasherdata/Mathdot/tree/7bfecda3760df8d0405e757d108ad04a6bf45a72/mathdot/research/native-material-profile-studio), branch `review/native-material-profile-studio`, commit 7bfecda376, 2026-12-28

<a id="native-mcp-current-integration"></a>
**Native MCP integration review, 2026-12-28.** All agent tool trials put together on a newer base. Not built at the time.  
*From its notes:* A review branch only integrating the fixed local agent-forward editor experiments from review/native-release-mcp-dual-era # onto current Mathdot 4.8 base395d9ce1d0bde04f029cc91ddd02da9feaf47f68. … Current renderer fixes/research preserved. … This new integrated branch has not yet compiled or been run. … Actual Vulkan Forward+ AMD RX9060XT 2/2 smoke, zero runtime error lines, PNG hashes match known corrected default (3a0a8199... and2a2a8bae...).  
*Where:* [`mathdot/research/native-mcp-current-integration`](https://github.com/kasherdata/Mathdot/tree/2ce6d0b26271070a6e78ccc5c2735475bcbf2ea9/mathdot/research/native-mcp-current-integration), branch `review/native-mcp-current-integration-20261228`, commit 2ce6d0b262, 2026-12-28

<a id="native-mcp-export-class-absence"></a>
**Native MCP exported-game class absence.** Proof that the agent tools aren't part of an exported game.  
*From its notes:* Actual Windows native template built from current-base experimental review # in 639.22 seconds. … The default template intentionally rejected command-line --path overrides. … Do not change that protection for testing. … This is stronger evidence than earlier editor-executable game mode refusal, but not a conclusion about every platform or future service.  
*Related:* [native-owned-game-event-log](#native-owned-game-event-log)  
*Where:* [`mathdot/research/native-mcp-export-class-absence`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-mcp-export-class-absence), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-microdetail-suite"></a>
**Fixed synthetic microdetail QA suite.** Runs eight fine-detail tests in one go.  
*From its notes:* This is a local-only regression runner for eight previously published Mathdot experiments. … It does not modify engine source, set renderer options, launch a service, or accept arbitrary scripts. … A failed required case yields nonzero exit. … Do not regenerate golden reports to make a failure pass; investigate first.  
*Related:* [native-material-mcp-import-barrier](#native-material-mcp-import-barrier)  
*Where:* [`mathdot/research/native-microdetail-suite`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-microdetail-suite), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-game-event-log"></a>
**Explicit owned-fixture semantic events and checkpoints — review-only.** Agent tools: a test game reports its events.  
*From its notes:* It copies only the fixed disposable synthetic fixture and its local adapter/tests, changes two game scripts and adds one read-only optional tool. … No arbitrary introspection, event strings, predicate expression/custom assertion code, RPC process args/path, OS/network controls or general game execution. … Trusted launcher may also explicitly opt into the historical GPU visual flag. … Game-owned checkpoint statuses (pending/passed/failed/indeterminate as appropriate):  
*Related:* [native-game-diagnostics](#native-game-diagnostics), [native-owned-game-ui-snapshot](#native-owned-game-ui-snapshot), [mcp-owned-coin-scene-acceptance](#mcp-owned-coin-scene-acceptance)  
*Where:* [`mathdot/research/native-owned-game-event-log`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-game-event-log), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-game-ui-snapshot"></a>
**Owned game UI semantic snapshot — fixed disposable profile.** Agent tools: read the buttons and labels of a test game with their places.  
*From its notes:* No C++ or native engine changes, no production/default enablement. … Original historical fixture was actual native CharacterBody2D/StaticBody2D/Area2D; it did not have a UI. … This is a bounded slice of Signal Lantern wishlist, not general new-project or UI authoring. … A trusted operator may additionally launch with --allow-gpu-visual and request existing start_fixture_live visual=true; the UI snapshot can report capture_context_available only with a real hardware RenderingDevice.  
*Related:* [native-owned-game-event-log](#native-owned-game-event-log), [native-import-concurrency](#native-import-concurrency), [mcp-owned-coin-scene-acceptance](#mcp-owned-coin-scene-acceptance)  
*Where:* [`mathdot/research/native-owned-game-ui-snapshot`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-game-ui-snapshot), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-scene-local-host"></a>
**Fixed local owned-scene host fixture (review-only).** Local adapter for that scene builder.  
*From its notes:* Companion to native MathdotOwnedScene at # (native fixture and scope). … This adds a local in-process GDScript adapter and isolated test launcher, not a network server or a new globally enabled engine feature. … No retry of mutations after an uncertain error. … Native failures may seal host and clear cached entries/token; responses preserve commit-attempted, rolled-back and disk-write-attempted signals, never silently retry.  
*Related:* [native-owned-scene-stdio-host](#native-owned-scene-stdio-host)  
*Where:* [`mathdot/research/native-owned-scene-local-host`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-scene-local-host), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-owned-scene-stdio-host"></a>
**Bounded local stdio MCP owned-scene fixture (review-only).** The scene builder as a local tool server.  
*From its notes:* This is an actual local stdio JSON-RPC/MCP client/server fixture over the verified fixed owned-scene adapter, not a general-purpose MCP control bridge. … Parent revision #: native local adapter integration was validated by root in five clean isolated profiles, 154 checks; only explicit save changed the fixed scene. … This new stdio successor still requires its own native test on matching editor build. … Do not run this launcher for an untrusted editor executable or project.  
*Sources:* [modelcontextprotocol.io/specification/2025-06-18/basic/trans](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)  
*Related:* [native-owned-scene-local-host](#native-owned-scene-local-host), [native-material-mcp-fixture](#native-material-mcp-fixture), [native-terrain-mcp-fixture](#native-terrain-mcp-fixture)  
*Where:* [`mathdot/research/native-owned-scene-stdio-host`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-owned-scene-stdio-host), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-project-manifest"></a>
**Trusted project manifest native read-only inventory experiment.** Agent tools: list the files of a project and notice changes.  
*From its notes:* Launcher generates two original small synthetic projects in isolated temporary directories, with different scene/resource layouts and fixed local allowlisted logical IDs. … Exact manifest SHA-256 is the revision; existing declared file bytes are verified before and after capture. … Explicit planned missing resources report missing; changed or deleted previously-present bytes refuse stale revision. … Unlisted dependencies and unsupported resource types fail closed.  
*Related:* [native-project-validation-fixture](#native-project-validation-fixture), [native-agent-interface](#native-agent-interface)  
*Where:* [`mathdot/research/native-project-manifest`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-project-manifest), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-project-validation-fixture"></a>
**Native headless fixed-project validation report.** Agent tools: check a project for missing files and broken scripts.  
*From its notes:* Native report uses a fixed SceneTree validator. … Clean and warning-only projects load/instantiate the exact PackedScene with script and Curve and free it without attaching to the running tree. … Error prerequisites suppress scene load/instantiation. … Native script parse diagnostic is intentional for the broken fixture and explicitly checked; no arbitrary file scan or loading.  
*Related:* [native-project-manifest](#native-project-manifest)  
*Where:* [`mathdot/research/native-project-validation-fixture`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-project-validation-fixture), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-release-mcp-dual-era"></a>
**Dual-era local release-fixture protocol proof.** Tool server that speaks the old and the new protocol.  
*From its notes:* A narrow compatibility experiment on the previously tested local release MCP fixture, not a general build service or a production MCP implementation. … A trusted local operator supplies an absolute engine executable. … Tests verify identical tool catalog, direct modern calls without discovery, metadata/error shapes, legacy initialization, native semantic pack-only execution and diagnostics, stale revisions, extra argument rejection, operation caps, and source hashes.  
*Sources:* [modelcontextprotocol.io/specification/2025-11-25/basic/lifec](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [modelcontextprotocol.io/specification/2026-07-28/basic/versi](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [modelcontextprotocol.io/specification/2026-07-28/basic](https://modelcontextprotocol.io/specification/2026-07-28/basic), [modelcontextprotocol.io/specification/2026-07-28/basic/trans](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) and 1 more in the notes  
*Related:* [native-release-mcp-fixture](#native-release-mcp-fixture), [native-material-mcp-fixture](#native-material-mcp-fixture), [native-terrain-mcp-fixture](#native-terrain-mcp-fixture)  
*Where:* [`mathdot/research/native-release-mcp-dual-era`](https://github.com/kasherdata/Mathdot/tree/2ce6d0b26271070a6e78ccc5c2735475bcbf2ea9/mathdot/research/native-release-mcp-dual-era), branch `review/native-mcp-current-integration-20261228`, commit 2ce6d0b262, 2026-12-28

<a id="native-release-mcp-fixture"></a>
**Local fixed Mathdot release MCP fixture.** Tool server that packs a test project.  
*From its notes:* This is a narrowly scoped stdio protocol demonstration, not a general build service. … It stages two original synthetic fixture families already committed in Mathdot # under mathdot/research/native-release-pack-fixture and mathdot/research/native-project-validation-fixture. … Input line limit is 8192 bytes; returned output/log read limit is 65536 bytes. … Ordinary completion and handled failure use disposable temporary directories.  
*Related:* [native-release-mcp-dual-era](#native-release-mcp-dual-era), [native-release-pack-fixture](#native-release-pack-fixture), [native-material-mcp-fixture](#native-material-mcp-fixture)  
*Where:* [`mathdot/research/native-release-mcp-fixture`](https://github.com/kasherdata/Mathdot/tree/2ce6d0b26271070a6e78ccc5c2735475bcbf2ea9/mathdot/research/native-release-mcp-fixture), branch `review/native-mcp-current-integration-20261228`, commit 2ce6d0b262, 2026-12-28

<a id="native-release-pack-fixture"></a>
**Native release-pack fixture.** Test that packs a small project and checks its content.  
*From its notes:* A bounded original synthetic Godot project, one fixed Linux export preset, one scene/script and a Curve dependency. … Trusted launcher only: python run.py /absolute/local/godot (or PATH godot). … No arbitrary caller project, profile, command or output arguments. … Then bad named preset and missing preset file in a local temporary copy must fail actual native command with no generated pack.  
*Related:* [native-release-mcp-fixture](#native-release-mcp-fixture)  
*Where:* [`mathdot/research/native-release-pack-fixture`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-release-pack-fixture), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-structural-scene-edit"></a>
**Native typed scene editing (fixture-only review).** Agent tools: add, move and remove objects in a test scene.  
*From its notes:* Experimental editor-only MathdotEditorSceneEdit, deliberately separate from existing position transaction. … Bounded 512 nodes/depth32, 16 commands, one leaf structural operation per batch plus distinct position updates. … This is not database atomicity: prior redo may be discarded; failed action's redo may remain; no claim of generic recovery. … Do not replay the sealed failed action or use this in a production project.  
*Related:* [mcp-owned-coin-scene-acceptance](#mcp-owned-coin-scene-acceptance), [registered-role-edit](#registered-role-edit), [native-editor-position](#native-editor-position)  
*Where:* [`mathdot/research/native-structural-scene-edit`](https://github.com/kasherdata/Mathdot/tree/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/mathdot/research/native-structural-scene-edit), branch `review/native-structural-scene-edit`, commit edf98d6e89, 2026-12-27

<a id="native-terrain-edit-fixture"></a>
**Fixture-only heightfield grid edits.** Agent tools: change height values of a small terrain without touching a shared copy.  
*From its notes:* A Godot 4.8 EditorPlugin test, no native C++ patches or MCP endpoint. … Fixed script-local synthetic scene has two CollisionShape3D nodes sharing one original 4×3 HeightMapShape3D. … Capture snapshots bounded cell arrays, both native shape/node IDs, exact fixture root and editor history version. … Copy-on-write validation preflights and checks postcondition, seals fixture service if postcondition fails; does not claim atomic recovery from arbitrary postcommit errors.  
*Where:* [`mathdot/research/native-terrain-edit-fixture`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-terrain-edit-fixture), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-terrain-mcp-diagnostics"></a>
**Fixed terrain per-cell diagnostics successor (UNRUN / review only).** The same with clearer refusals.  
*From its notes:* Ridge Courier challenge observed a legitimate requested terrain row batch x0..3,z1 heights [-.5,0,.5,1] refused with only "no change" because x2 was already .5. … Changed-only explicit resubmit x0,1,3 succeeded, stale request refused, native undo restored original. … Original project, scenes and plugin.cfg bytes preserved. … apply_fixture_terrain: same original bounded atomic transaction, now returns diagnostics on cell validation failures and success.  
*Where:* [`mathdot/research/native-terrain-mcp-diagnostics`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-terrain-mcp-diagnostics), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-terrain-mcp-fixture"></a>
**Fixed terrain grid local stdio MCP proof.** The same through a local tool server.  
*From its notes:* The host copies only the five fixed fixture source files into an internally owned temporary project, starts one headless local editor with fresh profile, and offers exactly three tools on a single local stdio MCP session, protocol 2025-11-25. … No caller project or resource paths, scripts, generic fields, commands, or network endpoint. … Token is local optimistic state identity, not authorization. … JSON numbers normalize to the native integer coordinates and float height.  
*Related:* [native-material-mcp-fixture](#native-material-mcp-fixture), [native-release-mcp-dual-era](#native-release-mcp-dual-era), [native-owned-scene-stdio-host](#native-owned-scene-stdio-host)  
*Where:* [`mathdot/research/native-terrain-mcp-fixture`](https://github.com/kasherdata/Mathdot/tree/7bfecda3760df8d0405e757d108ad04a6bf45a72/mathdot/research/native-terrain-mcp-fixture), branch `review/native-material-profile-studio`, commit 7bfecda376, 2026-12-28

<a id="registered-role-edit"></a>
**Trusted registered role native editor fixture.** Agent tools: edit objects by their role (target, lamp) instead of by name.  
*From its notes:* Two original synthetic scenes retain distinct root names (Gallery and Observatory), paths and real hierarchy/mesh types (BoxMesh, SphereMesh). … Internal launcher/test-owned profile registry maps fixed target/control/lamp roles to native nodes, no canonical filename or root rename, caller paths, arbitrary property/method/script/commands, or actual project data. … Protected shared material aliases preserved via COW. … A single native EditorUndoRedoManager action for four fields.  
*Related:* [native-structural-scene-edit](#native-structural-scene-edit)  
*Where:* [`mathdot/research/registered-role-edit`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/registered-role-edit), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="unified-fixture-studio"></a>
**Unified local synthetic fixture studio (one MCP endpoint).** Agent tools: one local server for materials, animation and imports.  
*From its notes:* studio.cjs accepts JSON-RPC over a single local stdio pipe, one MCP 2025-11-25 lifecycle and a typed ten-tool catalog. … Cross-route wrong session fails against the targeted native preview's session; no client-provided routing endpoint. … First run: 32/32 checks, max analytical pose error 8.#-8, preview_advance_bracketed_import=true. … Exact final strengthened run: 33/33 passed, max analytical pose error 8.#-8, preview_advance_bracketed_import=true.  
*Related:* [native-material-mcp-fixture](#native-material-mcp-fixture), [native-terrain-mcp-fixture](#native-terrain-mcp-fixture), [native-editor-job-queue](#native-editor-job-queue)  
*Where:* [`mathdot/research/unified-fixture-studio`](https://github.com/kasherdata/Mathdot/tree/7bfecda3760df8d0405e757d108ad04a6bf45a72/mathdot/research/unified-fixture-studio), branch `review/native-material-profile-studio`, commit 7bfecda376, 2026-12-28

### Ran on a graphics card (3)

<a id="c-earlier-tests"></a>
**Were the earlier tests done correctly?.** Audit of the recorded results: pictures and correctness hold up in a rerun, many speed claims don't (some couldn't have shown a loss under 25 %). 116 checks lack data to verify.  
*From its notes:* Checked on 2026-12-30 by Claude in the cloud, for the research from before the applied-research batches. … Engine: mathdot-4.8 at 880e4780c3, built on Linux. … Cutout textures, "88.9% less error": that compares with plain mipmaps. … Rows failed where w = dd + aterm was below about 2e-13, and passed above it. w w w drops below the smallest normal 32-bit number there, so the driver most likely computes 1 / (w sqrt(w)) as one over the root of w w w.  
*Where:* [`mathdot/checks/earlier-tests`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/checks/earlier-tests), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-gpu-paired-fixtures"></a>
**Quantitative paired real GPU microdetail fixture.** Runner for paired picture and time tests of fine-detail shaders on a Radeon card.  
*From its notes:* Local fixed experiments; tested on AMD Radeon RX 9060 XT Vulkan 1.4.367 Forward+, native editor Windows SHA # (d58d013 plus tested LTC2 includes). … Only deterministic phase in place of TIME, forced mode branch, and a calibration ramp are inserted in copied shaders. … All sampled shader color predictions within three 8-bit levels (max .00381); no observed accepted raw red envelope flags (includes 3/255 color slack, not a FP32 formal proof).  
*Where:* [`mathdot/research/native-gpu-paired-fixtures`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-gpu-paired-fixtures), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-gpu-smoke"></a>
**Real Vulkan fixture smoke test: LTC2 shader include regression.** Short graphics card test that the area light and other shaders compile and draw.  
*From its notes:* It rejects shader or script errors independently of process exit and reports retained logs/images/summary path. … Fixed frame cap and process timeout; no arbitrary scene selection, no production project edit. … First non-headless renderer smoke produced images and exited 0, but 120 ERROR lines per scene, all shader parse errors rooted in mathdot_ltc2_uv being undefined in the area-light include (downstream pipeline nulls).  
*Related:* [native-area-gi-smoke](bounced-light.md#native-area-gi-smoke)  
*Where:* [`mathdot/research/native-gpu-smoke`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-gpu-smoke), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Works on paper (8)

<a id="agent-rig-validation"></a>
**Bounded native rig readiness fixture.** A small, closed test that a rig, its skin and a clip fit together before use.  
*From its notes:* Working prototype, not an engine feature or importer. … Uses an original two-bone three-vertex mesh, identity mesh/skeleton spaces, direct sibling nodes under one fixture container, one named animation library clip. … No filesystem paths are accepted, and no asset is attached to the SceneTree or played. … Independently rerun on default-only Mathdot 4.8 headless fix gate binary #: all eight fixture reports matched, VALIDATION_FAILURES=0.  
*Where:* [`mathdot/research/agent-rig-validation`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/agent-rig-validation), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="bc4-quality-editor-wrapper"></a>
**BC4 quality editor wrapper (unregistered source review).** Editor tool around the better BC4 search; never registered in the engine.  
*From its notes:* These dedicated files are deliberately not registered in ClassDB yet. … No shared registration edit, no core/default/import/profile change, no PC/GPU. … Explicit static API MathdotBC4Quality.compress_r8(source: Image, quality_mode: int, exact_node_budget: int=8000000) - Dictionary. … Output creation failure returns native baseline.  
*Related:* [periodic-uv-editor-authoring-helper](textures.md#periodic-uv-editor-authoring-helper), [native-editor-run-snapshot](#native-editor-run-snapshot)  
*Where:* [`mathdot/research/bc4-quality-editor-wrapper`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/bc4-quality-editor-wrapper), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="editor-doc-lifecycle"></a>
**Deferred editor documentation work after shutdown.** The editor can crash on exit when documentation is still being built. Reproduced and patched in a test.  
*From its notes:* Two editor API versions (same CORE API HASH 2773156685, EDITOR API HASH 268265113 and 4047345387) were run using exactly the same disposable structural fixture and project/XDG cache. … All structural assertions passed, but both unpatched mixed-version transitions regenerated the editor help cache and exited 134 after the fixture requested exit, emitting null EditorNode singleton from is_cmdline_mode. … Late deferred work must not use freed documentation/editor state.  
*Related:* [periodic-uv-editor-authoring-helper](textures.md#periodic-uv-editor-authoring-helper)  
*Where:* [`mathdot/research/editor-doc-lifecycle`](https://github.com/kasherdata/Mathdot/tree/2fed6d5671fab1b9b56ac8c38c7c423e83b5b3a0/mathdot/research/editor-doc-lifecycle), branch `review/editor-doc-lifecycle`, commit 2fed6d5671, 2026-12-27

<a id="gltf-camera-color-pointer-units"></a>
**glTF animation pointer camera and color unit consistency.** Import fault: animated orthographic size and colors use the wrong units.  
*From its notes:* Proposed strict supported subset: preserve authored x/y and viewport framing mode, map ymag→2ymag for KEEP_HEIGHT, xmag→2xmag for KEEP_WIDTH, inverse /2 at export. … Independent offline bounded alternative for existing track format: on a candidate subinterval let u=E(a)+t(E(b)−E(a)). … On power branch, absolute scalar error extrema occur at boundaries, sRGB knee or stationary D'(u)(E(b)−E(a))=(b−a). … Future native error budget needs actual float/serialized time/key rounding.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/Obj](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/ObjectModel.adoc), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md)  
*Where:* [`mathdot/research/gltf-camera-color-pointer-units`](https://github.com/kasherdata/Mathdot/tree/28679ca8890eb48a93794b042432d89fae93ddc0/mathdot/research/gltf-camera-color-pointer-units), branch `review/gltf-camera-color-pointer-units`, commit 28679ca889, 2026-12-29

<a id="gltf-core-material-defaults-and-specgloss"></a>
**glTF core material defaults, AO strength and emission roundtrip (REVIEW).** Import and export differ from the glTF standard for occlusion strength, emission and old gloss materials; repeated export can brighten dark values strongly.  
*From its notes:* Independent source/model audit, no native/GPU run or source changes. … Strict glTF compatibility opt-in or importer-version migration; existing native materials and previous artistic workflows unchanged. … Deprecated supported specGloss conversion is a separate document and test asset, not missing extension support. … PBR schema # default metallic=1, roughness=1, baseColor=[1,1,1,1].  
*Sources:* [github.com/KhronosGroup/glTF/blob/main/specification/2.0/sch](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.schema.json), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/sch](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.pbrMetallicRoughness.schema.json), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/sch](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.occlusionTextureInfo.schema.json), [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#default-ma](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#default-material) and 4 more in the notes  
*Where:* [`mathdot/research/gltf-core-material-defaults-and-specgloss`](https://github.com/kasherdata/Mathdot/tree/16fde435582298696b3b760ee36f0680bf801410/mathdot/research/gltf-core-material-defaults-and-specgloss), branch `review/gltf-core-material-defaults-and-specgloss`, commit 16fde43558, 2026-12-29

<a id="gltf-punctual-light-unit-consistency"></a>
**glTF punctual lighting: strict animation units, physical adapter, range limits.** Animated glTF lamps mix radians and degrees, so cones collapse; the still picture is fine.  
*From its notes:* Native temperature tint is a separate issue: light_3d.cpp 126–135/279–288 combines native temperature with input color in physical mode; constructor default6500K (533) only nearly white. … Test chromatic neutrality separately, using known RGB ratios and same white balance/exposure. … Propose separate project-policy strict finite or scene-bound approximation with authored error/culling limit.  
*Sources:* [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/Obj](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/ObjectModel.adoc)  
*Where:* [`mathdot/research/gltf-punctual-light-unit-consistency`](https://github.com/kasherdata/Mathdot/tree/29c3eb5fa51cab66dfc2b2af5641c9fb19326c52/mathdot/research/gltf-punctual-light-unit-consistency), branch `review/gltf-punctual-light-unit-consistency`, commit 29c3eb5fa5, 2026-12-29

<a id="gltf-sampler-wrap-export-role"></a>
**glTF texture sampler wrap/export and non-base role preservation.** Texture repeat settings get lost on glTF export.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)  
*Related:* [trusted-glb-rig-export](animation.md#trusted-glb-rig-export)  
*Where:* [`mathdot/research/gltf-sampler-wrap-export-role`](https://github.com/kasherdata/Mathdot/tree/33ede6d6b4a00ad024c94643b97ba11bbf90097d/mathdot/research/gltf-sampler-wrap-export-role), branch `review/gltf-sampler-wrap-export-role`, commit 33ede6d6b4, 2026-12-29

<a id="gltf-uv-binding-transform-consistency"></a>
**glTF UV binding defaults and supported affine-transform consistency (REVIEW).** Texture transforms and second UV sets are ignored or mixed up in some glTF materials.  
*From its notes:* Source/math model only, no engine/PC/GPU changes. … Restrict to default REMAP_TO_STANDARD_MATERIAL mode and valid triangles with two or three consecutive UV accessors; … StandardMaterial3D primary roles baseColor, metallicRoughness and normal share UV1; … L62 specifically recommends transformed fallback coordinates for clients lacking extension, with original UV inside extension override.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#textureinf](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#textureinfotexcoord), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_texture_transform/README.md), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_texture_transform/schema/textureInfo.KHR_texture_transform.schema.json)  
*Where:* [`mathdot/research/gltf-uv-binding-transform-consistency`](https://github.com/kasherdata/Mathdot/tree/e04dc2fdf065e200004b125e214c08680c486764/mathdot/research/gltf-uv-binding-transform-consistency), branch `review/gltf-uv-binding-transform-consistency`, commit e04dc2fdf0, 2026-12-29

### Idea (3)

<a id="agent-game-challenge-plan"></a>
**Independent miniature game-building challenge: MCP-first, measured source fallback.** Plan for letting several agents each build a small game through Mathdot's agent interface.  
*From its notes:* Do not start game development until root confirms the renderer backlog is cleared. … A task is not satisfied by simply rerunning old fixture tests. … Independent preview root y=t/tip(cos(pit/2),t+sin(pit/2),0) error =1e-6 on known fixture. … MCP-only component opportunity: native terrain fixed 4×3 height grid read, one editable row z=1 x0..3 with exact expected prior values and heights -0.5,0,.5,1, confirm physics height data/extrema/shared control, stale refusal and undo.  
*Where:* [`mathdot/research/agent-game-challenge-plan`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/agent-game-challenge-plan), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="native-agent-interface"></a>
**Native agent compatibility: initial design and baseline.** First design for agent tools in the engine, with a list of existing ones and their licenses.  
*From its notes:* No external implementation code has been incorporated in this proposal. … Source inspection: EditorInterface already exposes resource filesystem, selection, undo manager and viewports. … EditorUndoRedoManager already maintains histories; use these rather than invent a competing undo system. … Corresponding delta messages: 366,098 bytes (271.22x smaller in this deliberately sparse-edit workload).  
*Sources:* [github.com/Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp), [github.com/Sods2/godot-mcp](https://github.com/Sods2/godot-mcp), [github.com/hybridindie/godot-mcp](https://github.com/hybridindie/godot-mcp), [github.com/rackrot/godot-mcp](https://github.com/rackrot/godot-mcp) and 14 more in the notes  
*Related:* [typed-animation-binding-design](#typed-animation-binding-design), [native-project-manifest](#native-project-manifest), [native-animation-inventory](#native-animation-inventory)  
*Where:* [`mathdot/research/native-agent-interface`](https://github.com/kasherdata/Mathdot/tree/411bb358a29a077ec1ad17aec026b94f6a6e98b6/mathdot/research/native-agent-interface), branch `review/native-agent-interface`, commit 411bb358a2, 2026-12-27

<a id="typed-animation-binding-design"></a>
**Typed local animation binding diagnostic — design / HOLD.** Agent tools: design for checking which bone an animation track moves.  
*From its notes:* This is a separate research-only design, not an exposed editor class, MCP endpoint, automation controller or capability grant. … The result is an ephemeral structural-binding report, not a cache readiness or playback/weight/retargeting assertion. … Parent native fixture independently confirmed valid Hand moves x=2, missing OldHand leaves both bone and skeleton node at zero with no warning/error; disabled stays unchanged, node-only transform moves x=2.  
*Related:* [native-agent-interface](#native-agent-interface), [frontier-rendering-labs/character-focus-authored-cell](speed.md#frontier-rendering-labs-character-focus-authored-cell)  
*Where:* [`mathdot/research/typed-animation-binding-design`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/typed-animation-binding-design), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Right but tiny (1)

<a id="obj-normal-dummy-tangent-qa"></a>
**Offline OBJ normal/dummy tangent numerical QA (HOLD; review).** OBJ import with extremely large or small normals gives invalid tangents.  
*From its notes:* Finite binary32 1e20 can give infinite squared length and resulting zero vector; … For native binary32 values, binary64 squares are safely representable (minimum squared magnitude 2^−298, maximum below 2^256, sum below 2^258), so widened normalization is a particularly strong comparator; for native binary64, this approach does not suffice. … When n=(1,1,-1)/sqrt(3), P(n)=-n, cross exactly zero. … It passed these synthetic error tolerances but minimum cross length 1.86e−9.  
*Sources:* [doi 10.1145/3061665](https://doi.org/10.1145/3061665), [doi 10.1145/355769.355771](https://doi.org/10.1145/355769.355771), [jcgt.org/published/0006/01/01/](https://jcgt.org/published/0006/01/01/)  
*Related:* [surfacetool-max-normal-scale-qa](geometry.md#surfacetool-max-normal-scale-qa)  
*Where:* [`mathdot/research/obj-normal-dummy-tangent-qa`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/obj-normal-dummy-tangent-qa), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### Record (11)

<a id="c-round17-18-integration"></a>
**Research briefs 133–137: integration scope.** Which of briefs 133 to 137 were taken: wandering, surface flow and offline tools yes, two shaders no.  
*From its notes:* Reviewed against stable mathdot-4.8 base #. … 133: optional MathdotDeadlineWalk, deadline-conditioned discrete wandering, from review/deadline-walk (14f000f0). … 134: optional MathdotSurfaceFlow, fixed connected genus-zero mesh vorticity, from review/surface-flow (582522dd). … 135: opt-in offline fitted color-texture baker, DDS mip chains and optional BC7, from review/fitted-color-textures (ca8eeb27).  
*Where:* [`mathdot/checks/round17-18-integration`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/checks/round17-18-integration), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="frontier-rendering-labs"></a>
**Mathdot frontier graphics labs (review only).** Folder of small Godot test projects for the ideas below.  
*From its notes:* All three actual Godot 4.8 official headless scenes started without script errors. … 512-regions median setup+queries 7.27ms vs dense eigensolution45.95ms, 48-regions .92ms vs .40ms (dense faster). … 512 q=.995 mean midpoint error .00236% vs equal-or-fewer-step Neumann25.28% and truncated Chebyshev239.98%; adversarial synthetic spectra. … Measured JS fixed64 173ms vs grid64 305ms and grid144585ms in one repeated run; excluding shared footprint setup.  
*Sources:* [doi 10.1145/3072959.3073620](https://doi.org/10.1145/3072959.3073620), [gerard-meurant.fr/mmq_1993.pdf](https://gerard-meurant.fr/mmq_1993.pdf), [homepages.inf.ed.ac.uk/ksubr/Files/Papers/ToG2025SpectralLTO](https://homepages.inf.ed.ac.uk/ksubr/Files/Papers/ToG2025SpectralLTO.pdf), [dlmf.nist.gov/10.12](https://dlmf.nist.gov/10.12) and 7 more in the notes  
*Related:* [gpu-acceptance-shortlist](speed.md#gpu-acceptance-shortlist), [vrs-breakpoint-challenge](speed.md#vrs-breakpoint-challenge)  
*Where:* [`mathdot/research/frontier-rendering-labs`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-rendering-labs), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="frontier-rendering-labs-research"></a>
**Research.** Scripts behind the demos.  
*Related:* [c/scent-tracker](physics.md#c-scent-tracker), [c/skinning](animation.md#c-skinning)  
*Where:* [`mathdot/research/frontier-rendering-labs/research`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-rendering-labs/research), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="graphics-first-handoff"></a>
**Graphics-first handoff (2026-12-29).** Dots' handoff of 2026-12-29: 9 of 12 hardware tests passed, 3 failed (later shown to be faults of the tests).  
*From its notes:* Claude handles implementation and PC validation for now. … This document is a research and test queue, not a merge or source reservation. … A 5,049 byte R8 trilinear lookup (33×17×9) represents normalized overlap shape and angle; model max error ~.3552 percentage points vs existing smoothstep ~15.5+ points. … 798,377 interval checks; localized synthetic candidate counts ~42% lane and ~37% subgroup lower (not GPU time).  
*Sources:* [jcgt.org/published/0008/02/01/](https://jcgt.org/published/0008/02/01/), [docs.godotengine.org/en/stable/tutorials/3d/global_illuminat](https://docs.godotengine.org/en/stable/tutorials/3d/global_illumination/using_sdfgi.html), [docs.unity.com/en-us/engine/6000.5/manual/lighting-overview/](https://docs.unity.com/en-us/engine/6000.5/manual/lighting-overview/lighting/probevolumes/fixissues/troubleshoot-light-leaks), [research.nvidia.com/publication/2024-07_area-restir-resampli](https://research.nvidia.com/publication/2024-07_area-restir-resampling-real-time-defocus-and-antialiasing)  
*Where:* [`mathdot/research/graphics-first-handoff`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/graphics-first-handoff), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="graphics-gpu-budget-handoff"></a>
**Graphics research handoff — GPU budget, 2026-12-29 evening.** Long handoff list of rendering ideas with links and commits.  
*From its notes:* Retained mean bound (K−k)/K; strongest sorted dim-light case 35% wave proxy vs fixed 33%, much lower modeled error; balanced lighting smaller benefit. … Ellipse even2% can fail; no dense hair card or universal lobe. … Smooth wet-film separable transport #: smooth incoherent dielectric coating over authored Lambert substrate, positive layer recycling, 520-byte LUT model mean diffuse-shape error .0426% vs generously fitted current clearcoat38.97%; strongest exact Fresnel+tint6.77%.  
*Sources:* [github.com/constantterm/gln](https://github.com/constantterm/gln)  
*Related:* [efficiency-memory-portfolio](speed.md#efficiency-memory-portfolio)  
*Where:* [`mathdot/research/graphics-gpu-budget-handoff`](https://github.com/kasherdata/Mathdot/tree/c4160561a4b8be7b7f21f56f9cf5e6d17ef66c71/mathdot/research/graphics-gpu-budget-handoff), branch `review/grumbus-gpu-budget-handoff-20261229`, commit c4160561a4, 2026-12-29

<a id="headless-editor-tests"></a>
**Headless editor tests.** A test file for the editor without a window; no write-up.  
*Related:* [periodic-uv-editor-authoring-helper](textures.md#periodic-uv-editor-authoring-helper), [headless-preview-callbacks](#headless-preview-callbacks)  
*Where:* [`mathdot/research/headless-editor-tests`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/headless-editor-tests), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="independent-checks"></a>
**Independent research check — 2026-12-28.** Repeats of other results: stored normal packing holds in 102,604 trials.  
*From its notes:* Bosun's exact additive ledger and octahedral vector witness were copied without alteration in #. … Independent V8 run of both seeds reproduced 51,302 vectors and 102,604 paired 16/24-bit trials (zero pointwise regression), chart-seam counterexample and signed-zero controls. … The existing unsigned 16+16 format and tangent sign half-range differ from Bosun's nominal budgets. … General point-sampled sky baseline checker was better in all 32 cases, and sharp/impulse had counterexamples.  
*Where:* [`mathdot/research/independent-checks`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/independent-checks), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="mcp-challenge-coin-corridor"></a>
**Coin Corridor — original miniature game / measured MCP-first challenge.** A small test game for agent tools; every step written as source, none through the tools.  
*From its notes:* This original, synthetic 2D game is one independent agent lane of Mathdot's practical authoring challenge, base main #. … MCP-only phase: actual trusted fixed local stdio playtest host, MCP 2025-11-25 initialize and tools/list, console engine SHA06ED7C976FD01807AF9D14138F8DA2FCC60244ACB1D5FE14F3648A86D2A2404A; paired verified GUI SHA246CBC047FC9BF71BD7B6EAD9DF4B3C090BC674BD1CE9E5BA5D0C01B46C59CA8. … Host SHA72A5BB916835922AD29042A21EF86E6DA5D01E066EF09BAA5F927E5646B28B6E.  
*Related:* [mcp-game-challenge](#mcp-game-challenge), [native-owned-game-event-log](#native-owned-game-event-log), [mcp-owned-coin-scene-acceptance](#mcp-owned-coin-scene-acceptance)  
*Where:* [`mathdot/research/mcp-challenge-coin-corridor`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/mcp-challenge-coin-corridor), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="mcp-game-challenge"></a>
**Ridge Courier — original miniature MCP challenge.** Another small test game; authoring through the tools was blocked at that time.  
*From its notes:* Stage A: blocked for original game authoring, successful genuine local stdio MCP fixed-component proof. … Stage B: complete playable source fallback, native headless 16/16 checks, and actual own-game viewport menu/play visual proof. … No part of this original game was authored via MCP. … This is a new isolated synthetic primitive game, not an old fixture renamed, not a primary game project, no assets/audio/saves/network, no editor interaction required.  
*Related:* [mcp-challenge-coin-corridor](#mcp-challenge-coin-corridor), [native-owned-game-event-log](#native-owned-game-event-log)  
*Where:* [`mathdot/research/mcp-game-challenge`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/mcp-game-challenge), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="mcp-owned-coin-scene-acceptance"></a>
**Owned authored coin game: end-to-end acceptance fixture.** Test that a scene built by the agent tools can be played.  
*From its notes:* Depends on the actual fixed scene-authoring stdio host review/native-owned-scene-stdio-host # (matching native editor from owned-scene authoring review). … This is a new original test game, not the earlier fixed pickup fixture. … If any host/geometry/runtime failure occurs, report it, preserve evidence and do not replace the actual saved artifact with a hand-authored lookalike. … Preserve input timing/route failures rather than editing assertions.  
*Related:* [native-structural-scene-edit](#native-structural-scene-edit), [native-owned-game-event-log](#native-owned-game-event-log), [mcp-challenge-coin-corridor](#mcp-challenge-coin-corridor)  
*Where:* [`mathdot/research/mcp-owned-coin-scene-acceptance`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/mcp-owned-coin-scene-acceptance), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="visible-quality-routing"></a>
**Visible-quality first: practical material and geometry acceptance routing.** Dots' list of which visible improvements to test first, by effect.  
*From its notes:* This is an evidence-ranked test plan, not a benchmark, universal perceptual ranking, or claim of implementation. … Prioritize improvements one can actually see: real silhouettes/depth, angle-dependent material response, reflected objects and indirect light, translucent foliage, wetness, eye/skin/hair detail. … On actual D3D12, mean image code error was 2.71 old relief, 2.32 bending shadows, 1.45 depth too; pixels 10 code 4.16/3.49/2.12%. … No full game source necessary for planning;  
*Related:* [efficiency-memory-portfolio](speed.md#efficiency-memory-portfolio)  
*Where:* [`mathdot/research/visible-quality-routing`](https://github.com/kasherdata/Mathdot/tree/0d5873e10410e46352d962a475946b0d1074bc05/mathdot/research/visible-quality-routing), branch `review/grumbus-visible-quality-routing`, commit 0d5873e104, 2026-12-30
