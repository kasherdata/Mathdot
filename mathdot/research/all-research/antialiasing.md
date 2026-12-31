# Antialiasing and stable pictures

32 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="c-picture-quality-136"></a>
**Brief 136: sharper TAA.** Sharper TAA history filter. In a model all 15 moving pictures improve, 13 of them by 1.5 dB or more; still pictures are unchanged. Off by default.  
*From its notes:* It checks coefficient identities and runs the supplied temporal model with independent procedural wires, edges and sine texture, sRGB PSNR, 48 frames, last eight frames and 8x8 reference samples. … The still model is pixel-equal in all three inputs; all 15 moving inputs improve, 13/15 meet the 1.5 dB target; worst 1.246 dB, one sine case has reduced temporal steadiness. --strict reports the two synthetic target misses as an assertion.  
*Where:* [`mathdot/checks/picture-quality-136`](https://github.com/kasherdata/Mathdot/tree/2d4f6489292e3340fac122def9e9c9533d5d5122/mathdot/checks/picture-quality-136), branch `review/picture-quality-136-138-141`, commit 2d4f648929, 2026-12-27

### On a branch (2)

<a id="c-clean-edges"></a>
**Clean edges: smoothing that stays sharp in motion.** Replacement for TAA that knows when its history is wrong: sharp in motion, fewer trails, about TAA's price. Written so it can be rebuilt in another engine. Off by default.  
*From its notes:* Godot's TAA blurs the picture and leaves trails as soon as the camera moves. … This is a new way in its place, for about the same price. … Without this: FSR 2 at 100 % render scale is much better than TAA, and costs more. … Price on the software driver: TAA adds 100 to 116 ms to a frame, this 102 to 142 ms, FSR 2 353 ms.  
*Where:* [`mathdot/checks/clean-edges`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/checks/clean-edges), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

<a id="clean-edges"></a>
**Clean edges: how it works.** How the TAA replacement works: 16 jittered places, motion of the nearest neighbor, and rules for when history must be dropped (moved differently, 4 to 10 % nearer, outside the picture). The last rule did more than all others.  
*From its notes:* One picture can't tell how much of a pixel an edge covers. … Many pictures can, if each looks at a slightly different place in the pixel. … The pixel takes the motion of the nearest thing in its 3 x 3 neighborhood, so that the smooth border of a thing travels with it. … Written with one over the distance and three rows of a matrix made with doubles (clean_edges.cpp), because the inverse of a projection matrix loses just those digits.  
*Where:* [`mathdot/research/clean-edges`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/research/clean-edges), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

### Works on paper (16)

<a id="analytic-msaa-coverage-mask-lut"></a>
**Analytic MSAA coverage reconstruction from a finite mask table.** Turn an MSAA sample mask back into the true coverage of a straight edge. Better edges for certified single edges; saves little at 4 samples.  
*From its notes:* Jimenez et al., SMAA (2012): image-edge classification, subpixel area and spatial/temporal multisampling. … Example open-address load.5: MS4 1024 slots×12 bytes=12KiB, mean1.51 successful probes max18; … With known chart-line deviation margin δ=1/32 px (true membership allowed to disagree only inside ±δ across every queried sample and whole pixel), relax sample constraints by δ, allow b∈[-1−δ,1+δ], compute exact F(m,b−δ) lower and F(m,b+δ) upper.  
*Sources:* [iryoku.com/smaa/](https://iryoku.com/smaa/), [research.nvidia.com/labs/rtr/publication/yang2020survey/](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), [research.nvidia.com/publication/2018-08_correlation-aware-se](https://research.nvidia.com/publication/2018-08_correlation-aware-semi-analytic-visibility-antialiased-rendering), [docs.vulkan.org/spec/latest/chapters/primsrast.html](https://docs.vulkan.org/spec/latest/chapters/primsrast.html)  
*Related:* [guarded-implicit-mask-coverage](textures.md#guarded-implicit-mask-coverage)  
*Where:* [`mathdot/research/analytic-msaa-coverage-mask-lut`](https://github.com/kasherdata/Mathdot/tree/b08cf3287512f1dedda7e0641bb2728b9daecad9/mathdot/research/analytic-msaa-coverage-mask-lut), branch `review/analytic-msaa-coverage-mask-lut`, commit b08cf32875, 2026-12-29

<a id="compact-directional-temporal-anchors"></a>
**Compact material-coordinate temporal anchors and guarded higher-order detail reconstruction.** Store shaded detail on the material and reuse it over time, instead of on the screen. General use held back; a guarded cubic read helps at once.  
*From its notes:* Optional expensive, view-invariant, authored directional material component is a research candidate. … Conventional equal live/storage comparator: actual regular 4×2/4×4 staggered current shades, 8 previous anchors, exact synthetic reprojected screen coordinates, same chart/revision/footprint gating, local Lanczos2-product weighting with support/extent clamp. … Add footprint guard and any temporal data error. … RGB half triples add 32 B/tile, 128 B aligned, ~16.59/33.18 MB full.  
*Sources:* [arXiv 2502.17712](https://arxiv.org/abs/2502.17712), [research.nvidia.com/publication/decoupled-sampling-graphics-](https://research.nvidia.com/publication/decoupled-sampling-graphics-pipelines), [fileadmin.cs.lth.se/graphics/research/papers/2014/atss/](https://fileadmin.cs.lth.se/graphics/research/papers/2014/atss/), [diglib.eg.org/items/26878c6c-73c3-4b3a-9cf3-c5338c074a84](https://diglib.eg.org/items/26878c6c-73c3-4b3a-9cf3-c5338c074a84) and 3 more in the notes  
*Where:* [`mathdot/research/compact-directional-temporal-anchors`](https://github.com/kasherdata/Mathdot/tree/8d0ef80b12555d91d0da126547f59e12c8df9f96/mathdot/research/compact-directional-temporal-anchors), branch `review/compact-directional-temporal-anchors`, commit 8d0ef80b12, 2026-12-29

<a id="correlated-alpha-sample-masks"></a>
**Correlated subpixel alpha masks: geometric scissor is not independent opacity.** Compute which MSAA samples a cutout covers from one cell's formula. 53 % fewer reads at 16 samples, nothing when far.  
*From its notes:* queries-results.json: 18,900 planned fixtures, 17,743 valid geometry, 1,157 rejected near-pole, 145,280 covered samples. … 143,416 certified (98.72%), zero certified mismatches; unguarded polynomial vs quantized sampler 42 discrepancies, zero ideal discrepancies. … Small-footprint N8 .801 alpha-call ratio (19.9% fewer), N16 .473 (52.7% fewer); boundary N16 .981, minified .992, gray .945, perspective .936, elongated footprint .828. … These counts exclude grouping/UV/ALU/depth overhead.  
*Sources:* [docs.vulkan.org/spec/latest/chapters/primsrast.html](https://docs.vulkan.org/spec/latest/chapters/primsrast.html), [docs.vulkan.org/glsl/latest/chapters/builtins.html](https://docs.vulkan.org/glsl/latest/chapters/builtins.html), [research.nvidia.com/publication/2017-02_hashed-alpha-testing](https://research.nvidia.com/publication/2017-02_hashed-alpha-testing), [research.nvidia.com/publication/2011-06_stratified-sampling-](https://research.nvidia.com/publication/2011-06_stratified-sampling-stochastic-transparency) and 1 more in the notes  
*Related:* [alpha8-single-cell-hardware-fixture](#alpha8-single-cell-hardware-fixture)  
*Where:* [`mathdot/research/correlated-alpha-sample-masks`](https://github.com/kasherdata/Mathdot/tree/c5ae8c151e75588e14937c81e34915b0d91687fc/mathdot/research/correlated-alpha-sample-masks), branch `review/correlated-alpha-sample-masks`, commit c5ae8c151e, 2026-12-29

<a id="directional-detail-budget-sampling"></a>
**Directional detail sampling under a fixed character/environment shading budget.** Spend shading samples along the direction of detail inside a fixed budget. Specialist.  
*From its notes:* No native/GPU measurements or default changes. … 5×3 and3×5 add one distinct spare (=16, not used for bilinear). … Native-filtered directional field improvement 43.8% lower RMS face and 59.4% lower silhouette crop vs same budget guide baseline. … 129,600 tiles, exactly 2,073,600 finite/unique actual shade locations each = one quarter native shaded centers; portrait32,346 active directional tiles (24.96%), dense23,611 (18.22%).  
*Sources:* [cs.cmu.edu/~ph/texfund/texfund.pdf](https://www.cs.cmu.edu/~ph/texfund/texfund.pdf), [research.nvidia.com/publication/2016-12_towards-foveated-ren](https://research.nvidia.com/publication/2016-12_towards-foveated-rendering-gaze-tracked-virtual-reality), [research.nvidia.com/publication/2018-08_Adaptive-Temporal-An](https://research.nvidia.com/publication/2018-08_Adaptive-Temporal-Antialiasing), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-spatial/) and 1 more in the notes  
*Related:* [guarded-character-shading-budget](#guarded-character-shading-budget), [vrs-dual-budget-allocation](speed.md#vrs-dual-budget-allocation), [frontier-exact-lod-budget](geometry.md#frontier-exact-lod-budget)  
*Where:* [`mathdot/research/directional-detail-budget-sampling`](https://github.com/kasherdata/Mathdot/tree/04e28d6e53fb131da20c5ff2b04990c85e64385f/mathdot/research/directional-detail-budget-sampling), branch `review/directional-detail-budget-sampling`, commit 04e28d6e53, 2026-12-29

<a id="edge-latent-moment-aa"></a>
**Photorealism cross-lane: exact visible polygon moments + nonlinear material quadrature.** Exact area of a pixel covered by a triangle plus the average of the material inside, for smooth edges and sparkle together.  
*Sources:* [research.nvidia.com/publication/2018-08_correlation-aware-se](https://research.nvidia.com/publication/2018-08_correlation-aware-semi-analytic-visibility-antialiased-rendering), [research.nvidia.com/publication/2024-05_filtering-after-shad](https://research.nvidia.com/publication/2024-05_filtering-after-shading-stochastic-texture-filtering), [registry.khronos.org/vulkan/specs/latest-ratified/pdf/vkspec](https://registry.khronos.org/vulkan/specs/latest-ratified/pdf/vkspec.pdf#page=2736)  
*Related:* [projective-latent-cdf-aa](#projective-latent-cdf-aa)  
*Where:* [`mathdot/research/edge-latent-moment-aa`](https://github.com/kasherdata/Mathdot/tree/5651c102396a60cd1c5426ed195e584f5156e327/mathdot/research/edge-latent-moment-aa), branch `review/grumbus-edge-latent-moment-aa`, commit 5651c10239, 2026-12-29

<a id="frontier-multipath-reprojection"></a>
**Multiple reprojection path consistency (synthetic).** Check old frames over several paths: 18 % more wrong pixels rejected for 1.4 % fewer good ones.  
*From its notes:* Original toy conceptually inspired by exchange/path agreement in Alpöge's Riemann hypothesis remark and community proof guide, not a consequence of the theorem or use of arithmetic theta lifting. … Multiple-path validity checks and forward/backward consistency are established ideas.  
*Sources:* [alpo.ge/remark.pdf](https://alpo.ge/remark.pdf), [github.com/leanprover-community/riemann-hypothesis/blob/main](https://github.com/leanprover-community/riemann-hypothesis/blob/main/GUIDE.md)  
*Where:* [`mathdot/research/frontier-multipath-reprojection`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-multipath-reprojection), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-reprojection-image-patches"></a>
**Gram conditioning and multiple-path synthetic image registration.** Trust an old frame only if small picture patches agree over several paths. Rejects, doesn't correct.  
*From its notes:* Original benign frame-history reliability experiment extending frontier-multipath-reprojection's abstract tuples to actual analytic synthetic image patches. … The conceptual prompt is consistency of alternate transformation paths and Gram information highlighted in the Riemann proof research note, not a use of the proof or a new optical-flow theorem. … The combined filter accepts 470 fewer wrong matches (51.25%) and 24 fewer good matches (4.70%) than the tuned basic filter.  
*Where:* [`mathdot/research/frontier-reprojection-image-patches`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-reprojection-image-patches), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-2d-detail-reconstruction"></a>
**Guarded 2D chart reconstruction: integrated cubic and Peano bounds.** Rebuild fine shading from fewer samples as pixel averages, with an error limit. Tighter limits in 76 % of the tested pixels.  
*From its notes:* peano-bounds.mjs, peano-results: for same optimized nodes ±.85,±.36, Peano tightens some pixel error envelopes 75.7%; pixel-aligned Chebyshev-like grid ±.875,±.375 up to94.2%. … Same .015 absolute accepted error (reference normalized linear scalar), 10,240 tested per family: … A 2×2 VRS block generally shares one fragment shade, not necessarily a material-aware point at the precise chart node or an appropriate explicit target footprint.  
*Sources:* [dlmf.nist.gov/3.3](https://dlmf.nist.gov/3.3), [vcg.seas.harvard.edu/publications/20020101-ewa-splatting](https://vcg.seas.harvard.edu/publications/20020101-ewa-splatting), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-spatial/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-upscaler/)  
*Where:* [`mathdot/research/guarded-2d-detail-reconstruction`](https://github.com/kasherdata/Mathdot/tree/714c25241fa300ff60e494388d3d819a5bb381ba/mathdot/research/guarded-2d-detail-reconstruction), branch `review/guarded-2d-detail-reconstruction`, commit 714c25241f, 2026-12-29

<a id="guarded-character-shading-budget"></a>
**Character-priority shading budget with guarded chart reconstruction.** Spend more shading samples on characters and rebuild the rest. Not compared with a real temporal upscaler.  
*From its notes:* ordinary 0 extra: area-integrated Catmull-Rom over actual regular base points, center chart-ID aware, conservative renormalization and range clamp. … Stronger current native temporal upscaler/EASU/EWA not actually run. … Actual true continuous visible chart across full stencil with known pure fourth radiance derivative M4x,M4y, error B=(11/45)min(Mx+7My/6,My+7Mx/6) in screen pixel coordinates. … Every eligible fixture explicitly checks max actual reconstruction error ≤ bound.  
*Sources:* [research.nvidia.com/publication/2016-12_towards-foveated-ren](https://research.nvidia.com/publication/2016-12_towards-foveated-rendering-gaze-tracked-virtual-reality), [research.nvidia.com/publication/2018-08_Adaptive-Temporal-An](https://research.nvidia.com/publication/2018-08_Adaptive-Temporal-Antialiasing), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-spatial/)  
*Related:* [directional-detail-budget-sampling](#directional-detail-budget-sampling)  
*Where:* [`mathdot/research/guarded-character-shading-budget`](https://github.com/kasherdata/Mathdot/tree/23cb3910c417824bb3928193c0780d24bbb7ee96/mathdot/research/guarded-character-shading-budget), branch `review/guarded-character-shading-budget`, commit 23cb3910c4, 2026-12-29

<a id="multi-edge-microvisibility-aa"></a>
**Multi-edge microvisibility AA: bounded geometry and sparse positive visible shading.** Pixel edges with several surfaces by exact coverage and a few shading samples. Processor test; not for the general renderer.  
*From its notes:* CPU F64 synthetic pixel/sequence models, no GPU/native raster, engine changes, or production defaults. … Prior single-edge mask LUT does not infer multi-edge shapes; this study requires a conservative complete externally supplied list of candidate opaque projected polygons and depth uncertainty. … Smooth ribbons adaptive reuse2 .01148 RMS versus MS16 .03345, temporal32 .03467, .673 mean extra; frame-to-frame error variation .01077 vs temporal32 .02304.  
*Sources:* [research.nvidia.com/publication/2018-08_correlation-aware-se](https://research.nvidia.com/publication/2018-08_correlation-aware-semi-analytic-visibility-antialiased-rendering), [research.nvidia.com/sites/default/files/pubs/2018-08_Correla](https://research.nvidia.com/sites/default/files/pubs/2018-08_Correlation-Aware-Semi-Analytic-Visibility/CorrelationAwareVisibility_AuthorsVersion.pdf), [research.nvidia.com/publication/2011-02_subpixel-reconstruct](https://research.nvidia.com/publication/2011-02_subpixel-reconstruction-antialiasing), [people.csail.mit.edu/jrk/decoupledsampling/](https://people.csail.mit.edu/jrk/decoupledsampling/) and 2 more in the notes  
*Where:* [`mathdot/research/multi-edge-microvisibility-aa`](https://github.com/kasherdata/Mathdot/tree/cb362efb29c40f77befac511d15a0bb51ebf0313/mathdot/research/multi-edge-microvisibility-aa), branch `review/multi-edge-microvisibility-aa`, commit cb362efb29, 2026-12-29

<a id="phase-conditioned-temporal-aa"></a>
**Phase-conditioned temporal antialiasing and certified spectral moments.** Other order of the camera shake in TAA against patterns at certain speeds: mostly neutral, so no change.  
*From its notes:* Practical alternate: retain exact native 16 Halton positions, optimize ordering offline using fixed 96-Doppler training grid and 24 low-harmonic conjugate representatives. … Annealed swap objective max squared coherence + smooth fourth moment; … Aliased exact integer textures show current neighborhood variance collapses, history cannot improve: Halton RMS .21118 and temporal error-difference .29038 vs reorder .20731/.29466. … N=3 initial1118, fixed1704, adaptive2487.  
*Sources:* [research.nvidia.com/labs/rtr/publication/yang2020survey/](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), [w3.impa.br/~diego/publications/YanEtAl09.pdf](https://w3.impa.br/~diego/publications/YanEtAl09.pdf), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-temporal/)  
*Where:* [`mathdot/research/phase-conditioned-temporal-aa`](https://github.com/kasherdata/Mathdot/tree/3b703eb0b4ccb13e0bcb66edf7fafcdf03aaca28/mathdot/research/phase-conditioned-temporal-aa), branch `review/phase-conditioned-temporal-aa`, commit 3b703eb0b4, 2026-12-29

<a id="projective-latent-cdf-aa"></a>
**Perspective-correct latent material edge integration.** Material edges inside a pixel averaged with exact perspective.  
*From its notes:* No production renderer changes or GPU measurements. … Extends the affine latent edge integration by treating the perspective interpolation exactly. … Independent reference is 12x12 and 24x24 product Gauss integration over each triangle, one pair refused when the reference failed convergence threshold. … Linear-radiance RMS error (lower is better;  
*Related:* [edge-latent-moment-aa](#edge-latent-moment-aa), [gln-radial-ornament-footprint](textures.md#gln-radial-ornament-footprint)  
*Where:* [`mathdot/research/projective-latent-cdf-aa`](https://github.com/kasherdata/Mathdot/tree/be8fae4dea1403aa1c87ee0177bef293b535d33f/mathdot/research/projective-latent-cdf-aa), branch `review/grumbus-projective-latent-cdf-aa`, commit be8fae4dea, 2026-12-29

<a id="projective-slope-specular-aa"></a>
**Projective slope-domain geometric specular antialiasing.** Thin highlights on polished ornament kept sharp by integrating over the slopes inside the pixel. For known shapes and directional light.  
*From its notes:* Actual synthetic CPU ray renders show sharp polished jewelry glints can be preserved without broadening the roughness or hoping to hit tiny peaks with ordinary samples. … Full base direct actual 8×8 sample grid, independently identified physical H-alignment ROI enlarged by 3×3; actual direct 64×64 then128×128 rays within ROI. … Exact known-geometry direct 128×128 sample integration on union, independent whole-scene 4×4 vs specialized ray geometry parity max1.21e−11/3.93e−12.  
*Sources:* [jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecula](https://www.jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecularAA.pdf), [jcgt.org/published/0010/02/02/](https://www.jcgt.org/published/0010/02/02/), [rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slo](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slope_1.pdf), [rgl.epfl.ch/publications/Yan2014Rendering](https://rgl.epfl.ch/publications/Yan2014Rendering)  
*Related:* [native-projective-specular-aa-fixture](#native-projective-specular-aa-fixture)  
*Where:* [`mathdot/research/projective-slope-specular-aa`](https://github.com/kasherdata/Mathdot/tree/68734a774e26899cec4c7359aade709c5880d22f/mathdot/research/projective-slope-specular-aa), branch `review/projective-slope-specular-aa`, commit 68734a774e, 2026-12-30

<a id="quality-adaptive-actual-ray-aa"></a>
**Quality-first adaptive actual-ray antialiasing — promising optional research.** Extra real samples only where edges or detail need them, found from one pass and kept for one more frame. Promising; processor pictures only.  
*From its notes:* Actual rendered synthetic scene and measured CPU image quality, not a Mathdot game GPU result. … 16-frame deterministic sequence; mean metrics after first four frames, Reinhard RGB RMS, RMS of temporal change in error relative to each frame's supersampled reference, worst1% pixel-time RMS (average per-frame tail), detail ROI. … High tier RMS −50.6% and temporal −50.3% vs full16, vs strongest tested near-matched uniform48 −12.3% RMS and −12.4% temporal.  
*Sources:* [research.nvidia.com/publication/2018-08_Adaptive-Temporal-An](https://research.nvidia.com/publication/2018-08_Adaptive-Temporal-Antialiasing), [research.nvidia.com/publication/2019-03_improving-temporal-a](https://research.nvidia.com/publication/2019-03_improving-temporal-antialiasing), [leiy.cc/publications/TAA/TemporalAA.pdf](https://www.leiy.cc/publications/TAA/TemporalAA.pdf)  
*Where:* [`mathdot/research/quality-adaptive-actual-ray-aa`](https://github.com/kasherdata/Mathdot/tree/814db44ba7592b8c08f881f0bc462bd12bbd36f7/mathdot/research/quality-adaptive-actual-ray-aa), branch `review/quality-adaptive-actual-ray-aa-visual`, commit 814db44ba7, 2026-12-30

<a id="temporal-coverage-history"></a>
**Exact authored coverage transport for temporal antialiasing: specialist HOLD.** Carry the share of each layer over time instead of blended color. Only with known layers.  
*From its notes:* No native shader changes, GPU/PC execution, proprietary frame-generation integration or general performance claim. … Playdead Temporal Reprojection AA (neighborhood clipping); … Independent noise: corrected direct-history ~35.8% lower linear RMS and 76.8% lower temporal RMS than direct current, but disocclusion worsens 26.4% (.010745 vs .008499), and exact matched-region spatial/temporal excess at k=1 up to .03865/.04247 display-code RMS (prior perceptual/motion acceptance branch).  
*Sources:* [research.nvidia.com/labs/rtr/publication/yang2020survey/](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), [github.com/playdeadgames/temporal](https://github.com/playdeadgames/temporal), [developer.download.nvidia.com/gameworks/events/GDC2016/msalv](https://developer.download.nvidia.com/gameworks/events/GDC2016/msalvi_temporal_supersampling.pdf)  
*Where:* [`mathdot/research/temporal-coverage-history`](https://github.com/kasherdata/Mathdot/tree/2419eb80dbc3e821ec7af7a51dc7901740c6a035/mathdot/research/temporal-coverage-history), branch `review/temporal-coverage-history`, commit 2419eb80db, 2026-12-30

<a id="thin-cylinder-analytic-coverage-glint"></a>
**Analytic projected circular-tube coverage, depth-ordered crossings and GGX-adaptive sector glints.** Wires and rods thinner than a pixel: exact cover and highlights.  
*From its notes:* REVIEW optional authored circular-wire/tube quality path, especially adaptive sector shading on glossy subpixel rods. … HOLD any general mesh/foliage/hair replacement or global shader enable. … Actual moving thin wire 32 phases, subpixel translation, end cells use 8× fallback; … Independent 64×64 supersample comparison max .000825 linear RGB; exact intersection model vs independent-alpha RMSE .05824, 4× .07815, 8× .04612.  
*Sources:* [docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.](https://docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.html), [docs.vulkan.org/spec/latest/chapters/primsrast.html#primsras](https://docs.vulkan.org/spec/latest/chapters/primsrast.html#primsrast-multisampling), [diglib.eg.org/items/180fa65c-b842-405d-b5e6-e0f39338373e](https://diglib.eg.org/items/180fa65c-b842-405d-b5e6-e0f39338373e), [developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-](https://developer.nvidia.com/gpugems/gpugems2/part-iii-high-quality-rendering/chapter-22-fast-prefiltered-lines) and 1 more in the notes  
*Where:* [`mathdot/research/thin-cylinder-analytic-coverage-glint`](https://github.com/kasherdata/Mathdot/tree/547447fe7b404555dac84b817eedc2501910abfe/mathdot/research/thin-cylinder-analytic-coverage-glint), branch `review/thin-cylinder-analytic-coverage-glint`, commit 547447fe7b, 2026-12-29

### Right but tiny (2)

<a id="cyclic-jitter-spectral-balance"></a>
**Cyclic weighted-EMA jitter balance — HOLD general change.** Better order of TAA jitter by its spectrum: a few percent, no general win.  
*From its notes:* No renderer changes, PC/GPU work or shared/claimed paths. … Box reference12×12; separate 24×24 and48×48 at t9,31. … Metric RMS tonemapped RGB, temporal error-difference RMS, worst1% pixel-time RMS, and ID mismatch region RMS. … New table improves stationary face RMS28.5%, wire8.3%, but conventional rank-Sobol stronger (38.2%,22.6%) in 64-frame run.  
*Sources:* [leiy.cc/publications/TAA/TemporalAA.pdf](https://www.leiy.cc/publications/TAA/TemporalAA.pdf), [research.pixar.com/docs/2018.Others.CKK.pdf](https://research.pixar.com/docs/2018.Others.CKK.pdf), [research.nvidia.com/publication/2022-07_spatiotemporal-blue-](https://research.nvidia.com/publication/2022-07_spatiotemporal-blue-noise-masks)  
*Related:* [texture-memory-math-triage](textures.md#texture-memory-math-triage)  
*Where:* [`mathdot/research/cyclic-jitter-spectral-balance`](https://github.com/kasherdata/Mathdot/tree/bfecd91d7cac7cf2c41885f53b78f67ea50c9fd5/mathdot/research/cyclic-jitter-spectral-balance), branch `review/cyclic-jitter-spectral-balance`, commit bfecd91d7c, 2026-12-30

<a id="direct-clip-delta-motion"></a>
**Direct clip-delta motion vectors — accurate but mostly below output quantization.** More exact motion vectors for tiny movements; mostly below what the format stores.  
*From its notes:* Public joint proof source screens, coordinated with both lanes: … Exact algebra identity, not proven stable evaluation. … Pixel error at 3840×2160 to evaluate scale; not rendered pixels. … Stronger same-input rounded double/cross reduce some pre-half error but cannot recover lost clip delta.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L9390-L9445), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Bessel/GramSection.lean#L116-L132)  
*Where:* [`mathdot/research/direct-clip-delta-motion`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/direct-clip-delta-motion), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Record (1)

<a id="perceptual-motion-acceptance"></a>
**Perceptual and temporal acceptance: avoid improvements that merely lower global RMS.** How to judge pictures in motion: a smaller average error can still flicker twice as much. Uses FLIP and time measures.  
*From its notes:* This is a deterministic independent challenge, rather than a rerun of all prior Mathdot research. … 128×96 ×12 frames each, 4×4 analytic supersampling of authored moving face/body, garments, narrow hair-like strands, eyes/mouth, glints, smooth/dense textured background, dark exposure. … Frozen before execution: require =5% global linear RMS improvement and all predeclared proxy components = max(1.10×baseline, baseline+.001). … Define E_k = sqrt(max(0,mean k largest d_i)).  
*Sources:* [research.nvidia.com/publication/2020-07_FLIP](https://research.nvidia.com/publication/2020-07_FLIP), [github.com/NVlabs/flip/blob/dde1eca98fae6d95a47386da8aaa9ce9](https://github.com/NVlabs/flip/blob/dde1eca98fae6d95a47386da8aaa9ce9cd649d4c/python/flip_api.py), [ece.uwaterloo.ca/~z70wang/publications/ssim.html](https://www.ece.uwaterloo.ca/~z70wang/publications/ssim.html), [cl.cam.ac.uk/~rkm38/pdfs/mantiuk2021_VideoVDP.pdf](https://www.cl.cam.ac.uk/~rkm38/pdfs/mantiuk2021_VideoVDP.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/perceptual-motion-acceptance`](https://github.com/kasherdata/Mathdot/tree/7bd8b524791deec4be732701e52ad9c05a63ef85/mathdot/research/perceptual-motion-acceptance), branch `review/perceptual-motion-acceptance`, commit 7bd8b52479, 2026-12-30

### Failed (3)

<a id="alpha8-single-cell-hardware-fixture"></a>
**MSAA8 alpha sample sharing: cheap single-cell gate, wave-shape and six actual sample variant.** Share alpha reads between 8 MSAA samples when they land in one texel. Correct, but the shader overhead eats the gain in general.  
*From its notes:* On shared rectangle each mip alpha is bilinear in unwrapped UV and constant trilinear mip weight makes their sum bilinear. … For modeled nearest fractional step q, target alpha error ≤q (2 components half q, partial derivatives≤1); floor ≤2q. … CPU uses 2e−5 arithmetic reserve; not certified actual device error. … Both take std430 Query (4×16B =64B): uvJ0 = [u,v,J00,J01];  
*Sources:* [docs.vulkan.org/spec/latest/chapters/primsrast.html#primsras](https://docs.vulkan.org/spec/latest/chapters/primsrast.html#primsrast-multisampling), [learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-i](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist1-setsamplepositions), [docs.vulkan.org/spec/latest/appendices/compressedtex.html](https://docs.vulkan.org/spec/latest/appendices/compressedtex.html), [docs.vulkan.org/spec/latest/chapters/textures.html](https://docs.vulkan.org/spec/latest/chapters/textures.html) and 1 more in the notes  
*Related:* [correlated-alpha-sample-masks](#correlated-alpha-sample-masks), [variance-certified-mip-footprint](textures.md#variance-certified-mip-footprint), [gln-nearest-pcf-pushforward](shadows.md#gln-nearest-pcf-pushforward)  
*Where:* [`mathdot/research/alpha8-single-cell-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/6306f025e22f8db0f88c3b337434380c3519fbd6/mathdot/research/alpha8-single-cell-hardware-fixture), branch `review/alpha8-single-cell-hardware-fixture`, commit 6306f025e2, 2026-12-30

<a id="rank-one-history-gamut"></a>
**Literature-led AA review: local rank-one history color projection (HOLD).** TAA: limit old colors along their main direction. No steady gain in nine scenes.  
*From its notes:* VRS chroma/history samples allocation rather than history color support. … This study is specifically local color geometry from already available nine samples—not another jitter/mip/visibility/phase-history or FSR4 method. … Cost: 2 ×9 farthest squared distances, 9 projection dots, 9 perpendicular residual norms plus reductions/sqrt/rcp, then output projection. … With 160FPS/6.25ms total frame, don't assume paper's +0.2ms is trivial on target.  
*Sources:* [doi 10.1145/3681758.3697996](https://doi.org/10.1145/3681758.3697996), [developer.download.nvidia.com/gameworks/events/GDC2016/msalv](https://developer.download.nvidia.com/gameworks/events/GDC2016/msalvi_temporal_supersampling.pdf), [webpages.tuni.fi/vga/publications/k_DOP_Clipping.html](https://webpages.tuni.fi/vga/publications/k_DOP_Clipping.html), [webpages.tuni.fi/vga/publications/k_DOP_clipping__supplement](https://webpages.tuni.fi/vga/publications/k_DOP_clipping__supplementary_material.pdf) and 5 more in the notes  
*Related:* [virtual-fiber-lantern-transport](materials.md#virtual-fiber-lantern-transport)  
*Where:* [`mathdot/research/rank-one-history-gamut`](https://github.com/kasherdata/Mathdot/tree/125e8b04ddbc1e5166519b9251b8649b864b1333/mathdot/research/rank-one-history-gamut), branch `review/rank-one-history-gamut`, commit 125e8b04dd, 2026-12-30

<a id="reactive-temporal-innovation"></a>
**Reactive history innovation: HOLD the general method.** TAA that notices surprising changes: helps moving glass, hurts elsewhere. Not in general.  
*From its notes:* AMD FSR3 integration documents authored R8 reactive masks and opaque-only vs final-color generation; … Those make ordinary alpha and pre/post compositing masks strong comparators, not claimed novel here. … All scores in componentwise Reinhard RGB: RMS, RMS temporal change of error, worst-percentile RMS (top1%), RMS frames26–29. … Separate translucency (explicit separable scene) improves moving glow RMS31% and worst tail54%, but statically fine emissive aliasing much worse.  
*Sources:* [research.nvidia.com/labs/rtr/publication/yang2020survey/](https://research.nvidia.com/labs/rtr/publication/yang2020survey/), [gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-upsc](https://gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-upscaler/), [gpuopen.com/learn/ue-fsr/](https://gpuopen.com/learn/ue-fsr/)  
*Where:* [`mathdot/research/reactive-temporal-innovation`](https://github.com/kasherdata/Mathdot/tree/c5b0719724b96aac4571d4977186d6b6fbbe54b7/mathdot/research/reactive-temporal-innovation), branch `review/reactive-temporal-innovation`, commit c5b0719724, 2026-12-30

## Only for Godot

### On a branch (1)

<a id="native-detail-ssaa-fixture"></a>
**Native high-quality SSAA detail capture (review only).** Tool for sharp pictures with 4 to 16 samples per pixel, by rendering larger.  
*From its notes:* This turns the previous synthetic actual-ray detail result into a test of ordinary native raster rendering, before proposing an engine ray-tracing feature that does not exist. … Native regular 640×360 output: one, TAA, SMAA, MSAA4/8, optional MSAA8+TAA, native bilinear internal 2×, native2+TAA. … Actual separate enlarged SubViewport: 2× (4 raster pixels per output pixel), 2×+TAA, 4× (16), optional 8× (64). … Use 8× to judge 4× quality convergence at 640×360 or smaller.  
*Where:* [`mathdot/research/native-detail-ssaa-fixture`](https://github.com/kasherdata/Mathdot/tree/6d36a1643637aad48d382a637ac94c0348cfe754/mathdot/research/native-detail-ssaa-fixture), branch `review/native-detail-ssaa-fixture`, commit 6d36a16436, 2026-12-30

### Works on paper (5)

<a id="history-gamut-hardware-fixture"></a>
**High-chroma TAA history gamut — isolated hardware acceptance, HOLD optional.** Test for a graphics card: limit old TAA colors by their real color range. Moving many-colored parts 17 % better, but more flicker.  
*From its notes:* This prepares an actual local RenderingDevice workload for PC Claude; it is not a native engine patch or measured GPU result. … 24,576 witness records: native RGB raw max abs clip error .18618,17 channels.01 versus F64 ideal; raw DOP32 mean max .23160,126 channels.01; raw DOP32 current max .16532,92 channels.01. … Temporal or tail 5% vs native = REFUSE for that scene; baseline numerical failure and all nonfinite must be examined independently, no auto pass.  
*Sources:* [webpages.tuni.fi/vga/publications/k_DOP_Clipping.html](https://webpages.tuni.fi/vga/publications/k_DOP_Clipping.html), [webpages.tuni.fi/vga/publications/k_DOP_clipping__supplement](https://webpages.tuni.fi/vga/publications/k_DOP_clipping__supplementary_material.pdf)  
*Where:* [`mathdot/research/history-gamut-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/79ddd0e4b027883bdb190c3c17e4046757b9a16a/mathdot/research/history-gamut-hardware-fixture), branch `review/history-gamut-hardware-fixture`, commit 79ddd0e4b0, 2026-12-30

<a id="native-projective-specular-aa-fixture"></a>
**Native projective-slope specular AA, standalone authored fixture.** Calmer thin highlights on polished shapes; ready as a test project, not run on a card.  
*From its notes:* Research source ready; native and hardware validation pending. … Calculated full screen RMS −86.7% vs modeled native roughness limiter, −52.6% vs actual64 with ordinary SS16 fallback (whole screen numbers combined original full measured residual sum and actual changed pixel rerender). … Native off1 vs custom point1 calibration requires tone RMS≤.003, worst1%≤.025. … High-res eligible 8× vs16× (or16× vs32×) convergence gate RMS.02, else HOLD.  
*Sources:* [rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slo](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slope_1.pdf), [jcgt.org/published/0010/02/02/](https://www.jcgt.org/published/0010/02/02/)  
*Related:* [projective-slope-specular-aa](#projective-slope-specular-aa)  
*Where:* [`mathdot/research/native-projective-specular-aa-fixture`](https://github.com/kasherdata/Mathdot/tree/b7ad61e0a43a535293062db8328f98f4c65ea113/mathdot/research/native-projective-specular-aa-fixture), branch `review/native-projective-specular-aa-fixture`, commit b7ad61e0a4, 2026-12-30

<a id="taa-selective-disocclusion"></a>
**Selective TAA disocclusion clipping — practical ghost-tail reduction, CPU only.** TAA: clear ghosts only where something was just uncovered: 66 % less error there. Weak spot: fine patterns under a shaking camera.  
*From its notes:* Uses Catmull-Rom history (9 optimized samples equivalent to separable 4×4), 3×3 variance clip in HDR, dynamic size driven by closest-neighbor velocity, soft velocity-change disocclusion, base 1/16 current-frame blend, tone map blend and contrast-dependent factor. … Bright wide moving occluder: disocclusion RMSE .230093 → .078820 (65.7% reduction), stable temporal error variation .032396 → .005666 (82.5% reduction), whole-frame RMSE .05150→.03409.  
*Sources:* [advances.realtimerendering.com/s2014/](https://advances.realtimerendering.com/s2014/), [research.nvidia.com/labs/rtr/publication/yang2020survey/](https://research.nvidia.com/labs/rtr/publication/yang2020survey/)  
*Where:* [`mathdot/research/taa-selective-disocclusion`](https://github.com/kasherdata/Mathdot/tree/5ead6d848261da71c212dda4f75be1f82391a5b5/mathdot/research/taa-selective-disocclusion), branch `review/taa-selective-disocclusion`, commit 5ead6d8482, 2026-12-29

<a id="temporal-signed-reactive-mask"></a>
**Native transparency-reactive mask semantics, signed reversal specialist and history-debt bound.** The mask that tells FSR 2 about transparent things is built wrongly for darkening ones; a mask that knows the blend mode.  
*From its notes:* Priority: verify and correct native FSR2 negative/incorrect alpha-derived mask, use dedicated blend-aware material mask and established public color-difference heuristic. … REVIEW a narrow signed color-reversal/composition supplement. … Actual game reportedly uses FSR4 D3D12 plugin; its source and effective mask use were not available. … Example a=.5: mix .5, add .25, sub−.25, mul0; mixed sum .25 and similarity .70993 exponent2.74042, CPU pow nonfinite.  
*Sources:* [gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-temp](https://gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-temporal/), [github.com/GPUOpen-Effects/FidelityFX-FSR2](https://github.com/GPUOpen-Effects/FidelityFX-FSR2), [gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-ml/](https://gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-ml/), [gpuopen.com/amd-fsr-upscaling/](https://gpuopen.com/amd-fsr-upscaling/)  
*Where:* [`mathdot/research/temporal-signed-reactive-mask`](https://github.com/kasherdata/Mathdot/tree/d50883f37c820041b4505a770db118510b4d9e26/mathdot/research/temporal-signed-reactive-mask), branch `review/temporal-signed-reactive-mask`, commit d50883f37c, 2026-12-29

<a id="thin-wire-coverage-native-fixture"></a>
**Thin-wire native and isolated sample-mask hardware acceptance fixture.** Prepared graphics card test for thin wires with sample masks. Not run.  
*From its notes:* HOLD production and native material recommendation. … Actual CPU source-mask generation, shaderc compile, CPU sample-mask expectations and synthetic scorer self-test passed. … Prior actual CPU result at33.6px: wire area new0.81%, optimal same-area binary oracle RMS .1821, fractional mask/8-sample ordered count99.84% area and .0383 RMS. … Twigs nearest8 count137% area, ordered8 100.56%; broad leaf ordinary current option generally preferable.  
*Sources:* [docs.vulkan.org/refpages/latest/refpages/source/SampleMask.h](https://docs.vulkan.org/refpages/latest/refpages/source/SampleMask.html), [docs.vulkan.org/spec/latest/chapters/fragops.html](https://docs.vulkan.org/spec/latest/chapters/fragops.html), [docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDe](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceFeatures.html), [learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_blend_desc) and 2 more in the notes  
*Related:* [native-hardware-scalar-mip](textures.md#native-hardware-scalar-mip), [native-droplet-coverage-fixture](materials.md#native-droplet-coverage-fixture), [projective-ratio-gpu-fixture](speed.md#projective-ratio-gpu-fixture)  
*Where:* [`mathdot/research/thin-wire-coverage-native-fixture`](https://github.com/kasherdata/Mathdot/tree/daec8df474ed1f19b45633ff430a2398eeb894b7/mathdot/research/thin-wire-coverage-native-fixture), branch `review/thin-wire-coverage-native-fixture`, commit daec8df474, 2026-12-30

### Record (1)

<a id="c-round18-render-audit"></a>
**Round 18 renderer review (#136 and #137) — do not ship yet.** Review that held back the first sharper TAA and sun shadow versions until they were measured.  
*From its notes:* The supplied research archive reports moving-image and sun-shadow improvements in its own running 4.9-dev build, but the scene's input photographs and compiled binaries are absent. … No independent native graphical timings or image parity results were obtained. … No shader has been changed in this review. … The prose assertion that a still camera is identical requires actual zero fractional history displacement, including moving objects, jitter, and finite precision.  
*Sources:* [registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html)  
*Where:* [`mathdot/checks/round18-render-audit`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/round18-render-audit), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31
