# Native high-quality SSAA detail capture (review only)

## Why

This turns the previous **synthetic actual-ray detail** result into a test of
ordinary **native raster rendering**, before proposing an engine ray-tracing
feature that does not exist. [Earlier CPU experiment](https://github.com/kasherdata/Mathdot/tree/review/quality-adaptive-actual-ray-aa-visual/mathdot/research/quality-adaptive-actual-ray-aa)
showed actual extra geometry/material shading samples can substantially improve
detail and motion stability; its images are not Godot screenshots. This separate
fixture is prepared to measure what ordinary native rendering can already do,
using only publicly supported Godot APIs. It contains no private assets, new
engine files, proprietary upscaler, or claimed hardware results.

Board checked at 329ca543aa3904f4911b45afa74a137e6a0056d1 (blob d0d7b0f985f9839ba715f19f6ef82da83947efba).
Main bf41ec6f404134866689e719403b9dfd13d73247; ledger f67696bf5ccdf2aa0294187ba9ac1fa6fc1423f2;
failed c7d37281d2a4489cb4f1eae6caff17fdd07e90d5. No overlap with GI, reflection,
skin, cloth, motion-blur or other claimed implementation files. No branch
merges/engine edits. Prior Character Focus compositing/cutout difficulties,
exact POM no visible gain, and prior microvisibility/phase-AA holds remain in
force; this is **not** selective rendering.

## Actual source and test contract

- [Viewport source](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/scene/main/viewport.cpp#L5117-L5125)
  clamps scaling_3d_scale to 0.1–2.0. It is not legitimate to set it to 4 or 8
  and claim 16 or 64 shading samples. 
- [Renderer viewport](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_viewport.cpp#L211-L250)
  falls back to bilinear for supersampling; actual internal width/height are
  clamped to 16384. 
- [Viewport docs at pinned main](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/doc/classes/Viewport.xml)
  specify MSAA primarily addresses geometry edges, not general material/texture
  aliasing; scale>1 in bilinear mode is real supersampling; TAA adds jitter
  and motion-vector history. [SubViewport](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/doc/classes/SubViewport.xml)
  has independent size/world, UPDATE_ONCE; RenderingServer.frame_post_draw
  provides synchronized texture readback. Rendering method/driver, adapter,
  version and actual output extent are printed and verified.
- [RenderingServer](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/doc/classes/RenderingServer.xml)
  exposes viewport rendering time measurements; use separate no-readback
  timings, not capture wall clock. 
- Fresh process per mode: independent TAA history. 24 stationary warmup frames,
  then 16 deterministic animated poses (camera, medallion, moving glossy object,
  moving key light). No actual physics timestep or random transforms. All modes
  share exact pose functions, aspect ratio, materials and lights. Each update
  requested once before frame_post_draw. Actual native renderer Forward+ only.
- 85,632 real embossed face triangles, individually swept rounded narrow
  3D mesh arcs, 42 separate rounded sphere beads, actual metal sphere, patterned
  enamel with 512² authored albedo and generated mips, background thin mesh
  stripes. No billboards, hidden light guesses, alpha-hash, secondary ray
  tracing, GI, or transparent materials. Warm/cool direct lamps and AGX tone map.
  The scene is a stress witness for close detail, not a photoreal game asset.
- Native regular 640×360 output: one, TAA, SMAA, MSAA4/8, optional MSAA8+TAA,
  native bilinear internal 2×, native2+TAA. Actual separate enlarged
  SubViewport: 2× (4 raster pixels per output pixel), 2×+TAA, 4× (16), optional
  8× (64). This describes output raster area/work proxy only, not actual
  fragment invocation counts. MSAA geometry samples do not imply equivalent
  material shades.
- 4× and optional 8× reference are **finite raster samples of this scene**,
  not infinite/converged truth. Use 8× to judge 4× quality convergence at
  640×360 or smaller. 8× is expensive; not a proposed game default.
- Scoring includes full-position linear-display RMS, mean RMS worst1%,
  medallion crop and temporally matched residual difference
  ((candidate_t-reference_t)-(candidate_{t-1}-reference_{t-1})). Never
  treat temporal metric as psychophysics or infer true geometry from color.

### Resolve precision

The native output here is ordinary opaque LDR after engine tone mapping. Read
PNG RGB8/RGBA8 only; refuse other formats/non-opaque images, do not guess a
transfer for HDR. Decode the sRGB transfer, average all n² samples over each
aligned output pixel in linear **display** light, then encode once for sheets.
This prevents gamma-space averaging darkening edges (black+white encodes as
0.735, not 0.5). It is not scene-linear pre-tonemap integration of HDR
radiance; tone mapping is nonlinear, so a pre-tonemap SSAA variant could differ.
Native2 is compared as actual existing engine resolve, not falsely labeled this
offline linear-box implementation. Quantization occurs before this offline
resolve. Production quality mode should integrate and resolve scene-linear
HDR with correct display treatment, and explicitly resolve all depth/alpha/
motion/compositing, not use frame readback or an offline PNG path in the game.

## PC Claude acceptance — only when Asad permits use of GPU

Use an isolated checkout/worktree and a real graphics session. No editor needed.
Test official matching 4.8 and Mathdot builds independently. Install NumPy/Pillow
in an existing permitted environment. Paths relative to this fixture.
```
python score.py --self-test
python run.py --engine /absolute/path/godot --driver vulkan --out /absolute/path/new_parse --parse-only
python run.py --engine /absolute/path/godot --driver vulkan --out /absolute/path/new_vk --modes one,taa,msaa4,msaa8,smaa,native2,native2_taa,ssaa2,ssaa2_taa,ssaa4,ref8
python score.py --captures /absolute/path/new_vk --reference ref8
python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_dx --modes one,taa,msaa4,msaa8,smaa,native2,native2_taa,ssaa2,ssaa2_taa,ssaa4,ref8
python score.py --captures /absolute/path/new_dx --reference ref8
```
If 8× fails allocation/time limits, record failure, reduce base dimensions
(e.g. 320×180 with same aspect), repeat *all* modes at that base, or explicitly
score against 4× and do not rank 4× against itself. Never silently substitute
software/compatibility/dummy for Forward+ or drop modes with adverse results.
Inspect native capture sheets for actual visible medallion, narrow gold lines,
beads, highlight, and occlusion; 1× and 8× have distinct source resolution and
must be nonblank. Review motion sequence, not just stills. Keep native TAA and
MSAA comparators even if proposed high quality wins.

For isolated viewport timing after accepted capture, use separate fresh output:
```
python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_timing --bench --modes one,taa,msaa4,msaa8,native2,native2_taa,ssaa2,ssaa2_taa,ssaa4
```
40+ warmup/sample discard (24 initial +30 timed discarded), 130 retained of
160, median/p90 GPU viewport, median CPU viewport, positive timestamps mandatory.
Repeat with Vulkan, fresh reversed run order, fixed clock/driver settings as
appropriate, and stable GPU load. The timings **exclude offline PNG resolve,
presentation, full-game work, and do not prove frame-time improvement**. Native2
includes the engine's internal scale; enlarged viewport excludes final
linear-box GPU cost. For a live optional SSAA test, measure actual production
on-screen resolve and complete game frame, VRAM and worst-case heavy scenes,
transparent geometry, postprocessing, TAA/Lod/motion, UI independent scaling,
both APIs, and real character close-ups. At 4K a 2× linear scale is already
33.18M raster pixels, a 4× linear scale 132.71M; one RGBA16F surface alone ~253
MiB / 1,013 MiB respectively, calculated, not measured allocation. No general
quality/performance promise.

Decision: **HOLD implementation until actual screenshot evidence**. Start
strong native2+TAA or direct 2×/4× full-frame quality, do not build an arbitrary
selective reraster or primary-ray reconstruction that lacks actual supported
sampling/compositing. If visually and numerically worthwhile and frame budget
permits, expose as adjustable optional quality tier; compare high-quality
alternatives in the actual game. If direct full SSAA already gives expected
detail at acceptable cost, no new algorithm is necessary.

## Verified here vs still pending

Measured cloud CPU: Python runner AST parse PASSED; scoring independent controls
for gamma, exact 2× box, transfer roundtrip and tail/RMS PASSED. Official Godot
4.8 stable 6b1d9928d exists on cloud, but this workspace is read-only (cannot
create the project/script or image output there). GDScript source and API checked
against pinned documentation; native parser, scene construction, rendering,
screenshot, actual hardware timestamps and game improvement **NOT RUN**.
No owner PC accessed. Before interpreting any score, first run parse and actual
capture gate. A source-only fixture is not a visual evidence receipt.
