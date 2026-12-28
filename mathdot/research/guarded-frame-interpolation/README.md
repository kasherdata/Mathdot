# Visibility-guarded affine frame interpolation (research HOLD)

Synthetic CPU/V8 experiment, no engine/game edits, no GPU/elapsed-time tests, **not general frame generation or arbitrary-video interpolation**. Base commit `a50757d0ffc34356ed0a3a556e791e0b073372a5`.

## Scope and sources

This investigates whether a target-time geometry/visibility prepass can avoid some new shading by safely reusing point-sampled color from the two bracketing rendered frames. It assumes engine-provided, verified target-time projected geometry and depth information (or a certificate that the projected vertex tracks are affine in time, the layer is opaque and depth ordering is stable). Source frame point sample IDs must correspond to stable triangle/material identities. The target material's scalar color must be time-invariant in local material coordinates, with known genuine second derivative bounds in screen coordinates for both source mappings. This fixture supplies all metadata by construction. Neither optical flow nor two image endpoints can supply these facts reliably in general.

Primary precedents:

* J. Shade, S. Gortler, L.-W. He, R. Szeliski, 1998, [Layered Depth Images](https://www.microsoft.com/en-us/research/publication/layered-depth-images/), SIGGRAPH: layered depth and image-based warping/disocclusion. Their method is distinct from this one.
* H. Jiang et al., 2018, [Super SloMo: High Quality Estimation of Multiple Intermediate Frames](https://openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_Super_SloMo_High_CVPR_2018_paper.pdf), CVPR, [authors' project page](https://jianghz.me/projects/superslomo/): backward flow warping with occlusion/visibility reasoning. This fixture does not implement or benchmark their neural model.

The specific scalar interpolation bound below follows elementary interpolation remainder estimates; no novel mathematical theorem or production method is claimed.

## Real-arithmetic guard

For a triangle under a nonsingular affine map in 2D, barycentric material coordinates `(u,v,1-u-v)` at the target pixel identify the same material point in each bracketing triangle. Plug the coordinates into either source endpoint's projected vertices to find source screen position. A source bilinear pull is permitted only if every nonzero-weight tap lies on screen and has the exact same stable triangle/material identity. Tap IDs come from the actual source raster, not from a guess based on motion. Same IDs do not certify temporal visibility by themselves; the target-time geometry prepass is essential.

For time-invariant unclipped C² scalar source material color `F(x,y)` with unit pixel spacing and known bounds `|∂²_x F|≤Hxx`, `|∂²_y F|≤Hyy`, one-dimensional linear interpolation at fractional coordinate α has remainder bounded by `Hxx α(1-α)/2` (linear Lagrange remainder). Decompose the bilinear error into interpolation in x and in y, using the nonnegative, unit-sum convex weights in the other dimension. Thus

    |Bilinear(F)-F| ≤ (Hxx α(1-α) + Hyy β(1-β))/2.

This requires smooth extension of the same material function throughout the relevant interpolation domain; the point samples must read that function, not a color from an occluder. In the fixture the function is a sum of sines defined on all material coordinates; the analytic maximum second derivative for each mode is `|amplitude| (2π(k u_x+l v_x))²` (and similarly y), then sum over modes. Clipping would invalidate the assumed smoothness; such a material is refused.

Use the interval centered on each valid source estimate with its certified radius. Both source estimates target the same time-invariant material point, so intersect their intervals when both are available. One valid endpoint is sufficient. If the intersection is empty, reject. Accept the midpoint of the remaining bracket only when radius ≤1/255. If neither source endpoint can be reused (both occluded, mixed taps, or offscreen), refuse and require actual target shading rather than filling a guess.

The target visibility proxy rasterizes the known triangles using known layer order. Unknown-motion foreground triangles can still be certified absent from a given point if a **separately supplied conservative swept AABB** excludes it for the entire shutter interval; otherwise refuse. Unknown foreground without a safe envelope forbids reuse in potentially affected pixels. In this fixture an analytic nonlinear x excursion `A sin(πt)` on 0≤t≤1 has a conservative support envelope computed from its known amplitude; a real engine must generate and round conservative motion/visibility bounds and include all possible occluding geometry. Constant depth order is assumed, not inferred from endpoints. Changing depth, new/removed geometry, transparency and external video are not supported.

## Reproduction and comparisons

    node run.cjs > regenerated-results.json

`run.cjs` is the exact tested deterministic V8 function with candidate-only work counters; `results.json` records the complete output. The work-counter rerun left every prior per-family quality metric exactly unchanged. Eight synthetic scenario families ×20 deterministic seeds per family ×64×48 point samples =491,520 target pixels. Actual target reference is direct rasterization/shading at t=.5 using the authored trajectories, including nonlinear unknown motion. This is an analytic synthetic reference, not an independent engine or physical render. Four methods:

1. Endpoint image blend without motion.
2. Blind motion pull: rasterize assumed linearly interpolated target geometry and reuse in-bounds bilinear samples unconditionally, averaging endpoints, falling back to image blend when none.
3. ID-aware motion pull: same assumed target proxy but require source tap IDs to match, average valid endpoints or blend fallback; no unknown-motion or smoothness guard. This is a strong simple comparator, not a modern production frame generator.
4. Guarded candidate as above; do not count refused pixels as predictions. Actual full shading of them is required and counted as a work proxy; not simulated as a measured engine fallback.

| Family | Accepted / 61,440 | Coverage | Maximum accepted abs error | Notable refusal |
| --- | ---: | ---: | ---: | --- |
| smooth_translation | 51,893 | 84.46% | .00389932 | mixed source or loose derivative bound |
| affine_deform | 52,115 | 84.82% | .00383744 | same |
| double_occlusion | 53,040 | 86.33% | 7.22e-16 | 8,380 both in-bounds but ID-hidden |
| highfreq | 0 | 0% | N/A | 58,157 loose spatial bound, other missing source |
| unknown_swept | 39,820 | 64.81% | 5.55e-16 | 21,140 unknown visibility |
| unknown_none | 0 | 0% | N/A | unknown visibility or edge |
| dynamic_material | 44,811 | 72.93% | .00385221 | 12,752 dynamic-material pixels |
| offscreen | 53,600 | 87.24% | .00289837 | 6,080 missing/offscreen, 1,380 both hidden |

Overall accepted 295,279/491,520 (60.0747%); refused 196,241 (39.9253%). Of accepted points, 77,894 used one valid endpoint, 217,385 two. 1,010 accepted only because interval intersection was tighter than either endpoint's original radius. Accepted max error .003899316 below 1/255 (.003921569), mean absolute error .000113444; zero observed bracket or target-ID violations, with 1e-10 comparison slack. Maximum accepted radius .003921502.

On the **same accepted subset**, blind motion pull mean error .01301515, ID-aware motion pull .000116573, naive image blend .04259268. The ID-aware baseline is already nearly as accurate on favorable pixels; the guard's chief benefit is deciding what not to reuse, not a large improvement over its good predictions. Across all 491,520 targets, ID-aware pull has 463,329 available-source estimates, 84,829 above tolerance, and 112,363 bad pixels including fallback. Blind pull has 164,903 bad pixels. The guarded output leaves refusals unshaded, so these are not comparable complete-frame quality scores.

Overall refusal counts: 7,356 missing/offscreen, 18,396 both in-bounds but ID-invalid, 74,757 spatial derivative bound, 82,560 unknown visibility, 420 edge, 12,752 dynamic material.

## Explicit negative controls

* Two different scene worlds yield **identical endpoint intensity buffers and identical endpoint triangle-ID buffers**, yet 322 target pixels change visible identity and peak scalar target color differs by .63628047. The extra unknown foreground starts and ends outside the image but moves into it at the target time. Endpoint matching (even with IDs) cannot decide this. Swept-support metadata partly rescues unaffected pixels; without it accept zero here.
* Double-occlusion case: a material region is hidden in each source by different foreground triangles, but visible mid-interval. 8,380 target pixels have both mapped endpoints in-bounds with invalid IDs, and the candidate correctly refuses; blind pull on its refused subset has MAE .137174. Source pixels missing from both cannot be reconstructed from the two color frames without additional information.
* High-frequency material case: the guard refuses all pixels, even though the ID-only method returns many source-valid samples; 53,206 such estimates exceed tolerance. This is a valid refusal, not a successful generated frame.
* Known but temporally changing material: the fixture adds a mid-time color term that vanishes at the endpoints. Refuse selected dynamic-material pixels. Identical endpoint colors are not evidence of time invariance.
* Degenerate projected triangle (vertex swap causing midpoint collapse) and statically clipped material (outside declared C² sinusoid domain) are explicitly refused.

## Work proxy and break-even

Accepted points could avoid a target-time full shading invocation if the required visibility/depth/ID metadata is truly cheaper to compute and all source buffers are already available. At best this synthetic mixture would avoid 295,279 target shader evaluations and still need 196,241 target shader evaluations for refusal fallback, plus the target proxy and source reuse work. Source frames had already to be shaded.

The instrumented naive harness counts candidate work only:

| Category | Total | Per target pixel |
| --- | ---: | ---: |
| Target visibility triangle tests | 1,720,320 | 3.500 |
| Degeneracy checks | 1,720,320 | 3.500 |
| Near-edge tests | 1,459,694 | 2.970 |
| Unknown depth/envelope tests | 122,840 | .250 |
| Source pull attempts | 791,576 | 1.610 |
| Source tap locations accessed (color+ID) | 1,535,711 | 3.124 |
| Material derivative terms | 1,491,386 | 3.034 |
| Valid source intervals fused | 638,754 | 1.300 |

That is about 5.20 source tap locations accessed for each potentially avoided full shade, not a latency estimate. Determinant and derivative bounds could be computed once per triangle at the relevant time/mapping rather than per pixel. The naive test loops over triangles; a real rasterizer would use its own visibility prepass behavior. Categories are not equivalent costs and cannot be directly summed into FLOPs or assumed proportional to GPU time. Critically, the high-frequency family refused all pixels despite 471,887 source tap accesses; without a material eligibility prefilter, this incurs overhead with no benefit.

For N target pixels, A accepted, per-pixel full shade work S, target prepass P, additional guard/reuse work G: if full rendering and the candidate require the same prepass, nominal full P+N·S versus candidate P+G+(N-A)·S has a break-even requirement A·S>G. If the proxy requires additional prepass work P_extra, then A·S>G+P_extra. In actual render pipelines cost is not constant per pixel: shader variation, masks/divergence, depth/ID memory bandwidth, cache, scheduling, motion metadata, geometry prepass and fallback implementation all matter. **Measure actual GPU frame times and visual quality on real scenes before drawing a performance conclusion.**

## Limits and release gate

This is screen-plane affine projected motion with finite nonsingular linear barycentric mappings and fixed layer depths, not perspective-correct reprojection of arbitrary 3D geometry. Target time geometry/visibility is effectively supplied by a trusted free-standing proxy; generating that proxy has real cost and uncertainty. Materials are static scalar point samples with analytic derivative bounds, not arbitrary textures, normal maps, view-dependent shading, lighting, tone mapping, temporal history or physically accurate antialiasing. Triangle IDs are exact fixture IDs, not reusable or low precision object IDs.

The mathematics is in exact real arithmetic; the V8 fixture uses fixed binary64 slack/margins and does not certify arbitrary finite precision edge tests, projected geometry, derivative estimates, IDs or GPU rasterization. Require actual conservative depth/coverage bounds, perspective-correct material coordinate transport, precision guards and raster rules, valid material derivative/motion provenance, source filtering and MSAA semantics, dynamic shadows and exposure handling, edge cases for geometry creation/removal, true fallback rendering, and realistic GPU timing. Unknown or unavailable metadata must trigger refusal. This test does not justify replacing actual rendering or promoting a default. **HOLD**.
