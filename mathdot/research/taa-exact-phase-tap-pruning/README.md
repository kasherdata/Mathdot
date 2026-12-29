# Exact zero-weight Catmull–Rom history-tap pruning (HOLD)

Goal: reduce GPU TAA history texture-unit work **without approximating the filter**. Research only, no engine changes, user PC or GPU use. Fresh main fetched ac0e24adbae937785a19ff09f02256884a2acc6b; all three source blobs below unchanged from earlier base2d19cc1ad9dba91e749861890afaf864251eeff7.

## Existing actual source
- [taa_resolve.glsl](https://github.com/kasherdata/Mathdot/blob/ac0e24adbae937785a19ff09f02256884a2acc6b/servers/rendering/renderer_rd/shaders/effects/taa_resolve.glsl), blob94bc126d91bb744bde8186ebea197027120458ff. sample_catmull_rom_9 computes actual float phase, weights w0,w1,w2,w3, merges positive middle two w12, performs 9 bilinear textureLod calls, accumulates each sample weighted as rgb*wx*wy, then max(result,0). Source already uses the established [MJP public 9-sample Catmull–Rom implementation](https://gist.github.com/TheRealMJP/c83b8c0f46b63f3a88a5986f4fa982b1), not a naïve 16-tap baseline. Full TAA uses 8x8 workgroups, RG16F velocity, 9-tap current-depth search, variance clipping, disocclusion and luminance-dependent history blend.
- [taa.cpp L51–126](https://github.com/kasherdata/Mathdot/blob/ac0e24adbae937785a19ff09f02256884a2acc6b/servers/rendering/renderer_rd/effects/taa.cpp#L51-L126), blob9125301c4310d927f047b9d6b3a68df00725ad97, linear clamp sampler; history texture from provided color format, copied actual frame, RG16F prev velocity.
- [scene_forward_clustered.glsl L3262–3271](https://github.com/kasherdata/Mathdot/blob/ac0e24adbae937785a19ff09f02256884a2acc6b/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L3262-L3271), blobd001bd4c55423da97066524ae892c890f3f6e7e7, velocity current/previous UV after subtracting TAA jitter; mathematically static motion is zero, actual finite precision may leave tiny residuals.
- [AMD RDNA Performance Guide](https://gpuopen.com/learn/rdna-performance-guide/) discusses wave/subgroup execution considerations. Work estimates here explicitly include divergent versus uniform branches.

**Do not skip history merely because disocclusion/offscreen blend_factor reaches1:** existing TAA subsequently multiplies blend by luminance-dependent diff², so final history need not vanish. This is a separate potentially dangerous shortcut we rejected by source reading.

## Exact algebraic condition and caveats

Using already computed floating weights, if one axis has both outer weights w0==0 and w3==0, all history terms outside the middle row/column are exactly zero for bounded finite texture samples. Use same merged coordinate texPos12, same weight products and original surviving accumulation order; no nearest-neighbor substitution, no phase epsilon, no altered kernel/AA clipping/resolve. If both axes align, one history lookup remains; one axis aligns, three remain; generic phase stays nine. Even for exact mathematical integral pixel motion, half-normalized UV representation and float arithmetic may make the gate false. This is intentional.

Preserving baseline semantics requires **finite bounded sampled history** plus valid coordinate/weight arithmetic. RGBA16F supports Inf/NaN; a finite center alone cannot prove unqueried neighbors finite. Skipping zero-weight reads can remove NaN propagation (0*Inf), and actual source does not establish a whole-history finite invariant. Nonfinite control below demonstrates this is not unrestricted image parity. Do not enable unless renderer can establish trusted valid finite history/fallback contract, or separately approve changed invalid behavior; no costly scan solely for speedup. No compiler flag changes just to increase gate frequency.

## Compiled evidence and work model
```sh
g++ -std=c++20 -O3 -march=native -ffp-contract=off probe.cpp -o probe
./probe > nofma.log
g++ -std=c++20 -O3 -march=native -ffp-contract=fast probe.cpp -o probe_fma
./probe_fma > fma.log
```
GCC14.2 cloud CPU source-like float32 Catmull–Rom arithmetic, source order and simulated linear clamp sampler. Deterministic finite history types: image-like HDR half values, alternating65504/0, high impulses, discontinuous edges, signed HDR values, signed zeros, constant. Random sizes, pixel centers, offscreen clamp, phase shifts and half-normalized UV velocity. Full float sampler fractions and simulated 1/256,1/1024 subpixel fraction rounding; **no claim of actual Vulkan sampler quantization**. 756,000 finite output channels compared against strong native 9-tap expression in each compiler mode, zero value or zero-sign bit differences. Deliberately nonfinite controls108,000 channels: 25,203 differences no-FMA and372 FMA (CPU NaN semantics only, actual shader invalid behavior not established). Eligibility counts for finite texture cases: 156,220 no-FMA vs3,026 FMA, emphasizing phase codegen dependence.

Grid work model uses native exact phase equations and simulated half storage for velocity; six resolutions, row-major8x8 workgroup lane assignments with waves32/64. Actual device subgroup mapping may differ. Modes0 zero motion,1 two-axis subpixel pan,2 x-only pan,3 integer pixel shift stored as half UV velocity,4 central moving island with static rest,5 random quarter pixels moving,6 tiny nonzero residual ±1e−7 normalized UV,7 smooth motion in central island. All outputs are **logical texture instructions/lanes**, not memory bandwidth or GPU timing.

1080p, wave32, no-FMA:
| workload | baseline lane taps | exact lane taps | subgroup-uniform modeled texture instruction reduction |
|---|---:|---:|---:|
| static |18,662,400|2,353,608 (-87.39%)|83.37%|
| x pan |18,662,400|6,704,640 (-64.07%)|56.30%|
| both-axis pan |18,662,400|18,662,400|0%|
| central moving island |18,662,400|6,413,016 (-65.64%)|62.63%|
| random moving pixels |18,662,400|6,434,970|0.009%|
| integer pan half velocity |18,662,400|18,650,880|0%|
| tiny nonzero residual |18,662,400|18,662,400|0%|

A naïve separate branch per lane category can increase effective texture instruction paths: random-mixed no-FMA wave32 baseline583,200 vs split-path691,935 (+18.64%). FMA static baseline583,200 vs split-path694,512 (+19.09%). Subgroup-uniform variant chooses 1 tap only when both axes aligned in all active lanes, 3 when one same axis aligned in all, otherwise exact 9. This never increases modeled texture-instruction path count but has extra subgroup/branch work and may increase real GPU time. Alternative shared center + condition each outer tap family also tested as work proxy. Do not introduce subgroup requirement on unsupported devices.

**Critical negative compiler control:** FMA static 1080p lane taps17,733,888 (4.98% fewer), but all wave-uniform modeled counts unchanged at583,200. FMA contraction can preserve more residual phase in f even where no-FMA intermediates round to exactly0. The CPU compiler is not the shader compiler, so neither optimistic nor negative eligibility establishes actual AMD behavior. No source arithmetic forced to non-FMA, because that could change output compared to native. The useful candidate only branches on actual computed zero outer weights. Both modes have exact value parity on finite controlled inputs.

If actual GPU no-FMA-like eligibility held at 1080p static, 16.3M fewer logical history sampling lane instructions per frame, but repeated samples overlap heavily through hardware locality/cache. A bilinear sample can touch up to four texels and unique source footprint differs by phase. These are not VRAM-byte savings; no raw DRAM bandwidth estimate or FPS gain. All other TAA arithmetic and bandwidth remain unchanged. Actual game at160 FPS (~6.25 ms frame) needs real TAA pass timestamp and measured bottleneck before deciding. If TAA not active or FMA/subpixel camera motion dominates, no benefit.

## Hold and hardware validation plan
1. Establish actual game renderer settings (TAA vs FSR/MSAA/no TAA), baseline pass timestamp and velocity/phase eligibility in debug-only instrumented source. Count category and subgroup eligibility using actual computed shader weights, not extrapolation from CPU grids. Check static and moving camera, real party battle/foliage/particles, animation, cutout materials, near/far outlines, dynamic resolution, multiview. Identify actual wave size/subgroup support. 
2. Establish finite-history input/domain or explicit handling of invalid values before enabling source change. Preserve every retained multiplication and accumulation order and actual sample coordinates. Generic/unsupported/no-TAA path exact baseline. Avoid assuming float32 contraction; inspect native compiled SPIR-V and actual hardware results. Invalid NaN/Inf adversarial history and negative/signed-zero/saturated finite tests, edge/out-of-screen UV coverage. 
3. Compare original nine taps, separate branches, subgroup-uniform branch and optional family-gated. Actual shader outputs at sampled history, full TAA resolve linear HDR and final tone-mapped frames; bitwise finite output equivalence on same GPU where achievable, no accepted visible regressions. Real moving footage and static detail, antialiasing jitter and history clipping unchanged. Use same source baseline for A/B.
4. Time GPU TAA timestamp and total frame in alternating warm runs >300 frames per setting. Enable no instrumentation when timing. Record texture-unit, cache/bandwidth and wave occupancy counters where available. Test precisely same resolution/quality, no CPU-only performance claims, and guard generic camera-motion regressions. If actual eligibility is sparse, subgroup branch overhead erases gain, history finite contract unavailable, or image parity fails, discard/HOLD.
5. No production changes until these conditions satisfied. The robust exact cluster range fix remains stronger unconditional GPU candidate than this compiler-dependent TAA hypothesis.

Raw no-FMA log SHA256 c67f4a30abeaac5aa5643434e63843034ba709ef87ac575dc945d68dde53fee4; FMA SHA2565bb431dde60e1b829e5287f2f2341918b8220e3ba6554308251614440e84381e. Both logs and reproducer included.