# Native HDR layered cinematic depth of field fixture

**Status: source-ready review only.** No production renderer files, default
changes, engine build, owner PC/GPU access, or native render results.
Previous [actual CPU study](https://github.com/kasherdata/Mathdot/tree/review/cinematic-4d-aperture-detail/mathdot/research/cinematic-4d-aperture-detail)
found smooth true-layer circular defocus improved synthetic tone-space RMS
78.35% / worst1% 77.02% / temporal residual 77.55% versus *modeled* native
single-depth blur, while novel noisy covariance and adaptive lens sampling
lost. This fixture now asks the **actual native Forward+ renderer** the question
with the identical authored near filigree, sharp medallion and hidden far
lanterns. No claim that native hardware matches the earlier model.

Main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger
184867dbd58008d5f5c85144749bffd0cbe3bf1d; failure archive
c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; Cloud board
329ca543aa3904f4911b45afa74a137e6a0056d1 /
d0d7b0f985f9839ba715f19f6ef82da83947efba read. FINAL-PICTURE explicitly
excludes DOF, no claimed files touched. Existing GI D3D12 repair changes
no fixture source. Prior exact POR/SSAA/DOF numerical holds unchanged.

## Actual native path and source calibration

- The [Godot CameraAttributesPractical docs](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/doc/classes/CameraAttributesPractical.xml)
  explicitly say negative near/far transition distances select physical
  depth-scaling. They also say DOF is unavailable on transparent viewports.
  Hence only the **opaque all-layer native view** has native DOF enabled.
  The other four share identical Practical attributes but with DOF disabled,
  scene-linear environment and physical light units disabled, no automatic
  exposure, glow, TAA, MSAA or other post effects. Actual native captures use
  existing standard renderer, not the earlier modeled spiral.
- [bokeh_dof.cpp](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/effects/bokeh_dof.cpp)
  blob b7b78701c810fd91cdba60b9e1cd0de64d359967, actual base radius
  `dof_blur_amount*64`; when both transitions negative, loop cap32
  (not earlier model cap21.11). Actual circular path always half size;
  quality HIGH index3 is scale .5. [Shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/effects/bokeh_dof.glsl)
  blob48c1b0a3f6438393aecb55214937bce28da0362f: near negative, far positive
  signed blur radius = ±|z−focus|/z × base radius. Thus native attributes near
  and far focus4, negative transitions, amount38/64 reproduce intended source
  radii near19.35849, focused0, far21.11111 film pixels at base 256×192.
  The native loop cap32 and actual precision/render path are **stronger actual
  comparator**, do not assume earlier model performance or quality.
- [Viewport docs](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/doc/classes/Viewport.xml)
  explicitly state the viewport texture is linear HDR when use_hdr_2d true.
  [Image format docs](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/doc/classes/Image.xml)
  define RGBAH (half) and RGBAF (float). Require these actual formats,
  not 8-bit gamma or unknown HDR transfer. Raw readback is little endian.
  Verify actual source pixel values including unclipped >8 far-lamp signal;
  do not simply assume renderer did not tone-map/clamp. Native DOF pass
  resets working color alpha in source; opaque native output alpha is
  diagnostic only and never used in layered composition. Pinhole full
  view must be opaque. Separate layer capture alpha must be binary and
  match the authored mask.

## Scene and explicit ownership

`capture.gd` constructs an independent SubViewport and world for each mode,
3 actual QuadMesh scene nodes at depths 2.65,4,9 in front of a perspective
camera; transparent layer shot captures only the indicated camera cull mask
(near1, focus2, far4); opaque pinhole/native shot masks all7. `planes.gdshader`
is our own authored scene of opaque procedural cutouts using discard, not
transparent alpha blending or invented hidden texture. It faithfully
translates the previous **planar** CPU witness to a Godot spatial material.
The far card includes the actual lanterns concealed by near/focus cards in
the pinhole image. No other mesh, transparent surface, specular BRDF, shadow,
GI, world-intersection, actual curved 3D character geometry or physical bloom.
These are flat cards with real depth testing; not volumetric jewelry or hair.
Motion changes scene mask/material coordinates deterministically by frame index.
No random transforms, skinning or game animation. Shader outputs direct
authored HDR unshaded albedo; no real lighting claim.

Base camera is at origin looking −Z, focus-plane pixel size U=.005m,
camera FOV=2 atan(H·U/8) with KEEP_HEIGHT. Expanded layer capture uses
H+50 vertical film pixels, wider FOV **at same world-to-film scale**, exact
25px real guard margin, and 2×/4×/8× linear source raster. Actual camera
project_position is checked against expected world coordinates at all three
depths, center and diagonal sample positions, tolerance20µm world. Failure
refuses before capture, not silently misaligning layers. Material varying
maps local plane xy to same film coordinates independently of layer scale.
Layer membership exclusive, basis identity, world z exact authored target,
flat QuadMesh only, known shader material and layer ID. 
The runner actually requests two negative configurations: close near plane
moved and tilted through the focus plane, and duplicate layer ownership.
These should return explicit refusal with no image artifact (native unrun).
This is **not** a general unknown-scene detector. Interpenetrating, depth-varying,
thin translucent/volumetric, arbitrary lit/material-dependent or moving
3D geometry requires appropriate partial depth-peeling/tiled splatting or
true aperture visibility; no hidden pixels fabricated.

## External color-linear reference and score

Native HDR capture files record verified dimensions, format and bytes;
`score.py` hard-gates actual layer masks and raw scene color against CPU
authoring. Binary alpha near 0/1 within .002; alpha disagreement ≤.002 of pixels,
relative color p99≤.004, mean≤.001, >.03 tail≤.001. These are declared
preflight tolerances, *not* GPU results. They allow small F32/half/tie differences,
not a color-space shift. Far must be complete opaque and HDR max>8.
All-layer native pinhole tone-space RMS≤.003 vs independent authored scene
CPU reference. Native DOF must differ from pinhole (.002 RMS minimum), no
silent inactive renderer. Receipts give actual driver, version, adapter,
projection, size, DOF settings and exclusive masks. If any gate fails, HOLD
and diagnose; do not massage thresholds or substitute a software renderer
for hardware.

1. Actual layer RGB premultiplied by binary opacity; near/far convolve
   all 4 channels separately in **linear HDR** with normalized sampled
   circular aperture disk at the actual 2×/4×/8× source grid; focused radius
   zero. Guard pad exceeds max aperture shift+film box. FFT on CPU, not
   runtime GPU or an unsupported API. Composite captured layer marginals
   front-to-back at film subpixel before box resolve. This is conventional
   smooth layered approximate visibility, not exact layer covariance;
   known focus-plane conditional independence makes order sensible but
   prior test found only tiny isolated improvement. No noisy covariance
   correction used.
2. **High-sample actual discrete-layer CPU ray reference:** for each of two
   512-point independent 4D Sobol sequences (configurable to 64/128/256/512),
   same actual film jitter f and circular aperture a across all layers,
   fetch rendered HDR layer sample at p+f+k_i a. Near positive k_i =
   38(4/z_i−1), focus0, far negative; CPU chooses first actual opaque
   sampled layer. Nearest actual raster sample (no invented geometry).
   Source raster discretization therefore limits this reference.
3. **Independent continuous authored CPU reference:** exact same 4D rays,
   direct actual analytic shader-equivalent masks/colors, no intermediate
   raster quantization, select nearest visible actual authored layer.
   Primary numeric comparison is to this cross-check *only after native
   color/mask/projection calibration*. Both references finite lens/film
   samples, not converged or path-traced truth. Report difference between
   two independent scrambles to expose uncertainty. Captured-layer
   reference difference measures layer quantization.
4. Tone-map each final result c/(1+c) once, then sRGB only for display.
   Report full RMS, worst1% RMS, adjacent-frame motion residual RMS and
   actual native visual sheets. This avoids gamma-space blur or averaging
   post-tonemap pixels. No timing claim from capture wall-clock.

Prior CPU study [visual sheet](https://github.com/kasherdata/Mathdot/blob/review/cinematic-4d-aperture-detail/mathdot/research/cinematic-4d-aperture-detail/images/covariance-frame-00.jpg)
illustrates expected issue, not actual native screenshot. Actual native
standard is now obtained from GPU and may win. Strong comparison complete
layer capture assumes more actual geometry/source information and cost.

## Hardware execution, PC Claude only when owner permits

Use private isolated checkout, existing official 4.8 or matching Mathdot
engine executables and real graphics session, no editor or manual human
operation. Python 3 with NumPy, SciPy, Pillow. All output folders must be
new. From this directory:

```
python score.py --self-test
python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_parse --parse-only
python run.py --engine /absolute/path/godot --driver d3d12 --out /absolute/path/new_dx --scale 4 --frames 2
python score.py --captures /absolute/path/new_dx --rays 512
python run.py --engine /absolute/path/godot --driver vulkan --out /absolute/path/new_vk --scale 4 --frames 2
python score.py --captures /absolute/path/new_vk --rays 512
```

Repeat official and Mathdot same driver independently; source screen path
native all-layer DOF, not falsely transparent. Optionally repeat scale2 and
scale8 (new full capture runs), same base and frame count. Run driver order
reversed if benchmarking. Gates: parse, actual shader compilation/render,
projection/refusal, exact raw format/size, calibration, native DOF active,
nonempty near and focus and complete far; actual source shader not compiled
in cloud. If comparing truly native aperture camera samples later, use
public off-axis Camera3D frusta and verify rays intersect the same focus
points; do **not** claim this CPU reference is native multi-view raster.
For actual visual game quality compare native high-quality DOF with
partial actual layer captures/depth peeling near occlusion, e.g.
[Fuchs et al. Multi-Layer DOF tiled splatting](https://selgrad.org/publications/2018_i3d_FHSS.pdf);
[AMD FidelityFX DoF](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/)
is strong public near/far composition; [Area ReSTIR](https://graphics.cs.utah.edu/research/projects/area-restir/)
is strong actual ray-space approach, not implemented here. Include interleaving
geometry, translucent layers, facial detail and bright background,
moving subject, aperture focus sweep, no-near controls and real crowded game.

Cost: 4× source dimensions 1224×968, 3 separate HDR layer images plus native/pin,
~27.1 MiB for those three RGBA16F payloads alone, not actual GPU allocation.
Depth buffers, render passes, shader cost, host readback, CPU FFT are
not included in this payload. Actual complete layer method may need costly
extra render/shadow/depth work, no native time or FPS claim. Dense arbitrary
game geometry cannot automatically be treated as 3 flat layers. Partial
layer-aware cinematic mode with actual producer/consumer semantics and GPU
resolve might be useful if visible and affordable; full layer capture for
an arbitrary game is **HOLD**. User accepts adjustable quality cost, not
automatic universal defaults. Do not use screenshot readback as actual live
renderer.

## Verified only

- Cloud official 4.8 binary 6b1d9928d available, but filesystem read-only:
  no actual native parser, scene construction, Godot shader compile, screenshots
  or GPU timing possible here. No PC access.
- Isolated translated Vulkan GLSL fragment arithmetic shaderc PASS (13,880 SPIR-V bytes), via shader_smoke.py, not the Godot shading-language parser/native shader variant.
- Python AST and CPU preflight PASS: normalized/symmetric disk kernels,
  premult/compose, ideal binary alpha half-float calibration and corrupted
  mask refusal. Two source-scale synthetic ideal half captures yielded
  actual-captured-raster same64 ray difference RMS .019078 (2×) and .012251
  (4×) vs analytic continuous samples. These are **CPU simulation only** and
  indicate rasterized-layer reference differs materially; retain independent
  analytic reference. Details [preflight.json](preflight.json).
- No actual native screenshot is included. All native conclusions await real
  PC gate. This is preparation for an optional high-quality fixture, not a
  claimed renderer improvement or code merge.
