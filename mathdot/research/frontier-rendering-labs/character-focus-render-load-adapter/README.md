# Same-process real renderer load adapter for synthetic Character Focus workload

Research only; prior revision-sealed fast placement fixture actual PASS, combined placement median216µs, warm selector163µs. This public adapter intentionally does **not** contain a private game, private scene paths, saves, assets or any production changes. It is a candidate stress/compatibility fixture, not a claim real hair/material/world eligibility.

## Design

Reusable Node `load_probe.gd` extracted from exact fast-placement synthetic fixture; companion `sealed_compositor.gd` and `tracked_card.gd` are copied unchanged. It creates its own sealed compositor/child baseline and local4× GPU viewports in a **separate owned World3D**. The passed actual game viewport is measured but never added to the owner, never used as a source texture, never inspected to classify its assets, and never edited. Explicitly attempts and refuses non-owned world contract and checks world identities differ. It does not augment real game hair, lighting or character mesh. Synthetic authored binary cutout fixture is genuine eligible geometry only under its own camera and material/ownership constraints; arbitrary actual game world remains refused. The offscreen synthetic GPU output need not be drawn into game view; UPDATE_ALWAYS gives representative extra same-process renderer workload without covering game pixels. Ultimate real in-world composition needs separate authorized authored eligible test scene, no private asset publication.

Use same promoted baseline engine binary, Vulkan Forward+, game resolution and settings and reproducible actual workload. No pressure calibration, GPU filling or concurrent stress processes. Keep normal cap/vsync and fixed camera/load, deterministic replay or simulation paused if preexisting benchmark freezes after setup; do not alter normal game settings or save paths. The adapter's node process ALWAYS lets test frames finish even if existing benchmark pauses. Synthetic native pixel limits remain <= prior 49,152 local4× plus 256×192 baseline and canvas. No full4× reference under private game load, no CPU readbacks during measurement, no new pressure load beyond bounded synthetic views.

### Three separate profiles

- R `real_only`: actual game renderer only, synthetic viewports disabled (resources remain allocated inside this same-process adapter; for true zero-allocation memory baseline use an independent run without adapter).
- A `bypass`: actual game + synthetic full1× and GPU baseline-bypass canvas. Local crop disabled.
- B `enhanced`: same actual game + synthetic baseline, bounded projected local4× and GPU texture-backed canvas composite.

Order R A B B A R within each reproducible workload; use independent matched runs if world state cannot be held constant. Defaults 20 settle and 24 measured frames/profile; six blocks 264 frames, no workload escalation. Settle/sample counts bounded 1–120 frames. Timing collects game and synthetic full/crop/composite actual per-viewport GPU durations, game render CPU time, global frame-setup CPU, game visible primitives/draw calls, frame wall interval, synthetic and combined sums as **proxy only** (not present latency or critical path), native timing missing counts, guard wall and unchanged no-revalidation. Frame intervals are capped/scheduling-sensitive; don't convert timestamp proxy to FPS. Compare paired medians/distributions and game primitives/draw count across R/A/B. If actual scene changes substantially or timestamps are missing, mark inconclusive rather than asserting speedup/cost. Compare R vs A overhead and A vs B incremental candidate separately. No automatic resource/VRAM increase or pressure threshold changes. Do not extrapolate synthetic cost to actual eligible hair or full renderer integration.

Final acceptance outside timing: GPU composite actual output compared to independent CPU display-linear box oracle, exterior exact and max interior <=2 8-bit code values. Then actual owned foreground moves: dirty owner must bypass byte-exact, fast projection/placement reseal with original independent oracle and no structural validation change, one-draw moved GPU output compare. Final snapshot only; no per-frame CPU readbacks in profiles. Previous full4× visual quality/occlusion acceptance was separate known fixture; this does not retest actual game world lighting or arbitrary hair correctness. Final result includes failure list and explicit game-world refusal. Existing game benchmark should separately verify game scene remains alive, expected scripts/resources and save isolation, existing visual baseline if desired.

## Local integration into authorized isolated game checkout

Copy **only** `load_probe.gd`, `sealed_compositor.gd`, `tracked_card.gd` into a locally ignored test-only directory (e.g. `res://_mathdot_load_probe/`), do not publish game's source/assets or change gameplay. Relative preloads expect siblings. In an existing isolated benchmark runner, after loading and settling the actual scene and choosing its true viewport:

```gdscript
var Probe = load("res://_mathdot_load_probe/load_probe.gd")
var probe = Probe.new()
get_tree().root.add_child(probe) # use root.add_child(probe) in a SceneTree runner
var ready: bool = await probe.prepare_probe(actual_game_viewport)
if ready:
    for mode in ["real_only","bypass","enhanced","enhanced","bypass","real_only"]:
        var row: Dictionary = await probe.measure_profile(mode,20,24)
        print("FOCUS_LOAD_ROW=",JSON.stringify(row))
    await probe.final_acceptance()
var summary: Dictionary = probe.report()
print("FOCUS_REAL_LOAD_PROBE=",JSON.stringify(summary))
probe.queue_free()
```

Use actual existing game viewport, not synthetic/root substitute if scene uses a SubViewport. One benchmark runner per isolated scene, reuse known safe test save conventions (do not import unrelated assets or read sensitive content). Preserve baseline scene startup and player state, no interaction with game code. If exact scene startup needs local runner-specific integration, use existing benchmark script/adapter pattern rather than modifying production. Results can stay in private local log; only summarize sanitized measured counts/costs. Never upload private scene files into public Mathdot repository.

## Public standalone smoke

`test.gd` and `project.godot` create a small public 9-box actual-root-renderer stand-in solely to verify adapter wiring, not real-game stress.

    godot --path mathdot/research/frontier-rendering-labs/character-focus-render-load-adapter --rendering-method forward_plus --rendering-driver vulkan --script res://test.gd > focus_load_smoke.log 2>&1

Visible Forward+ only. Smoke cap30, 180s suggested host timeout; real adapter leaves cap untouched. JSON `FOCUS_REAL_LOAD_PROBE=`, exit0 only correctness PASS, exit1 failure, exit2 unsupported. Timing rows individually MEASURED or INCONCLUSIVE. Author uncompiled/unrun. Actual private game compatibility is **pending** until isolated local runs; no speedup or real-character claim. No engine/main/default changes.

## First actual smoke and syntax-only successor

Actual public smoke at 3193f3e **FAIL** before scene/runtime validation: Node-native `owner` member conflicts with the adapter's RefCounted seal variable (line6); initial smoke then called .new on invalid script and stalled until only that fixture was terminated. Original scripts unchanged. `load_probe_typed.gd` renames that identifier to `focus_owner`; no ownership, material, timing, geometry, visual, refusal or other logic/gates changed. Checked declared members/functions against Node.xml, only `owner` collision found. `test_typed.gd` uses dynamic load + Script.can_instantiate and explicit exit1 on invalid script/instance, rather than continuing to .new after parser failure. Run `--script res://test_typed.gd`. For isolated actual game copy/install `load_probe_typed.gd` as the adapter file (plus unchanged sibling owner/tracked scripts). Author uncompiled/unrun. No game result yet.

## Public smoke and actual local-game compatibility result

Typed public synthetic smoke **PASS** all profiles and final mutation/dirty bypass/movement. Separate isolated local real-game runs (two workloads) both **FAIL** at `owned synthetic validation seals` in adapter preparation; separate game-world refusal true, no timing profile rows. The original failure is preserved; no performance result for actual game yet. Prior startup and game isolation runner retained. Cause not established from the original log; do not assume project settings or paused scene, and do not relax guard.

Observational successor `load_probe_diagnostic.gd`: exact same validator, conditions, revision rules, geometry, workloads, and fallback. Wrap structural validator to save actual return value, record before/after owner tickets and exact structural-vs-placement stage on failure. Print `FOCUS_REAL_LOAD_SEAL_DIAGNOSTIC=` only on seal failure. Include guard reason, failed synthetic subject index/class/instance properties, first differing stored property or image metadata/canonical invalidation in registered synthetic mesh/material/texture/environment (no texture readback), direct-child classes/manifest counts, paused/process flags, synthetic and actual game viewport dimensions/render settings, exact synthetic camera/crop transforms and projection/settings, support bounds, world equality/difference and cache/revision state. No traversal of private game nodes/resources, no private paths/assets. Add diagnostic records to final adapter report. This is intended to distinguish state changes, actual typed property mismatch, foreign child, differing world or ticket invalidation from a placement validation failure. Only after native diagnostic identifies exact cause should a separate source correction be considered. `test_diagnostic.gd` is the standalone fail-closed smoke; for local runner use `load_probe_diagnostic.gd` with unchanged sibling scripts. No eligibility or acceptance gates weakened. Author uncompiled/unrun.
