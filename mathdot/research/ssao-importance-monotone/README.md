# SSAO Ultra importance-map monotone reduction (research only)

Status: **conditional A/B candidate, native GPU equality and timing HOLD**. No engine code, defaults, render quality or GPU workload changed. Parent snapshot `80acbce3de5f80060be41e9946275293a84d410a`. Distinct from sample-kernel/visibility changes; this is only the base importance-map generation pass.

## Actual source, not an invented baseline

* [ssao_importance_map.glsl 53–77](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/effects/ssao_importance_map.glsl#L53-L77), blob d234ab441701edd07351011eb11aa14a2f5a0e51: gather 4 lanes from each of 4 layers; apply intensity, 1−x, clamp, arbitrary positive user power to each of 16 lanes, reduce min/max, then a fixed outer power to produce R8 importance.
* [ss_effects.cpp 1130–1159](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/ss_effects.cpp#L1130-L1159), blob 6a4b78eb4877aa595fca17d5bb7088365707c8d743: source R8G8_UNORM and importance R8_UNORM; importance-map dimensions ceil(full/4), or ceil(full/8) with half-size mode.
* [ss_effects.cpp 1287–1340](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/ss_effects.cpp#L1287-L1340): Ultra only; importance is filtered twice and influences later adaptive gather. No other quality preset affected.
* [environment.cpp 338–353](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/scene/resources/environment.cpp#L338-L353), blob bf828c434c7476054ddaeeeb317df0c746f1cd: setters do not enforce meaningful numeric guards. Inspector hints at L1363–1364 are not validation.
* Existing public technique: [Intel ASSAO technical presentation](https://www.intel.com/content/www/us/en/developer/articles/technical/adaptive-screen-space-ambient-occlusion.html), [original public implementation](https://github.com/GameTechDev/ASSAO). Intel describes an extra base pass and importance heuristics controlling variable per-pixel sampling at the highest quality. We preserve this pipeline rather than replace it. The ASSAO repo points to XeGTAO as a newer alternative, but switching entire methods is a different experiment.

## Exact monotone map

Let h(x) = clamp(1−i x,0,1)^p with finite i≥0 and finite p>0. For x∈[0,1], multiplication is nondecreasing, subtraction reverses order, clamp and positive power are nondecreasing. Thus h is nonincreasing, including flat clamp plateaus. For **any** finite collection X, min h(X)=h(max X), max h(X)=h(min X). The original seeded extrema 1 and 0 do not change this because h is in [0,1]. Consequently the exact-real shader result is unchanged, with no distribution assumptions, approximations, extra storage, tap shifts, or spatial seams. This is a mathematical reduction of repeated work, not a new SSAO algorithm.

Candidate pseudocode inside a separately compiled GENERATE_MAP variant:

```glsl
float raw_min = 1.0, raw_max = 0.0;
for (int layer = 0; layer < 4; ++layer) {
    vec4 x = textureGather(source_texture, vec3(base_uv, layer));
    raw_min = min(raw_min, min(min(x.x,x.y),min(x.z,x.w)));
    raw_max = max(raw_max, max(max(x.x,x.y),max(x.z,x.w)));
}
// Order intentionally reversed; identical affine/clamp/pow expression.
vec2 e = vec2(raw_max, raw_min);
e = params.intensity * e;
e = 1.0 - e;
e = pow(clamp(e, 0.0, 1.0), vec2(params.power));
float min_max_diff = e.y - e.x;
```

Keep the final original imageStore, original dispatch, gathers, coordinates, sampler, barriers, downstream filters, and counter. Select the variant only from finite checked pushed intensity/power and verified format. For invalid or unsupported parameters select original. Do not silently clamp exposed settings or consider undefined legacy pow(0,0) behavior an equivalence.

## CPU witness and costs

Run `node witness.mjs`. The script compares the baseline's transformed-min/max to the raw-extrema transform. Each 16×16 parameter grid (including tiny and extreme positive values) covers every contiguous range of 256 ideal nearest-F32 UNORM codes, 8,421,376 intervals plus 51,200 generated 16-tap footprints (uniform, near-constant, mixed and broad random cases). Two models: separated F32 multiplication/subtraction, and single rounded fused-affine result. JS Math.pow rounded to F32 is used in both. All 16,842,752 intervals and 102,400 footprints matched their own model baseline, zero reversals or extrema differences. Interval ranges include every possible set with given extremal codes: in a monotone table all interior values lie between them. Endpoints equality is stronger than the modeled R8 conversion; no adaptation sample-count changes predicted. Not device math. Negative power, zero power, negative intensity, NaN and infinity are intentionally excluded by guard (some may be valid degenerate special cases but no need to optimize). At p<=0 and x=0, GLSL pow behavior is undefined.

Work estimate per generated importance pixel:

| component work | native | candidate |
|---|---:|---:|
| gather instructions | 4 | 4 |
| nonlinear transformed lanes |16|2|
| total pow lanes including outer power|17|3|
| affine and clamp lanes |16|2|
| input/output textures |same|same|

Existing reduction comparison tree still executes for sixteen values. At 1920×1080, non-half-size Ultra single view is 129,600 logical importance pixels; removes 1,814,400 pow lane evaluations per frame (7,257,600 at 3840×2160). These are source operation counts, not ISA instruction counts, time or FPS; padded dispatch and GPU execution masks may differ. Shader code generation and GPU branch/occupancy/register allocation must be inspected. No benefit when Ultra SSAO disabled, and texture bandwidth unchanged. If the pass is texture-bound or a tiny fraction of frame time, no observable win.

## Native gate before any adoption

1. Compile exact current shader generator variants (same renderer compiler flags). Inspect SPIR-V/disassembly and actual AMD/NVIDIA ISA if available: vectors may lower differently, driver may optimize legacy, candidate may increase registers. Use actual compute timestamps, not CPU submit/sync.
2. Real R8G8_UNORM gather fixture containing all 256 input codes; exact same native sampler and texture addressing. At each supported parameter setting, compare **pre-storage extrema** and real R8 output between full vector legacy and reduced vec2 candidate. Check all 32,896 possible min/max pairs, including 0/1 clamp plateaus, constant inputs, interior adversarial arrangements, each source layer/lane, odd dimensions, edges, VR multiview, dynamic resolution, and uniform changes. GPU approximate pow, fused/contracted rounding or vector width can have different errors; language-level monotonicity of the ideal function is not proof of backend monotonicity. A single code change may alter later quantized counter/sample count.
3. Capture importance generation, map A/B, load-counter value, adaptive gather sample counts, final AO and final color for identical scenes; compare byte exact where deterministic. Dense geometry, fine foliage, flat walls, subpixel motion, near-constant/tiny differences, black/white masks, all extremes in settings are expected controls. Verify legacy fallback for unsupported params; do not conflate undefined input behavior with fix.
4. To claim bit-exactness for arbitrary valid parameters, need backend-specific guarantee or a same-parameter device certification of actual vector-vs-scalar transformed table equivalence and monotonicity across all 256 codes (including actual gather sampling, exact shader flags/lane paths), then fallback for unqualified combinations. A tiny per-settings LUT certification is plausible but must be measured incl. sync, parameter churn, backend state and correctness of all lane paths; don't introduce readback every frame. Another exact fallback would simply preserve original GENERATE_MAP. Until such proof, qualify as optional A/B experiment, not guaranteed exact on hardware.
5. Alternate native timestamps on the Radeon and NVIDIA with warmed runs and the same scene/camera/render settings. Isolate Generate Importance Map then entire AO and full frame. Dense ARPG and synthetic occupancy cases; if equal visuals but negligible/negative time, drop candidate. No need for PC testing now.

No engine patch, no shader compiler/driver experiment, no PC or performance claim.
