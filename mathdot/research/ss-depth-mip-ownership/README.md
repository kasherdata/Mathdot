# Deinterleaved screen-space depth mips: lane and global workgroup ownership

**Source-level correctness witness and candidate, native rendering HOLD.** Pinned `80acbce3de5f80060be41e9946275293a84d410a`. No engine patch, default or PC changes. We enumerate **coordinate ownership only** for original erroneous paths; never read invalid shared-memory data or simulate undefined write order. Numerical experiments compare a proposed valid schedule against a separate scalar reference, not versus undefined legacy results.

## Actual source and dispatch

* [ss_effects_downsample.glsl L79–170](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/effects/ss_effects_downsample.glsl#L79-L170), blob 0332e2399385e17596b2397479c55f90189a32f41. 8×8 local workgroup, four shared depth layers [4][8][8], mip0 linearization and mip1–3 smart reductions, optional approximate mip4. Each first mip uses four 2×2 inputs and writes previous stage's F32 workgroup scratch, plus storage R16F image. Keep all arithmetic, data/layer ordering, and inter-stage barriers unchanged for valid reductions.
* [ss_effects.cpp L537–659](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/ss_effects.cpp#L537-L659), blob 6a4b78eb4877aa595fca17d5bb7088365707c8d743. Allocates 5 levels R16_SFLOAT at ceil(render size/2), 4 layers/view. Generates mips if either quality >MEDIUM, or mixed half-size flags force mips at lower quality. Mixed flags and high quality select full mips. Both half-size dispatch at texture mip1 with floor(base/2) max1; both full-size dispatch at mip0. Dispatch dimensions passed to compute_list_dispatch_threads at L652, workgroup ceil grid. [Variant definitions L56–63](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/ss_effects.cpp#L56-L63).
* All 100 combinations of two 5-level qualities and 2 half-size flags modeled (quality indices 0–4, medium=2); variant counts 0:8, 1:8, 2:34, 3:16, 4:1, 5:1, 6:32. 82 combinations use mip generation and 32 use full mip4, unweighted control combinations (not usage telemetry; effect invocation/render flags also apply).
* Public algorithms context [Intel ASSAO](https://www.intel.com/content/www/us/en/developer/articles/technical/adaptive-screen-space-ambient-occlusion.html) uses deinterleaved depth mip filtering. [Khronos GLSL workgroup barriers](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html): workgroup-local memory and execution ordering, barriers must be reached consistently. No global ordering of workgroups.

## Source anomaly and mathematically unique ownership

Local thread x,y∈{0,…,7}, parity ox=x mod2, oy=y mod2, layer=2oy+ox, shared reduction origin=(x−ox,y−oy). Mip-ℓ (relative to dispatch base) should have one owner per layer and each aligned 2^ℓ×2^ℓ tile. Owner predicate x mod2^ℓ=ox and y mod2^ℓ=oy. At mip1 all 64 threads selected, each layer owns 16 disjoint 2×2 regions; mip2 16 selected (four/layer); mip3 four selected (one/layer), each reads four already-reduced points with stride4. For mip3 origin is (0,0), so maximum shared address component 4<8. No overlap between different selected layers.

Actual mip3 predicate L142 erroneously tests parity again on y:
```glsl
still_alive = p_gtid.x % 8 == depth_array_offset.x &&
              depth_array_offset.y % 8 == depth_array_offset.y;
```
Second equality tautological. The coordinate witness enumerates 16 elected lanes per group instead of 4, 4 competing image store candidates per layer, 16 shared read-address candidates outside extent, 24 within-extent read-address candidates not owned by prior reduction stage. No data values are evaluated on these paths. The source-level fix is the same local y equality pattern as mip2, now modulo8.

Optional mip4 L159–168 has similar y predicate and uses local modulo16 in an 8×8 local group, so even correcting local y does not uniquely choose across the four workgroups that map into a coarser output. The source comment explicitly says reuse previous average (approximation), not a true 16×16 reduction. For this existing approximation define **deterministic upper-left workgroup ownership**: even gl_WorkGroupID.x and y, inside the corrected mip3 leader. Use its own `avg` register immediately to write coarser coordinate, without cross-thread or shared reread. For a 2×2 region of workgroups exactly one even/even leader group exists; its four local mip3 owners select the four output layers. This is a documented deterministic choice, **not** a claim that it reproduces any legacy race result. True mip4 averaging is a separate optional quality change that needs a second dispatch/barrier and explicit R16F vs F32 handling, not added here.

Padded workgroups: protect each destination storage image write by its own imageSize XY, including mip0 within this mip-generator function. **Do not early-return** before the three existing barriers, all lanes must populate shared data and reach each barrier. Valid source gather/textureLodOffset still uses original clamp sampler for mip generation. No changes to no-mip / two-layer texelFetch paths. For partial-edge images, valid outputs are elected uniquely; actual texture-size/sampling semantics and padding reference still need hardware check.

## Address-only and numerical witnesses

`node witness.mjs`: model dispatch groups and candidate image coordinates/layers, enumerate source and fixed ownership on 8×8, 16×16, 17×13, 24×24, 960×540, 1920×1080, 959×539, 480×270 and 32×3 relative sizes (small sizes are mathematical group controls, not claims every mip allocation combination is supported). `outOfDestCandidates` logs padded out-of-image **candidate coordinates**, excluded by proposed explicit imageSize guard. `readsNonOwner` and `invalidReadAddresses` count arithmetic addresses only; no invalid load simulation. In all modeled fixed cases valid output ownership was exactly one, and zero internal out-of-extent or non-owner reads.

| 1920×1080 full render (base 960×540) | native store candidates inside valid destination | proposed valid stores |
|---|---:|---:|
| mip1 |518,400|518,400|
| mip2 |129,600|129,600|
| mip3 |128,640|32,160|
| mip4 (full mode only)|126,720|7,920|

Mips3/4 eliminate redundant store candidates (75%/93.75%) and mip3 redundant averages, not a performance timing claim. Current source may be undefined or implementation-dependent on wrong paths, not a fair runtime benchmark. Additional explicit bounds guards cost branches; shaderc static module expands.

Valid numerical witness compares corrected local shared F32 schedule against independent scalar hierarchical smart-average function (radius_sq=1 from actual caller, synthetic positive depth images, no invalid reads). Six 128×128 image strata flat, ramp, hard edge, checker, thin-near streaks and curved. 1,536 mip3 comparisons exact and 384 mip4 comparisons equal documented deterministic upper-left mip3 source. The true mip4 hierarchical reduction is different and can be materially better for coarse visibility: on ramp avg error .118 depth units, curved avg .397/max1.443, thin-near avg3/max6. Thus do not mistake the deterministic approximation for a high-quality full reduction. Flat/checker/hard-edge controls under this particular smart average equal, no universal quality claim. This CPU F32 model does not emulate hardware imageStore half precision or actual depth projection; existing shader preserves those operations. Native output acceptance needed.

## Complete shader offline compile and acceptance

`candidate.glsl.txt` is the in-memory replacement for prepare_depths_and_mips only. `python3 compile.py` reads pinned actual source and compiles all seven real C++ preprocessor variants, baseline/candidate, opt0/2 using libshaderc.so.1. **28 successful cloud offline compiles**. Variant2 opt2 6260→6972 bytes; variant6 6784→7596. Three control and memory barriers preserved. Static image writes unchanged (runtime corrected ownership reduces invocations), more control branches and image-size guards. No GPU execution or measured FPS.

Acceptance: implement isolated candidate in own branch only after review, run actual compute output captures on standard odd/even target sizes, normal/half-size mixed modes and view layers, orthographic/perspective, dense scenery, depth edges, thin near geometry, sky, camera motion. Compare **defined independent CPU reference** for all mip0–3 images with exact depth samples/projection, R16F storage rounding and shader math precision; mip4 compare documented even/even previous-average source, validate potential visual impact vs true reduction separately. Verify dispatch size, bindings and descriptor levels including tiny/min sizes actually accepted by RD. No shader validation or bounds warnings, then compare final SSAO/SSIL images; native legacy race output not reference. Texture unit costs and actual timings on AMD and NVIDIA if appropriate. No unsupported performance or visual improvement assertion.

No engine patch, production/default changes or PC use.
