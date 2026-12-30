# Authored relief hardware acceptance fixture (PC Claude handoff, not yet executed on GPU)

This is an isolated runnable Godot project. **No PC, real GPU, production code or engine build was run or modified by this research lane.** Prior CPU software-raster pictures are not actual Godot screenshots. This fixture exists to collect those independently on the real hardware. Board read 1c7ef426b6277ffd97c4e4c5770d495564014e7d, base Mathdot main 80acbce3de5f80060be41e9946275293a84d410a. No reserved rendering source touched. Source pinned 9254336fd6adf5d3e63ac215fe1f9965283447f4; actual mesh resource outputs b945dbc1c66b0cb072a12372acac91e769b58e01. The underlying exact research is [6e7f8ba316e93608ecd6f7848ad75d9c81ed8400](https://github.com/kasherdata/Mathdot/tree/6e7f8ba316e93608ecd6f7848ad75d9c81ed8400/mathdot/research/certified-heightfield-relief-import).

## Actual included geometry

16 compressed binary Godot 4.8 resources in assets/: 14 ArrayMesh, two 33×33 RF float height Images. These are the actual qualified original one-metre wave and pit heightfields, not a new scene or substitute shader geometry. Source native vertices/indices are from actual Godot ImporterMesh LOD output in the prior witness; selected vertices compacted into a single standalone ArrayMesh with original UVs, source normals and **no generated LOD list**. Adaptive uses the previous locked-perimeter stitched mesh, same source. Float32 quantization of the actual input positions re-evaluated by the source-relative height error algorithm before Godot resource generation. Actual resource readback exactly matched position, UV and index arrays in CPU native generator; height image bytes exactly matched. Normalized vertex normals may be internally packed by Godot, so not claimed byte-exact; material shader computes same analytic authored normal field on all geometry candidates.

| case | tolerance, mm | full tris | actual native tris / max error mm | adaptive tris / max error mm |
|---|---:|---:|---:|---:|
| wave1 | 1 | 2048 | 1024 / .535 | 696 / .897 |
| wave2 | 2 | 2048 | 512 / 1.468 | 556 / 1.864 |
| wave4 | 4 | 2048 | 512 / 1.468 | 280 / 2.848 |
| pit1 | 1 | 2048 | 512 / .731 | 562 / .995 |
| pit2 | 2 | 2048 | 512 / .731 | 448 / 1.479 |
| pit4 | 4 | 2048 | 256 / 3.007 | 346 / 2.761 |

Wave1, wave4 and pit2 are prior triangle-count winners, wave2, pit1 and pit4 are native-winning controls. Same tolerance is not same exact geometry; check visible quality against full and other candidate. Prior full wave ~0.00048mm, pit .731mm. The refused brick/rough and limited stone import cases are deliberately **not generated**; no automatic fallback or attempt to claim a heightfield certificate outside prior scope. No holes/overhang, no geometry recovered from non-height textures.

A 24×24 grid of 576 instances nominal uncull panel primitives 1,179,648 full; wave1 native 589,824/adaptive 400,896; wave4 native 294,912/adaptive 161,280; pit2 native 294,912/adaptive 258,048. Actual submitted count depends on view/frustum and shadow splits; repeated instances share one mesh, so unique mesh residency not multiplied by 576. Counts are planned geometry, **not measurements**.

## Test design

- Same orthographic-like authored planar asset shown with actual perspective Godot camera. Fixed deterministic orbit by frame index, elevation 8–62 degrees, same UV, one shared material and actual Godot spatial lighting, same floor receiver and directional sun; close 1 panel or dense 576 (grid configurable 1–64). No animation or texture/material change. Four texel fetches reconstruct source analytic piecewise-bilinear slope, world-space normal transformed to view, independent of triangle tangent or approximation. All full/native/adaptive use exactly the same shader; geometry depth and visibility remain actual mesh geometry. It is a synthetic test, not a production material pipeline; per-pixel slope UV field cost is shared.
- Native selected LOD already compacted and locked perimeter, not full mesh plus competing loaded LODs. No surface LOD lists in any resource; viewport mesh_lod_threshold 0; same lod_bias. Shadow on and off runs (one directional light, same max shadow distance and atlas config). Native shadow/culling behavior remains renderer dependent. No TAA/MSAA/FXAA, vsync disabled and no explicit FPS cap; driver may override. Same requested 1280×720, check returned actual resolution and renderer.
- Normal plane sits at authored maximum height, computes same analytic source normal field, no relief geometry. POM plane uses a distinct explicit 64-step downward ray plus six bisection steps in source height range, with out-of-domain/no-hit discard. It samples actual authored height, does not write fragment depth; cannot produce real displaced silhouette/occlusion or geometrically correct shadows. At grazing the fixed steps can miss thin features. No artificial exact hidden geometry. This is an actual Godot shader implementation of conventional approximate UV traversal, not the native StandardMaterial3D heightmap or previous ideal-proxy POM reference. Test plane/POM as distinct visual comparator with shadows **off**; never treat as equivalent geometry or universal speed baseline.
- Timing rows captured after warmup and per actual frame_post_draw signal: wall interval, viewport CPU/GPU measured ms, visible objects/primitives/draws, shadow objects/primitives/draws. GPU timestamp valid fraction must be ≥90% nonzero; zero or unsupported times are not a GPU performance measurement. Screenshot capture happens after timing, 8 settle frames per fixed overhead/ordinary/grazing pose. Actual renderer timestamps may be delayed; aggregate per run and phase medians, not precise per-frame causal pairing.
- No screenshot or GPU timing uploaded yet. No actual shader backend compile in headless dummy. First hardware step is smoke one full/native and one POM run to verify shader compilation, face winding visibility, source height texture sampling and screenshot contents. If black/blank, wrong backend, invalid GPU timings or shader errors, stop and inspect rather than comparing numbers.

## Run on PC when owner authorizes

No editor opening required. Use a separate checkout of this review branch or copy this self-contained folder (including assets/) into an isolated worktree; no engine source changes or project modifications. Point the executable at the owner-authorized real Godot or Mathdot build with Vulkan first, then D3D12 only if supported. Keep all other GPU work idle during timings (don't run comparative instances in parallel).

Quick visual smoke (PowerShell, from this folder; adjust engine and output paths explicitly):

```powershell
& $Engine --path . --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --script benchmark.gd -- --case=wave1 --tier=full --scene=close --shadows=0 --frames=60 --warmup=30 --screens=1 "--out=C:/Temp/heightfield-wave-smoke"
```

Repeat with unique output directories for tier native/adaptive/normal/pom. CLI accepts case wave1/wave2/wave4/pit1/pit2/pit4, tier full/native/adaptive/normal/pom, scene close/dense, shadows 0/1, grid 1–64, frames 30–3600, warmup 2–3600, screens 0/1, out directory. No `--headless` for actual measurements; benchmark explicitly refuses that display mode with exit 2.

Full matrix (single process at a time; for quick pilot choose `-Cases wave1` first):

```powershell
.\run_matrix.ps1 -Engine "C:/path/to/mathdot.exe" -Output "C:/Temp/heightfield-vulkan" -Driver vulkan -Cases wave1,wave4,pit2 -Grid 24 -Frames 240 -Warmup 120 -CloseVisuals
```

For each selected case and shadow setting, bracket full/native/adaptive/adaptive/native/full; geometry 36 dense runs for all three primary cases, 2 per tier per setting. CloseVisuals optionally adds 24 independent close visual runs, POM/normal shadows off. Add three native-winning controls when useful. PowerShell script rejects existing run directories, different driver/method or inadequate nonzero GPU timings. Script prepared but not tested on Windows. Use same renderer/driver/resolution and engine build across tiers. Rerun if boost clocks/thermal throttling, background tasks, VSYNC cap, frame-time outlier, or GPU timings unstable; don't equate one synthetic speedup with game FPS.

Each run outputs engine.log (matrix wrapper), frames.json and optional 3 PNGs. Analysis: `python analyze.py C:/Temp/heightfield-vulkan > analysis.json` (NumPy/Pillow). It groups by adapter/driver/method/engine/resolution/case/scene/shadows/instances, reports medians and p95/p99 by run, phase medians, visible and shadow counters, and optionally RGB screenshot code-difference versus full. Pixel comparison is not perceptual metric; visually inspect full/native/adaptive at silhouette, pits, wave boundaries, shadow edge, and moving camera. Check native-winning controls remain sensible. For a provisional acceptance ask for repeatable adaptive GPU win beyond run variance (e.g. >3% **and** >0.1 ms in dense workload), no new visible cracks/holes or unacceptable shadow detail, no meaningful degradation versus native under same tolerance. Native winner or tie remains the default; no claim universal. Include actual measurements back in review or PC Claude's board before any integration.

## Verified cloud CPU/headless acceptance

Official Godot 4.8 stable 6b1d9928d. Generated/reloaded all 16 binary resources; resource validator checks 14 mesh array counts, clockwise winding, zero auto-LOD list through public ImporterMesh API, two finite 33×33 RF heights and two shader resource loads (18 checks). 69 successful actual headless scene constructions: all six cases × five tiers × shadows off/on close (60), and three primary × full/native/adaptive with 576 instances and shadows on (9). No errors/warnings in those 69. API probe 7 rendering server methods, 5 viewport properties; no render timing called. Headless benchmark expected refusal exit2. Python analysis and generation syntax compile. Logs archived; shader code loaded as resource but actual backend compile, visual screenshots, GPU timing, actual counters and Windows runner validation pending.

## Rebuild resources if necessary

Using original source branch 6e7f8ba... checked out in another folder, reconstruct native.json as described in its README from archived compressed per-asset native outputs; ensure that folder includes relief.py, wave-result.json, pit-result.json. In this fixture folder: `python prepare.py <prior-folder> .` creates raw source JSON and manifest (raw source SHA in manifest); `godot --headless --path . --script generate.gd -- fixture_source.json` creates actual resources. `godot --headless --path . --script benchmark.gd -- --validate-only=1` and scene-check flag validate without GPU. Resource SHA256/Git SHA/bytes in resource-hashes.json. Actual binary fixtures already supplied, generation unnecessary for PC smoke; exact native source and previous math/measurements remain independently archived.
