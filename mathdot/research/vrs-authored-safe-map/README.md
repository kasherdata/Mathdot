# VRS: author-certified flat shading rate map (HOLD broadly)

Research only, source pin bf41ec6f404134866689e719403b9dfd13d73247. Cloud coordination board f76a70a36bbc23cbae8fa59f1650c40594c8b953. No engine/main/PC changes or GPU/native run. Distinct from prior dual-budget allocation and RGB/chroma/history contrast guard; the goal is to avoid the expensive previous-screen color sampling in **explicitly authored low-frequency materials**, not predict current-frame detail from history. Measured motivation from `mathdot/checks/adaptive-shading/README.md`: repaired D3D12 wall setup ~0.13 ms at1080p to make a rate map; actual palace threshold .2 frame 6.38→6.07 ms (1080p),19.86→18.20 ms (4K), picture quality not yet judged; city default .02 16.1→16.9 ms. None of these are our model.

## Mathematical guard

For an explicitly owned material's actual linear output C_c(x,y), known conservative bounds |∂x C_c|≤Lx_c and |∂y C_c|≤Ly_c in fine pixel coordinates over the whole coarse footprint. For any representative fine pixel inside the r_x×r_y rectangle, mean-value bound

 |C_c(p)−C_c(q)| ≤ Lx_c(r_x−1)+Ly_c(r_y−1).

Choose largest supported block area with max_channel bound ≤epsilon=.025 (absolute, linear unit convention for this synthetic fixture). Fixed deterministic tie chooses lesser bound. No representative location control assumed: three fixed sample positions within primitive's covered pixels tested separately. For actual extrapolation/interpolation outside fine-pixel convex hull, conservatively use full geometric footprint radius, or refuse. Derivative bound must include all shader output variations, analytic texture filtering/LOD, normal/lighting/specular/visibility and dynamic light changes **in all pixels and frames admitted**, not merely albedo. Derivative/sampling operations can change with VRS; a smooth full-rate shader function alone does not certify hardware execution with changed mip/LOD. Require actual shader invariance or explicitly bound those changes. HDR/display perceptual metrics and FSR may change visible error; .025 is not a perceptual acceptance threshold.

Tile map only admits completely contained certified material rectangles, excludes moving object AABBs (face, patterned banner, small fine moving object) with 4px motion and3px coarse-phase margin, also shrinks material boundaries3px. Current known transient light region is full-rate. Static comparator uses swept object rectangles and same margins for all 18 frames, both naive max rate and certified rate. For general geometry need conservative projected screen bounds, clipping and current/next motion/light envelope, all intersecting unknown objects/materials protected, tile rate is finest of all intersecting requirements. If unknown unbounded light/effect, refuse globally or on its conservative coverage. No claim that low frequency assets are automatically identified. Use explicit author metadata and actual state only. In real rendering unknown material should default FULL. Time residual between adjacent frames bounded by 2epsilon in this model when both frames certified, not temporal artifact-free.

## Native source and hardware constraints

Read actual `servers/rendering/renderer_rd/shaders/effects/vrs_adaptive.glsl` blob 9b681ca3dc53983661f89f76e47f205477683748, `effects/vrs.cpp` blob 99ac3e488e385df54376e7cb7e7b5c7a814c361c, and `shaders/effects/vrs.glsl` c6fb549d3621b313cad63d2b43a92fe11c8fbbff. Native Forward+ single-view adaptive measures checkerboard prior color nonnegative Rec709 luma neighbor RMS / mean+.02, propagates neighboring maximum (3×3), unknown negatives force fine, phased refresh (8), sticky direction prior coarse recurrence; choose exponent via .5 and1.12 times contrast, legal axis difference <=1. Model reproduces formula with stationary camera and moving procedural objects (center reprojection identity), previous actually coarse simulated color, no half quantization of R16G16_SFLOAT contrast, no camera cuts or scaled FSR. Source queries RD tile size; D3D12 Tier2 [primary hardware specification](https://microsoft.github.io/DirectX-Specs/d3d/VariableRateShading) supports 8 or16 tiles, required rates 1×1,1×2,2×1,2×2, additional optional 2×4,4×2,4×4 single sample (MSAA restrictions). Fixture uses those only, no unsupported elongated shapes. Device capability and actual combination must be verified; optional max4 not universal. Native packed image format encode `(log2(rx)<<2)|log2(ry)`; if using current texture-mode conversion instead of native packed generation, vrs.glsl scales normalized RG by max_texel_factor2 then floors +.1, so use corresponding supported normalized exponent bins and verify actual packed rate. SPLIT_RG density maps are a different path. D3D12 grid positioning may vary with platform, hence guard margins. Actual raster coverage per primitive preserved; model shades a shared value only among same primitive ID in each coarse block, not naive image downsample across silhouette. Actual tessellation, draw boundaries, derivative helper invocations, interpolation, shading combiners, MSAA, overdraw and shading complexity can only worsen/alter count and error. 

## Reproduce and results

`node study.mjs > results.json`; 192×128 full-resolution synthetic RGB target,18 frames,120 trials =53,084,160 pixel-frame evaluations (repeat same 4 scenario sequences, not independent scenes). "palace"/"city" are only descriptive procedural patterns: three material stripes with bounded sinusoidal gradients; city greater frequencies; moving ellipse face and fine patterned regions with actual primitive ownership. Registered/unregistered exact same transient high-frequency light in lower left, different metadata. Native thresholds .02/.04/.08/.12/.16/.2 and same hardware rate map; authored 2×2 and optional4×4 maxima, first/middle/last per-primitive representative; static fixed max and static bounded. Native comparator representative first only. Reference all shade 1×1; work fraction = simulated invocations / reference pixels, not milliseconds. Error temporal = RMS change of reconstruction error (not genuine scene motion). Viol = channel samples >.025, not number of pixels, zero for all36 declared guard trials, max .02319924. Face RMS zero for all declared guards. Correctness certificate tested against moving and strong same/near-work controls, not actual user game. 

8×8 tile and per-draw comparator (representative first):

|scene|method|work fraction|RGB RMS|temporal RMS|violations|
|---|---|---:|---:|---:|---:|
|palace|native 0.02|0.585|0.005832|0.003518|21083|
|palace|native 0.2|0.376|0.017834|0.019105|58773|
|palace|guard|0.539|0.002722|0.000490|0|
|palace|fixed|0.639|0.005974|0.000000|22320|
|palace|staticGuard|0.666|0.002398|0.000000|0|
|city|native 0.02|0.591|0.012640|0.007648|43360|
|city|native 0.2|0.376|0.022752|0.020852|130840|
|city|guard|0.587|0.004571|0.001017|0|
|city|fixed|0.639|0.013563|0.000000|63054|
|city|staticGuard|0.705|0.003695|0.000000|0|
|registered|native 0.02|0.620|0.020793|0.029259|25795|
|registered|native 0.2|0.418|0.030198|0.039786|65306|
|registered|guard|0.657|0.002666|0.000482|0|
|registered|fixed|0.731|0.005956|0.000000|22320|
|registered|staticGuard|0.759|0.002352|0.000000|0|
|unregistered|native 0.02|0.620|0.020793|0.029259|25795|
|unregistered|native 0.2|0.418|0.030198|0.039786|65306|
|unregistered|guard|0.539|0.053816|0.058143|35119|
|unregistered|fixed|0.639|0.049882|0.053444|51482|
|unregistered|staticGuard|0.666|0.049581|0.053444|29162|
|palace|perDraw|0.259|0.003622|0.000531|0|
|city|perDraw|0.340|0.006254|0.001294|0|
|registered|perDraw|0.585|0.003516|0.000514|0|
|unregistered|perDraw|0.259|0.056143|0.060463|38499|

City 8 tiles guard .58733 vs native .02 .59076 nearly same work, RMS .00457 vs .0126 and temporal .00102 vs .0076, no threshold violations vs 43,360. Palace guard .5393 work straddles native .04/.08 work .562/.501, RMS .00272 vs .0060/.0076. At16 tile, palace .60883/city .64674 work with RMS .00238/.00413, more protected tiles. Strong static calibrated guard is more conservative, fixed max mask unsafe on high gradient known materials; dynamic bounds save work over static. Unregistered transient breaks every coarse guarantee: guard .05382 RGB RMS,35,119 violations, worse than native. Registered exact same scene protects affected region at work .65734, RMS .00267, zero violations. Thus no history-free default.

## Stronger conventional option and costs

A per-draw rate assigned from certified material derivative, high-detail actors at fine, already gives better nominal work than tile map, without computing projected tile occupancy or a full-screen pass: optional 4×4 palace .25892 work, RMS .00362, zero violations; city .33976, RMS .00625, zero. Minimum rate tier2-only max2 similarly .36873/.43424. Unregistered light still fails. This control assumes per-draw rate availability (Direct3D API supports, current Mathdot material-level binding not verified), known interpolation and derivative invariance even at primitive boundaries, no world interleaving overdraw. Registered whole affected material fine, less granular than tile scheme. When per-draw control is available and eligible material state can be known, start there rather than new tile generator. Static per-material rate derived offline is not new VRS; comparative prospective metadata is contribution.

Native checkerboard 3 color reads per≈half screen pixels plus center depth and 3×3 contrast, about3.11M color samples1080p/12.44M4K before cache. Optional rate map can skip these only if explicit geometry/material projected risk masks already available (or authored fixed per-camera map). At1080p 8 tile=32,400,16 tile=8,160 (ceil edge); R8 rate map ~32KB/8KB, RG upload twice, actual texture mode copy pass and CPU upload/synchronization/driver costs unknown. At4K 8 tile129,600 or16 tile32,400. Derivative maxima per material precompute rate once per quality threshold, projected AABB raster of protected objects per frame; scene with many occluders, moving lights, particle material, post effects could cover rest and eliminate savings. Budget charging includes tile setup/upload/copy and frame time; actual GPU work depends on expensive eligible shading, not solely invocation counts. Model emits no actual texture, shader or new engine path.

**HOLD as universal or automatic quality optimization**; narrower recommendation opt-in fixed camera/known shader environments with known stable lighting, native texture map first for A/B and per-draw rate where already exposed. Do not try to certify arbitrary PBR or textures from coarse history or albedo. Next actual PC test: use existing adaptive-shading fixture and palace/city captures; collect actual native rate texture and capability, same camera paths/FSR4 D3D12/off MSAA/4xMSAA separately, reference full rate; add artist masks for stable walls only and actor/material/silhouette protective regions, explicit moving light/camera cut, fine chrome/foliage/translucency, screen effects, visually judge 0.2 threshold; compare matched map work, actual shader invocations and GPU timings including map setup/upload, motion and per-region HDR/display errors, visual review. Native threshold may still win. No GPU claim from this witness.
