# Compact material-coordinate temporal anchors and guarded higher-order detail reconstruction

**Disposition: general temporal renderer integration HOLD.** Optional expensive, view-invariant, authored directional material component is a research candidate. **More immediately useful: single-frame precomputed guarded cubic reconstruction** at the same actual 16 sample locations, no cache. CPU F64 tests only, no native GPU, proprietary upscaler replication, engine changes or production defaults. The test deliberately counts live shade work separately from guide, scheduling, interpolation, storage and fallback overhead.

## Prior art and actual Mathdot source

Independent continuation of review/directional-detail-budget-sampling, 04e28d6e53fb131da20c5ff2b04990c85e64385f, fixed 16 actual shades per 8×8 output tile for a known near-rank-one material. Distinct from prior full per-pixel phase/history moments, current FSR/TAA and global VRS budget logic.

Base 80acbce3de5f80060be41e9946275293a84d410a; verified same source:
- servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl: d001bd4c55423da97066524ae892c890f3f6e7e7
- servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.cpp: cb04f3331f951e0e781725ea5c4fcde85a0eae8e
- servers/rendering/renderer_rd/effects/fsr.cpp: 10796cad67a85929de1d97f7f0182b8b29462f0e
- servers/rendering/renderer_rd/shaders/effects/fsr_upscale.glsl: ed262ab6425cc560c3caded41d91284e5dc9bce0
- servers/rendering/renderer_rd/shaders/effects/vrs_adaptive.glsl: 9b681ca3dc53983661f89f76e47f205477683748

Forward+ scene shader previous/current clip vertex transforms: :811,854; :3265–3271 projects and writes only 2D UV displacement after jitter subtraction. render_scene_buffers_rd.cpp:867–869 velocity R16G16_SFLOAT. FSR1 dispatch :104/117 and shader :118–146. Native adaptive VRS neighbor contrast/rate shader :43–55,80–107. Neither ordinary velocity nor color provides exact temporal material point, full-resolution visible chart ID, valid radiance history or certified texture footprint. The sparse arbitrary shading pattern is not a standard VRS attachment. Need actual source visibility, a chart+revision key (primitive/material/chart domain and appropriate subcomponent), mapping and footprint metadata, and owned shading path; no shader changes here.

Primary public works: [Decoupled Sampling for Graphics Pipelines, 2011](https://research.nvidia.com/publication/decoupled-sampling-graphics-pipelines), [Adaptive Texture Space Shading, 2014](https://fileadmin.cs.lth.se/graphics/research/papers/2014/atss/), [Texel Shading, 2016](https://diglib.eg.org/items/26878c6c-73c3-4b3a-9cf3-c5338c074a84), [Temporally Adaptive Shading Reuse, 2021](https://arbook.icg.tugraz.at/schmalstieg/Schmalstieg_396.pdf), [FastAtlas real-time compact texture-space shading, 2025](https://arxiv.org/abs/2502.17712), [Filtering After Shading With Stochastic Texture Filtering, 2024](https://research.nvidia.com/publication/2024-05_filtering-after-shading-stochastic-texture-filtering), [AMD FSR3 upscaler](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-upscaler/). Shading cache, visibility decoupling, texture-space temporal reuse are existing strong techniques; contribution here is a narrowly bounded directional anchor/footprint/stencil combination and negative results, not novel general temporal reuse. For completely static periodic 1D shader component with known phase function, pre-baked 1D texture/chart atlas (or cheaper analytic evaluation) is a compelling simpler baseline; caching transient runtime shades has no unique value if offline bake suffices. Larger conventional texture-space atlases can avoid live updates for stable charts outright, at higher storage; not implemented.

## 1. Current and historical actual shade anchors, phase/material chart

In stable material chart coordinates (u,v), near-rank-one expensive component f has authored bounds |f_u|≤Lu, |f_v|≤Lv, |f_uu|≤Huu (higher derivatives below). Native output pixel is a filtered signal, not an ideal unfiltered point texture (footprint guard below). Current tile's visible chart verified first; true source/target material positions and continuity domain must exist independently. Previous anchors are actual previously shaded visible material points, never recursively reconstructed color. For current target q, choose one known sample or two anchors bracketing u with positive weights w=(u−u_a)/(u_b−u_a). For represented anchor error e_a/e_b (encoding, footprint, time/material/phase uncertainty):

    E_pair = Huu/2 * (u−u_a)(u_b−u)
             + Lv*((1−w)|v−v_a| + w|v−v_b|)
             + (1−w)e_a+w e_b.

One sample E_single=Lu|u−u_a|+Lv|v−v_a|+e_a. Compare estimates without hidden truth. Justification: first shift along v under Lv bound (does not query unseen shade), then 1D interpolation remainder along u; triangle inequality. Convex chart neighborhood and same continuous component required. Previously observed shading at a point now outside visible region can still constrain a same continuous view-invariant material component if current visible target proven, chart/time/footprint valid; never infer current geometry/disocclusion from history. A stricter control requires visible previous point reprojection and current ±1px same-chart neighborhood; real continuous coverage needs stronger geometry proof than point guide. Current crop strict check happens not to reject additional anchors because only homogeneous + halo tiles selected. Missing current/previous chart, revision, age (one frame maximum), uncertain motion/identity, invalid derivative, or cache range => no history. Geometry and current chart visibility recomputed independently. Known phase animation can move q along stable g(u); unknown phase change/material revision, view-dependent lighting, shader changes invalidate or need independent temporal error bound. A stored resolved mixed-surface color isn't an anchor.

Baseline patterns: exact current 16-point phase-quantile layout from earlier directional study; full bracketing comparison (previous study found DP usually close to quantile). At each selected tile, retain only 8 *current live* actual anchors for next frame (spread in u), no history age beyond one frame. Current candidate pool fixed to those same 16 planned actual pixels, select 8 new minimum (also test min4 and fixed8) by farthest bound-aware chart phase gap. Cold/missing cache uses16. Add remaining current planned samples if certificate exceeds locked tolerance .06; no new unseen target shading. Earlier optional directional acceptance .12 retained only as separate explicitly relative result below, not silently weakening .06. At all16 actual current values exist; rerun strongest current-only cubic comparator if union stencil search worse, no extra live shades, if both fail hold. Earlier experiments report candidate estimates even on unaccepted cases for diagnostic comparison, not certified values; final one-dispatch crop includes actual no-extra-shade fallback and all selected pass.

Conventional equal live/storage comparator: actual regular 4×2/4×4 staggered current shades, 8 previous anchors, exact synthetic reprojected screen coordinates, same chart/revision/footprint gating, local Lanczos2-product weighting with support/extent clamp. Matched live count for adaptive plus separate fixed8 version. This is optimistic access to exact source material coordinates but not production FSR or full frame TAA and aliases high-frequency directional signals. Strongest comparison is same16 directional layout + current-only higher-order reconstruction.

## 2. Critical native pixel footprint correction

Pixel material filtering depends on projected footprint, even if underlying f(q) stable. Model centered square ξ uniform [-.5,.5]^2, chart footprint transform A, filtered f_A(q)=E f(q+Aξ). Using same square measure and component Hessian bounds H_ij, let D=A−B. Differentiate expected f(q+(B+sD)ξ). Subtract ∇f(q)·Dξ term because Eξ=0. Apply mean gradient bound and Cauchy with E[(r·ξ)^2]=||r||²/12, integrate s∈[0,1]:

    |f_A(q)−f_B(q)| <= Σ_ij H_ij ||D_i||₂ (||A_j||₂+||B_j||₂)/24.

Rows i,j correspond material coordinate axes. This is a coupled symmetric-footprint bound, not simply ignoring filter variation or using per-frame nominal mip level. A uniformly sampled square is invariant under the eight signed permutations of its axes; replace B by B S for such S, choose minimum valid bound. Exact square symmetry gives zero, not an artificial penalty. Actual anisotropic/other reconstruction filter needs correct kernel moments, permitted symmetries and support; nonlinear mip/BRDF/normal filtering cannot assume this model. Include finite precision and A representation discrepancy in bound. For source/target actual coordinate error add temporal Luδu+Lvδv; for material temporal variation add independently certified bound or reset.

Independent 9,000 analytic box-filter tests of sinusoidal material f (1800 each), no violations:
| footprint change | mean guard | mean actual | actual >.001 | accepted bound < .02 |
|---|---:|---:|---:|---:|
| same | 0 | 0 | 0 | 1800 |
| gentle | .000269 | .000092 | 0 | 1800 |
| moderate | .002686 | .000925 | 607 | 1800 |
| wild | .013276 | .004765 | 1264 | 1387 |
| exact signed 90° square axes swap | 0 | 0 | 0 | 1800 |

Wild actual max .0341. Square-swap naïve same parameter pairing guard .05175 mean despite exactly unchanged filtered field; symmetry minimization removes it. This proof can be used separately from temporal cache. Main synthetic field evaluates native box average exactly: each sin(k·q+phase) gets sinc(k·A.col0/2)·sinc(k·A.col1/2), where sinc(x)=sin(x)/x. Derivative bounds from unfiltered amplitudes conservatively cover box-filtered field. Use actual derivative and footprint, not inferred sparse image frequency.

## 3. Compact cache packing and math precision

8 anchors/tile. Model signed fixed-point local u,v offsets (each 16 bits, step 1/1024 chart units, refuse saturation/outside range), F32 origin, decoded F32 q, scalar R16F-normal/subnormal round-to-nearest color (software model, ties not hardware), error ≤ Lu(0.5/1024+conservative F32 ulp(u))+Lv(0.5/1024+ulp(v))+2^-11 for [0,1]. Actual q decoding and half values used in estimation, no exact source q/color as hidden oracle. Add footprint guard and any temporal data error. Test includes chart coordinates hundreds, real UV magnitudes/units vary, must choose actual range and precision. No recursive quantization of reconstructed values: original live samples encoded once, prior cache discarded next frame. F32 A, origin and projection/UV arithmetic need independent actual bounds; exact A used in CPU tests (do not claim hardware certification).

Nominal per live tile: 8×6 B=48 B scalar anchors, 8 B origin, 16 B footprint matrix, 12 B chart ID/revision/frame, 4 B count/flags =88 B, conservatively align96. At full 4K 129,600 tiles, one buffer ~12.44 MB, double ~24.88 MB (1.5 or3 B/output pixel) vs previous large 56 B/pixel phase-history concept. 25% selected ~3.11/6.22 MB, plus lookup/map/headers, transient current shaded data, full-resolution guide and renderer attachments. RGB half triples add 32 B/tile, 128 B aligned, ~16.59/33.18 MB full. Could share A/metadata per affine chart, or drop v for rigorously exact rank-one L_v=0, not implemented. Actual renderer guide primitive/chart ID R32 ~33.18MB at 4K plus depth/normal/UV, visibility and material data; no claim memory savings versus ordinary pre-baked texture cache or cost of guide is free.

## 4. Stable/animated tile results: pair and higher-order

Initial 36 scenes per family ×16 frames, 4,530 eligible tile frames (289,920 selected output pixels), independent actual point shader reference in chart space and native square filter; isotropic entirely refused (576), some zoom/path/missing frames held. Same geometry/homogeneous tile assumed here; crop results below add actual ID eligibility/motion. Mean fresh16 positive vs adaptive with actual prior8:
| family | fresh16 RMS | cache RMS | mean live /16 | strict .06 accepts |
|---|---:|---:|---:|---:|
| static | .01322 | .01322 | 10.58 | 416/576 |
| translating | .01270 | .01143 | 12.96 | 456/576 |
| rotating | .01282 | .01163 | 12.78 | 440/576 |
| fast rotation | .01236 | .01130 | 12.92 | 472/576 |
| zoom | .01313 | .01216 | 12.57 | 402/570 |
| known phase animation | .01239 | .01121 | 13.75 | 400/576 |
| material revision | .01333 | .01196 | 13.64 | 448/576 |
| disocclusion/chart replace | .01270 | .01205 | 12.81 | 406/504 |

Strict rejections are not successful quality certificates. Fixed8 live generally refuses moving frames (translation only137/576, phase82/576) and larger actual RMS. All valid guard observed violations zero. Negative ignoring revision335, ignoring zoom footprint49. At equal live/storage conventional reprojected Lanczos baseline aliases directional high-frequency signal (~.082 RMS), strong directional fresh16 still primary comparator. Actual production temporal and texture-space shading methods not run.

### Higher-order bounded interpolation, important quality upgrade even with no cache

For n=3 or4 distinct actual anchor phases u_i, target bracketed, interpolation weights w_i=∏_{j≠i}(u−u_j)/(u_i−u_j). If f is n-times differentiable in u with known M_n, exact interpolation remainder:

    M_n / n! * ∏ |u−u_i|
       + Σ |w_i| [Lv |v−v_i| + e_i].

Negative weights may amplify temporal errors and overshoot; accept only with finite separated u (>1e-4 in synthetic), bracket, sum(w)≈1, sum|w|≤3 and actual error guard. Do not clamp hidden true value. Intersect intervals from independent valid single/positive pair/cubic candidates; midpoint minimax, broad [0,1] range valid in synthetic. If empty interval (e.g. invalid revision), refuse rather than suppress. For sinusoid sum, M_n≤Σ|A_j k_{u,j}^n| before box filtering, derivative exists for stable analytic field. No general claim for arbitrary raster texture approximations, seams or sharp specular/BRDF. Precomputed current-only valid weights/condition and error bounds can improve previous directional shader with 3/4 taps on known authored chart. That may be more practical than cache.

Independent 14 scenes per family, 1,537 eligible tile frames:
| family | fresh16 positive | fresh16 cubic/interval | cache cubic RMS | mean live | strict accepts |
|---|---:|---:|---:|---:|---:|
| static | .01292 | .00492 | .00493 | 8.50 | 224/224 |
| translation | .01486 | .00619 | .00666 | 9.83 | 224/224 |
| rotation | .01392 | .00566 | .00612 | 10.65 | 211/224 |
| zoom | .01332 | .00497 | .00625 | 9.37 | 214/221 |
| known phase animation | .01255 | .00492 | .00617 | 9.84 | 224/224 |
| material revision | .01215 | .00470 | .00562 | 9.79 | 224/224 |
| disocclusion | .01283 | .00513 | .00595 | 10.67 | 185/196 |

Single-frame higher-order ~55–65% error reduction versus same shade positions positive; exact source values (not cache) and no new shades. Cache uses ~34–47% fewer live shades but slightly worse than fresh cubic on motion, some strict refusals. Ignored revision negative236 violations +63 empty intervals, ignored zoom footprint51 violations, all guarded zero. Starts at min4 often only modest live saving, lower quality or more empty cache next frame, not recommended by default. Exact isotropic224 refused.

Separate explicit relative experiment preserves earlier specialist positional certificate: tolerance min(.12,max(.06,E16_pos+.001 encoding reserve)), E16 computed from planned positions and Hessian/Lipschitz only, no extra shade. Do not reinterpret strict failure. Static live10.38 strict ->8.50 relative (all256 earlier-tier accept, only192 strict), same RMS .01343; translating13.67->13.61 minor, disocclusion12.83->12.59. Relative does not fix moving high-frequency gap problem. No strict thresholds changed in other experiments.

## 5. Actual 4K-coordinate crop tests and practical planning

96×64 output pixel crops at global 3840×2160 coordinates (face1760,960; hairline1664,440; silhouette1216,792; dense2512,1440), 12 frames per crop, 1,152 tile-times each. Synthetic exact per-pixel-center chart ID and two-pixel halo, chart affine pose rotates/scales/translates, phase offset on one component, moving geometric occluder crosses face/dense crop, material revision at frame7. Reproject current tile center through exact material point to previous tile; one previous tile only, require same chart and revision, previous frame exactly. Hairline/dense entirely mixed IDs refuse; no synthetic real character/true hair alpha or photorealistic screenshot. Only selected tile radiance quality evaluated; full crop shading work *proxy* =16 nominal ordinary shades per nonselected tile + actual selected live counts, not full crop final reconstructed image. Real guide, ordinary pipeline, temporal motion and depth/geometry passes still needed.

Initial pair strict .06: face971 eligible tile-times, mean15.45 live, full crop proxy .97114, RMS .01322 vs fresh16 .01512; silhouette978,15.99 live, .99967 proxy, .01657 vs .01910. Significant quality gain but nearly no shading savings; HOLD. Higher-order with iterative actual color interval search: face mean11.51 live, full crop proxy .76335, RMS .00732 vs current-only cubic .00727, accepts967/971. Silhouette mean13.12 live, .84728 proxy, .00854 vs .00914, accepts891/978. Failed strict cases need ordinary/fresh current fallback; proxy not proof of complete accepted output; actual live samples already spent. Fixed8 poor/mostly refuses; strict prior-anchor visibility control removed none due homogeneous halo. 

Sorted-neighbor scan restricted to nearest four left/right anchors (up to8), same valid subset bounds; reduce per-target sort. Test 6 families ×10×16 tile frames: translation full iterative search final1730 tests/tile, all repeats3210; sorted final1131, all2093, same9.34 live and RMS .00535; 8/12/16 tiered sorted total1792 +1318 gap scheduling metric checks, mean10.8 live, RMS .00510, accepted160/160. Fast rotation tiered total2151 plus1429 metric checks, 12.08 live, accepted142/160; zoom140/160 and more temporal error. These are CPU operation counts, not hardware time. 

### One actual shading dispatch, positional-only tier planning + zero-extra-shade fallback

Before any current shading, cached q/e, current visible chart coordinates and bound metadata suffice to choose candidate positions/tier 8/12/16 (use min positional bound over valid stencils, no color interval intersection in planner). Then shade actual current positions once, reconstruct intervals/cubic with real current shades. Planner may conservatively over-allocate relative to iterative color-based intersection, but avoids multiple shader sync/dispatch. At 16 all fresh baseline sample values already available, rerun current-only full cubic if history nearest-neighbor search makes a weaker result, no extra shade. If still fails, normal fallback. Can store selected 16 point indices per tile and recompute stencil after shading to avoid per-pixel plan buffer (price recomputation). 
| crop | fresh16 cubic RMS | practical cache RMS | mean live (eligible) | whole-crop shade proxy | strict accepts |
|---|---:|---:|---:|---:|---:|
| face | .00727 | .00681 | 13.18 | .85135 | 971/971 |
| silhouette | .00914 | .00806 | 14.93 | .94314 | 978/978 |
| hairline/dense | not evaluated | no specialist | nominal ordinary16 | 1 | 0 selected |

No violations. Current-only fallback chosen33/971 face,250/978 silhouette; no extra shades. Face temporal error .00862 -> .00814, silhouette .01281 -> .01123. Equal-live/storage conventional synthetic reprojected Lanczos face .06792 and silhouette .08088 (alias), not comparison to actual learned/temporal FG. This practical version is much more conservative than iterative color-intersection quality and saves only ~14.9%/5.7% whole-crop nominal shades. 
At cost mean face2,153 planning bound tests +1,314 reconstruction tests +1,335 gap-distance scheduling checks/tile; silhouette2,638+2,323+1,456. Each "test" may itself involve several ALU, sorting, division, memory; counts do not include actual guide construction, shader invocation/compaction, cache gather, footprint symmetry, synchronization, ID checks, ordinary shading, raster or CPU. Strong fresh16 CPU full comparator ~4,400 tests/tile but its stencil can often be precomputed offline from authored layout, not a fair per-frame cost comparison. Highly likely cache work loses versus ordinary cheap shader; do not recommend general live integration. Single-frame precomputed 3/4-tap certificate is lower-cost and most promising immediate next GPU experiment. 

## 6. Claude handoff (all implementation/PC separate)

- First implement only optional single-frame authored directional material interpolation higher-order candidate with precomputed actual visible positions/weights, bounded n-th directional derivatives and transverse error for decoded content and actual projection; compare prior positive two-tap branch, same16 shades, native prefilter, actual full-res supersampled/temporal reference, texture seams and view-dependent lighting controls, actual GPU. Never assume arbitrary shading smooth.
- Texture-space cache is appropriate only for expensive stable chart-constrained component not cheaply baked; benchmark actual existing TSS-like/atlas or fixed 1D texture solution, native normal temporal upscaler, fresh16 cubic, same average live work and storage, actual full-res geometry/ID/prepass and sparse compaction. Use true prior visible shade values/revisions, reproject from actual chart transform and current visibility, finite/valid footprint and quantization, reset on cut, shadow/view/light/material change or missing chart. Compare storage and throughput separately; actual Cici/party model/scene with lots of materials, hair/facial skin/cloth, animated geometry and dense environment. Dynamic specular/hair/transparent fields likely ineligible. Preserve fallback. No GPU speed claim from shade count.
- For broader material temporal bound reuse the footprint proof separately, if actual filter kernel matches or known covariance. 
- Reproduce: `node experiment.mjs > run.json`. Independently seeded CPU components executed, combined wrapper syntax checked. No production, PC or engine changes.
