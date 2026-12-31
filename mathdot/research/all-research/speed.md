# Speed

94 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="c-spatial-pages"></a>
**Spatial pages validation.** Split big crowds of instances into spatial pages: 63 to 69 % fewer instances to test, but 25 to 44 times more batches. Only for the right scenes.  
*From its notes:* This creates a disposable project and calls the actual GDScript helper, actual Mesh, MultiMesh, MultiMeshInstance3D and Camera3D APIs. … A real Camera3D produces six frustum planes for each of 36 views. … At 64-unit cells, instance candidates fell 69.3% (clustered) and 62.6% (dispersed), with visible batch counts rising 25.1× and 44.4×. … Both runs passed 1,225,850 assertions, zero failures.  
*Where:* [`mathdot/checks/spatial-pages`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/spatial-pages), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Works on paper (28)

<a id="frontier-conservative-support-proxy"></a>
**Conservative support-proxy selection via mean width.** Pick the tightest culling volume (sphere, box or slabs) by its mean width.  
*From its notes:* Research prompted by the support-function arithmetic in OpenAI's extended Riemann hypothesis preprint section “Additive sharing and its normalization” (minimum of finite support functions) and companion tensor geometry. … Use only safe single-plane rejection, not exact intersection/hull. … Timing worker hosted V8 and root Node are materially different: root medians per576k queries AABB19ms, OBB23, sphere11, selected35, combined38, triple35; worker had217/425/137/288/528/598 ms.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex), [github.com/openai/math/blob/main/preprints/Euclidean-geometr](https://github.com/openai/math/blob/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/intro.tex)  
*Where:* [`mathdot/research/frontier-conservative-support-proxy`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-conservative-support-proxy), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rotation-cap-cull"></a>
**Exact ideal-arithmetic rotated-plane sphere support.** Exact culling limit for a sphere that may turn by up to an angle.  
*From its notes:* Independent synthetic study only, no integration. … Consider a sphere with center c relative to a rotation pivot and radius r, inward unit plane normal n, unchanged plane offset b, a normal allowed to rotate by angle theta in [0,pi], and independent translation within radius T. … Put d=dot(c,n), t=norm(c×n), L=hypot(d,t). … Numerical sample grid is only a lower reference; constructed witness and ideal-arithmetic derivation explain the exact support.  
*Where:* [`mathdot/research/frontier-rotation-cap-cull`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rotation-cap-cull), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-tensor-dynamic-replay"></a>
**Bounded adaptive cache order: measured-data replay (HOLD).** Replay of measured data to choose a memory order per frame; gains shrink to about 7 %.  
*From its notes:* The three required CSV inputs are the prior independently measured synthetic CPU benchmark tables in the fixed adjacent frontier-tensor-fast-selector directory. … Policy starts with v1, waits eight stable frames, then probes usable A/B/B/A frames; chooses alternative only if both paired comparisons agree and average gain exceeds max(5%, .05 ms). … Recheck after 64 frames; cancel incomplete probe on change of generation. … 256-frame −9.39% (with reuse −10.02% and one trace regress).  
*Where:* [`mathdot/research/frontier-tensor-dynamic-replay`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-tensor-dynamic-replay), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-tensor-fast-selector"></a>
**Fast source-locality routing without advance workload identity.** A detector of about .01 ms picks a tile order by where the source data lies: 6.6 ms instead of 7.2 to 8.2 on a processor.  
*From its notes:* Original CPU follow-up to frontier-tensor-native-workload. … No real renderer or actual GPU inference. … Choose source-layer Morton only if distinct sources ≥1024 and fewer than 25% sampled pairs have same source layer and Manhattan coordinate distance ≤3; otherwise row. … Exploratory refinement v2 adds coordinate-only unique count and near-neighbor rate ignoring layer (distance ≤8); veto source when coordinate count≥2048 and ≥75% near, intended to reject local-scatter family6.  
*Related:* [frontier-tensor-native-workload](#frontier-tensor-native-workload), [frontier-tensor-tile-geometry](#frontier-tensor-tile-geometry)  
*Where:* [`mathdot/research/frontier-tensor-fast-selector`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-tensor-fast-selector), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-tensor-native-workload"></a>
**Actual C++ synthetic tile-local pixel gather and ordering.** Order of small tiles measured in real C++: grouping by where the source data lies helps scattered reads, not ordinary ones.  
*From its notes:* Independent practical CPU follow-up to proof-inspired shared input geometry and finite-cache models; ordinary Morton and source sorting are established ordering tools, not new tensor theorem applications. … 1024² destination, 3 source layers, 16×16 uniquely written output tiles. … Fixed five-tap integer filter, clamped within source tile (not a general image filter). … Each mapping determines which input tile/layer is read.  
*Related:* [frontier-tensor-fast-selector](#frontier-tensor-fast-selector)  
*Where:* [`mathdot/research/frontier-tensor-native-workload`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-tensor-native-workload), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-tensor-output-tradeoff"></a>
**Output-locality tradeoffs in dependency-aware tile scheduling.** The same with writes counted: some of the gain disappears.  
*From its notes:* Synthetic CPU cache model / research only. … This follow-up to Mathdot's frontier-tensor-tile-geometry experiment asks whether the earlier input-locality gains survive when output writes also have a cost. … 32×32 output tiles per view, six consecutive synthetic frames per seed. … Source ordering can lose despite read gains: warped at weight4 is 45.6% more total cost than output Morton, and disjoint view 26.8% worse.  
*Where:* [`mathdot/research/frontier-tensor-output-tradeoff`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-tensor-output-tradeoff), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-tensor-tile-geometry"></a>
**Input dependency geometry for synthetic render-tile cache scheduling.** Cache model: warped or shared inputs miss 28 % less with a source-based tile order.  
*From its notes:* This original experiment borrows only the conceptual idea that shared information can have a geometric cost from the OpenAI November 24 2026 tensor-geometry paper, . … Synthetic 32×32 output tiles, each with read-only 3×3 clamped input footprint, and a unique per-output-view auxiliary dependency for 2-view cases. … Overlap lookahead usually loses to simpler source sorting and took ~3.9–13.6ms versus layer-source Morton ~.17–.47ms in this small run.  
*Sources:* [github.com/openai/math/blob/main/preprints/Euclidean-geometr](https://github.com/openai/math/blob/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/intro.tex)  
*Related:* [frontier-tensor-fast-selector](#frontier-tensor-fast-selector)  
*Where:* [`mathdot/research/frontier-tensor-tile-geometry`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-tensor-tile-geometry), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="google-cluster-affine-lights"></a>
**Bounded affine clusters of far diffuse point lights.** Replace a group of far, weak lamps by one term plus slope, with an error limit. Diffuse light only.  
*From its notes:* Only explicitly eligible HDR nonnegative, point-size zero, unshadowed/unprojected, diffuse-only Lambert, no those other terms, no custom light, identical light layer/bake/material applicability, source normal/unit and coordinate precision known, decay d=0, finite light and cluster parameters. … Far .25: affine retains 7,940/32,768 light evaluations (75.8% fewer), 60.3% fewer than strong cone+omit, mean error much lower (.0000209 vs .000535 RMSE, 96.1% lower).  
*Sources:* [arXiv 2112.14162](https://arxiv.org/abs/2112.14162), [github.com/google-deepmind/formal-papers-2021/blob/44d59df0a](https://github.com/google-deepmind/formal-papers-2021/blob/44d59df0aa601f2129f6a1eab8d44caedfddbccc/arxiv/2112.14162/Papers/arxiv_2112_14162/TaylorLikeFormula.lean#L127-L205), [github.com/google-deepmind/formal-papers-2021/blob/44d59df0a](https://github.com/google-deepmind/formal-papers-2021/blob/44d59df0aa601f2129f6a1eab8d44caedfddbccc/arxiv/2112.14162/Papers/arxiv_2112_14162/QuadratureError.lean#L230-L248)  
*Related:* [proof-derived-light-budget](#proof-derived-light-budget)  
*Where:* [`mathdot/research/google-cluster-affine-lights`](https://github.com/kasherdata/Mathdot/tree/9c5a3d8c372e717ab842d4fd74413f7474743e39/mathdot/research/google-cluster-affine-lights), branch `review/google-cluster-affine-lights`, commit 9c5a3d8c37, 2026-12-29

<a id="google-skin-destination-epochs"></a>
**Destination-epoch localized skin evaluation.** Recompute skinned vertices only where a bone changed. 50 to 64 % skipped for local moves, nothing for whole-body animation.  
*From its notes:* Small 7 synthetic cohorts N1024, B48, F36, 32 updates each, 4 or8 influences, contiguous localized and random support, zero far bone IDs, patterns moving region/finger/all/stationary/sparse scattered. … Alternating destination buffer, stepped gaps, resource invalidation, morph revision changes full. … Large groups-dispatch proxy with lambda4: localized finger 5027 vs full28952 (82.6% lower), moving5595 (80.7%), random28388 (1.9% only), all equal.  
*Sources:* [arXiv 2308.14493](https://arxiv.org/abs/2308.14493), [github.com/google-deepmind/formal-papers-2023/blob/b88130070](https://github.com/google-deepmind/formal-papers-2023/blob/b88130070ffb844bc77a5c0ce553e87c8954dea7/arxiv/2308.14493/Papers/arxiv_2308_14493/Incremental.lean#L214-L239), [github.com/google-deepmind/formal-papers-2023/blob/b88130070](https://github.com/google-deepmind/formal-papers-2023/blob/b88130070ffb844bc77a5c0ce553e87c8954dea7/arxiv/2308.14493/Papers/arxiv_2308_14493/Witnesses.lean#L206-L234)  
*Where:* [`mathdot/research/google-skin-destination-epochs`](https://github.com/kasherdata/Mathdot/tree/881bd4da4f189a032771c56db4eb13c729a816c9/mathdot/research/google-skin-destination-epochs), branch `review/google-skin-destination-epochs`, commit 881bd4da4f, 2026-12-29

<a id="guarded-frame-interpolation"></a>
**Visibility-guarded affine frame interpolation (research HOLD).** In-between frames from a visibility pass: reuse shading only where the same surface is provably visible in both frames, shade the rest anew. Processor model only.  
*From its notes:* Synthetic CPU/V8 experiment, no engine/game edits, no GPU/elapsed-time tests, not general frame generation or arbitrary-video interpolation. … Accept the midpoint of the remaining bracket only when radius ≤1/255. … Overall accepted 295,279/491,520 (60.0747%); refused 196,241 (39.9253%). … Accepted max error .003899316 below 1/255 (.003921569), mean absolute error .000113444; zero observed bracket or target-ID violations, with 1e-10 comparison slack.  
*Sources:* [microsoft.com/en-us/research/publication/layered-depth-image](https://www.microsoft.com/en-us/research/publication/layered-depth-images/), [openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_](https://openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_Super_SloMo_High_CVPR_2018_paper.pdf), [jianghz.me/projects/superslomo/](https://jianghz.me/projects/superslomo/)  
*Related:* [planar-mirror-guarded-keyframe](reflections.md#planar-mirror-guarded-keyframe)  
*Where:* [`mathdot/research/guarded-frame-interpolation`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/guarded-frame-interpolation), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-frame-pregate"></a>
**Cached derivative / source pre-gate for visibility-guarded affine interpolation (research HOLD).** Cheap first test for that, from stored slopes, before any color is read. Processor model only.  
*From its notes:* This follow-up is a synthetic V8 CPU research artifact, not engine or GPU code, not general frame generation, and not an actual performance measurement. … error bound r = (Hxx α(1−α) + Hyy β(1−β))/2, … Strict loses 959 accepted tuning points vs the cached-both mask (0 gains), below the 99.8% requirement. … Chosen pre2 preserves the exact pixel-level accepted mask against cached-both (not just equal counts): 396,522 accept / 614,400 (64.5381%), 217,878 refuse (35.4619%).  
*Sources:* [microsoft.com/en-us/research/publication/layered-depth-image](https://www.microsoft.com/en-us/research/publication/layered-depth-images/), [openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_](https://openaccess.thecvf.com/content_cvpr_2018/papers_backup/Jiang_Super_SloMo_High_CVPR_2018_paper.pdf)  
*Where:* [`mathdot/research/guarded-frame-pregate`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/guarded-frame-pregate), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-projected-ellipsoid"></a>
**Guarded projected affine ellipsoid support (research only).** Tight screen area of an ellipsoid, 47 to 76 % of its box, for work limited to a region around particles or characters.  
*From its notes:* Potential opt-in CPU rectangle for explicitly authored, certified enclosing ellipsoids, e.g. particle screen-space work, volumetric proxy, or character-detail ROI (not arbitrary live mesh). … No claim of mathematical novelty or GPU performance. … Exploratory 32,000 profiles with 28,000 eligible. … Strong clipped box 77–116 ms, certified centered 93–97 ms, certified direct 86.6 ms (single separate timing), outward intervals 859–940 ms, uncertified roots faster (note host variability).  
*Sources:* [cgl.ethz.ch/Downloads/Publications/Papers/2006/Sig06/Sig06.p](https://cgl.ethz.ch/Downloads/Publications/Papers/2006/Sig06/Sig06.pdf#page=4), [jcgt.org/published/0002/02/05/paper.pdf](https://jcgt.org/published/0002/02/05/paper.pdf)  
*Where:* [`mathdot/research/guarded-projected-ellipsoid`](https://github.com/kasherdata/Mathdot/tree/65e452e4422070c2d3b83bfd4093c9bcd3d86e65/mathdot/research/guarded-projected-ellipsoid), branch `review/guarded-projected-ellipsoid`, commit 65e452e442, 2026-12-28

<a id="lanczos-coefficient-traversal"></a>
**Lanczos image filter traversal and coefficient reuse (research only, HOLD).** Image resizing: compute weights once per row and walk memory in order, with the same result.  
*From its notes:* The mathematical separability of the current image resampler makes two apparent optimizations possible: hoist the tap-weight sum (same per destination coordinate), and change the loop traversal to walk contiguous rows, keeping each pixel's tap order and division. … The experiment rejects both as general exact substitutions because ordinary fused compiler modes change represented outputs and measured time gains are not universal. … Do not disable vectorization or fusion globally.  
*Where:* [`mathdot/research/lanczos-coefficient-traversal`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/lanczos-coefficient-traversal), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="ordered-skin-transform-cache"></a>
**Ordered packed skin-transform cache (research only, HOLD GPU).** Reuse the mixed bone transform for neighboring vertices with equal weights. Sometimes slower.  
*From its notes:* Idea: reuse identical computed bone blend matrix inside an already compute-skinned mesh, not approximate or quantize skin weights, reorder bone influences, change animation, or re-skin every render pass. … Even zero slots appear in the LBS expression. … Ordinary LBS tuple cache is sometimes slower (4-slot repeated multiweight direct1.93ms vs tuple2.15ms; rigid2.40 vs2.48), and sometimes faster (8-slot repeated2.77 vs2.48); no universal CPU speedup even extremely repeated.  
*Sources:* [users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.html), [users.cs.utah.edu/~ladislav/dq/](https://users.cs.utah.edu/~ladislav/dq/), [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/RiggedSimple), [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CesiumMan) and 3 more in the notes  
*Related:* [frontier-exact-mesh-index](geometry.md#frontier-exact-mesh-index)  
*Where:* [`mathdot/research/ordered-skin-transform-cache`](https://github.com/kasherdata/Mathdot/tree/5b5a4b4d3c3db1ea718007e4f9c1cafe8bf0fd5a/mathdot/research/ordered-skin-transform-cache), branch `review/ordered-skin-transform-cache`, commit 5b5a4b4d3c, 2026-12-29

<a id="projective-motion-frame-reconstruction"></a>
**Projective motion frame reconstruction and certified specialist visibility/shading.** In-between frames: follow points on their exact curved path in perspective instead of a straight line. A cheap correction when the path is known.  
*From its notes:* F64 CPU synthetic images, no GPU, runtime changes or production defaults. … 4K one endpoint ~16.6 MB, two ~33.2 MB before scratch/alignment. … RMS luma [0,1]; perspective ~55.3% lower with exact chord vs screen-linear; occlusion ~42%; rotation true pose ~47%; known curved deformation ~66%. … Perspective ~12.6% and overlap ~20.3% lower error; wrong IDs respectively 5735-4479 and 9157-6457.  
*Sources:* [gpuopen.com/manuals/fidelityfx_sdk/techniques/frame-interpol](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/frame-interpolation/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resoluti](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/super-resolution-interpolation/), [gpuopen.com/news/gdc-2023-fidelityfx-sdk-fsr3/](https://gpuopen.com/news/gdc-2023-fidelityfx-sdk-fsr3/), [research.nvidia.com/labs/adlr/projects/dlss4/](https://research.nvidia.com/labs/adlr/projects/dlss4/) and 1 more in the notes  
*Where:* [`mathdot/research/projective-motion-frame-reconstruction`](https://github.com/kasherdata/Mathdot/tree/156ea1eff2c73df8823be78567cd595462039bf1/mathdot/research/projective-motion-frame-reconstruction), branch `review/projective-motion-frame-reconstruction`, commit 156ea1eff2, 2026-12-29

<a id="projective-ratio-gpu-fixture"></a>
**Projective ratio: isolated two-source integer-atomic hardware fixture.** Prepared graphics card test for the in-between frame idea. Not run.  
*From its notes:* HOLD production / isolated future PC correctness test. … Half rho relative error for normal finite rounding =2^-11, alpha error =0.00012213, multiplied by screen displacement. … 8 held-out seeds × 3 fractions × 96×64 = 147,456 pixels each family, 884,736 total. … Perspective RMS −10.25% overall and −20% foreground, occlusion −17.06% overall and −30.5% foreground, near parity with unquantized rho.  
*Related:* [native-compact-uncertain-lod](textures.md#native-compact-uncertain-lod), [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture), [vrs-authored-hardware-fixture](#vrs-authored-hardware-fixture)  
*Where:* [`mathdot/research/projective-ratio-gpu-fixture`](https://github.com/kasherdata/Mathdot/tree/d6af7407df711fdfcb33c715aeca6e31b2ce1c5c/mathdot/research/projective-ratio-gpu-fixture), branch `review/projective-ratio-gpu-fixture`, commit d6af7407df, 2026-12-30

<a id="proof-bone-factor-palette"></a>
**Per-pose bone-factor preparation (research only).** Volume-keeping skinning: do the costly bone math once per bone, not per vertex. More memory traffic; untimed.  
*From its notes:* The optional existing RD keep-volume path redoes an identical nonlinear bone factorization per positive vertex influence. … This study factors that work out to the immutable pose's bone palette, without changing the vertex traversal order, weights, antipodal orientation rule, or the existing quality model. … Partial buffer raw read+write traffic proxy increases 3.84MB→5.13MB and 19.2MB→25.63MB; full cache nearly doubles it. … No demonstrated cross-architecture break-even.  
*Sources:* [github.com/openai/math/tree/main/preprints/Euclidean-geometr](https://github.com/openai/math/tree/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026), [raw.githubusercontent.com/openai/math/main/preprints/Euclide](https://raw.githubusercontent.com/openai/math/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/protocol.tex), [raw.githubusercontent.com/openai/math/main/preprints/Euclide](https://raw.githubusercontent.com/openai/math/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/compressor.tex), [users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometri](https://users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometric.html)  
*Where:* [`mathdot/research/proof-bone-factor-palette`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-bone-factor-palette), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-derived-light-budget"></a>
**Conservative aggregate light-budget prototype (CPU only / HOLD).** Prove that a group of lamps is too weak to matter and skip it.  
*From its notes:* Familiar log-domain bound arithmetic; proof-specific scale parameters not transferred. … Candidate application: a conservative dyadic branch budget for positive light contributions. … Naive per-light cutoff independently demonstrated aggregate error. … Dyadic loses selection tightness against exact tree.  
*Sources:* [arXiv 2612.09198](https://arxiv.org/abs/2612.09198), [github.com/lsernau/grh-lean](https://github.com/lsernau/grh-lean), [raw.githubusercontent.com/lsernau/grh-lean/main/grh/GUIDE.md](https://raw.githubusercontent.com/lsernau/grh-lean/main/grh/GUIDE.md), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Reduction/Data/Magnitudes.lean) and 2 more in the notes  
*Related:* [google-cluster-affine-lights](#google-cluster-affine-lights)  
*Where:* [`mathdot/research/proof-derived-light-budget`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-derived-light-budget), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-dynamic-landmark-envelope"></a>
**Joint proof-lane dynamic landmark envelope repair and exact pruning — RESEARCH/HOLD.** Path search estimates that stay right after the map changes.  
*From its notes:* Joint follow-up between the OpenAI proof inventory lane proof-landmark-envelope-pruning and the Alpöge/Claude dependency inventory lane proof-versioned-landmark-potentials. … Static block pair bound M_ij(B)=max_{v in B}(p_i(v)−p_j(v)). … Query delta compared to repaired full reduces read+build proxy32.6% with exact same searches, but loses against interval-only overall, rebuilt-pair in query regime, repaired fixed4, and especially fresh best4 on this fixture.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Topology/MetricSpace/Pseudo/Defs.lean#L193-L225), [microsoft.com/en-us/research/wp-content/uploads/2005/01/soda](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf)  
*Related:* [proof-versioned-landmark-potentials](#proof-versioned-landmark-potentials), [proof-landmark-envelope-pruning](#proof-landmark-envelope-pruning)  
*Where:* [`mathdot/research/proof-dynamic-landmark-envelope`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-dynamic-landmark-envelope), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-landmark-envelope-pruning"></a>
**Exact block dominance pruning of directed graph landmark potentials (proof transfer VIII).** Path search: skip landmarks that can't win in a whole block.  
*From its notes:* Aggregate full ALT compared Manhattan node expansions 284643→51868; prior established ALT benefit not attributed to new pruning. … Heldout random/rooms/serpentine/open pair worse proxy than fixed4, mixed slightly worse, simple open Manhattan wins. … Setup pair extrema ~440k–590k comparisons per grid plus 16 Dijkstra full scans, interval setup O(VP), pair setup O(VP²), pair table BP²4 =36,864 bytes vs full potential array NP4=147,456 bytes at this grid; scaling memory important.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=75](https://4unitmaths.com/erh-openai.pdf#page=75), [microsoft.com/en-us/research/wp-content/uploads/2005/01/soda](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf)  
*Related:* [proof-dynamic-landmark-envelope](#proof-dynamic-landmark-envelope)  
*Where:* [`mathdot/research/proof-landmark-envelope-pruning`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-landmark-envelope-pruning), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-temporal-projection-threshold"></a>
**Temporal certified projected-area threshold reuse (joint with prior normal-tree research).** Reuse the decision whether an object is big enough on screen while it provably can't change.  
*From its notes:* It does not supply finite projected-area threshold certificates or prove bounding boxes optimal for all render directions. … Convex support/polar geometry is conceptual inspiration. … sphere slow 9.50% (541/600 admitted; global 0), zoom 2.57% (586/600; global 493), cuts 9.66%; medium/fast tight threshold 80.8/81.8%, random 99.9% with bypass. … flattened fast 7.18% (568/600 vs global331), zoom 3.05%, cuts2.67%; slow global already admits599/600, no substantial benefit.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-symmetric-Mah](https://github.com/openai/math/blob/main/preprints/The-symmetric-Mahler-conjecture-and-its-equality-cases-September-22-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Planar-Graph-Metr](https://github.com/openai/math/blob/main/preprints/Planar-Graph-Metrics-Embed-into-L1-with-Constant-Distortion-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Counterexamples-t](https://github.com/openai/math/blob/main/preprints/Counterexamples-to-the-duality-conjecture-for-metric-entropy-September-24-2026/main.pdf), [github.com/openai/math/blob/main/lean/docs/127.md](https://github.com/openai/math/blob/main/lean/docs/127.md) and 1 more in the notes  
*Where:* [`mathdot/research/proof-temporal-projection-threshold`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-temporal-projection-threshold), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-versioned-landmark-potentials"></a>
**Versioned feasible landmark potentials after map edits — RESEARCH/HOLD.** Correct path search estimates after map edits by versions.  
*From its notes:* Actual default estimate is Euclidean distance times lowest point weight; arc cost is distance times destination weight, lines347,386,400,416–444. … Closed nodes are not reopened, so consistency matters, not just plausible heuristic size. … Transfer standard difference-of-distance lower bounds; no GRH consequence or assertion of direct use by main proof. … 8×784×4=25,088 bytes for original int32 fields, extra working copies for local/fresh.  
*Sources:* [microsoft.com/en-us/research/wp-content/uploads/2005/01/soda](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Topology/MetricSpace/Pseudo/Defs.lean)  
*Related:* [proof-dynamic-landmark-envelope](#proof-dynamic-landmark-envelope)  
*Where:* [`mathdot/research/proof-versioned-landmark-potentials`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-versioned-landmark-potentials), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="sparse-room-portal-quotient"></a>
**Sparse room portal quotient — exact integer graph research (HOLD).** Path search over rooms joined by few doors, exact on a small graph of doors.  
*From its notes:* Source transfer: Anthropic mathematics corpus register identifies Alman and Vassilevska Williams, Truly Subquadratic 3SUM and Truly Subcubic APSP via Triangles in Sparse Lopsided Graphs, §1 and §3.4 (the sparse lopsided thin-product reduction). … Sparse bottleneck dimensions motivated this engineering test; we do not implement or claim their algebraic exponent. … Single-door selected work 81.4% lower than ALT; two-door 28.5% lower but loses 170/434 queries.  
*Sources:* [arXiv 2610.06783](https://arxiv.org/abs/2610.06783), [arXiv 1404.0977](https://arxiv.org/abs/1404.0977)  
*Where:* [`mathdot/research/sparse-room-portal-quotient`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/sparse-room-portal-quotient), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="sss-positive-kernel-aggregation"></a>
**Exact positive-kernel aggregation for small-support separable subsurface scattering.** Skin blur: samples that fall into the same pixel need one read.  
*From its notes:* For support≤K (e.g.4) lazy fetch integer endpoints, reconstruct each original alpha, accumulate positive weights w(1−frac) and wfrac into original texel, preserve prefix. … Otherwise execute original native texture sample. … 80,475 phase-margin certified, zero prefix mismatch/error-bound violations, max linear .003512 with source F32 model; final half writes differed973 (~1.2%, max .015625 HDR quantization). … Low smooth 49.6–63.4% lane reduction and .631–.724× wave proxy.  
*Sources:* [iryoku.com/separable-sss/](https://www.iryoku.com/separable-sss/), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/IntegratedBernstein.lean), [docs.vulkan.org/spec/latest/chapters/textures.html](https://docs.vulkan.org/spec/latest/chapters/textures.html)  
*Related:* [gln-nearest-pcf-pushforward](shadows.md#gln-nearest-pcf-pushforward), [proof-bose-periodic-spectral-diffusion](math.md#proof-bose-periodic-spectral-diffusion)  
*Where:* [`mathdot/research/sss-positive-kernel-aggregation`](https://github.com/kasherdata/Mathdot/tree/5dceb351efaad7e30c38d59a505709d5672dbb32/mathdot/research/sss-positive-kernel-aggregation), branch `review/grumbus-sss-positive-kernel-aggregation`, commit 5dceb351ef, 2026-12-29

<a id="vrs-authored-safe-map"></a>
**VRS: author-certified flat shading rate map (HOLD broadly).** Coarser shading only where the author's limits prove that it can't show. Fails with moving lamps unless they are listed.  
*From its notes:* Distinct from prior dual-budget allocation and RGB/chroma/history contrast guard; the goal is to avoid the expensive previous-screen color sampling in explicitly authored low-frequency materials, not predict current-frame detail from history. … D3D12 Tier2 primary hardware specification supports 8 or16 tiles, required rates 1×1,1×2,2×1,2×2, additional optional 2×4,4×2,4×4 single sample (MSAA restrictions). … 8×8 tile and per-draw comparator (representative first):  
*Sources:* [microsoft.github.io/DirectX-Specs/d3d/VariableRateShading](https://microsoft.github.io/DirectX-Specs/d3d/VariableRateShading)  
*Related:* [vrs-authored-hardware-fixture](#vrs-authored-hardware-fixture)  
*Where:* [`mathdot/research/vrs-authored-safe-map`](https://github.com/kasherdata/Mathdot/tree/2fc07cfd132e51ed4ee7bec05247be3d376343b0/mathdot/research/vrs-authored-safe-map), branch `review/grumbus-vrs-authored-safe-map`, commit 2fc07cfd13, 2026-12-30

<a id="vrs-breakpoint-challenge"></a>
**VRS dual budget: breakpoint/histogram challenger.** Second check of the budget method below.  
*From its notes:* No PC, main, renderer edits or hardware speed result. … As λ increases from zero, traverse hull backwards (toward lower costs), positive transition price b=(E_lower−E_higher)/(C_higher−C_lower), integer savings s=C_higher−C_lower. … All methods same protected mask and prior. … Robust dual at 60% improves over global contrast, but strong direct loss cap almost ties; at 75% both simpler baselines can beat it on current image because conservative neighboring objective ≠ current error.  
*Related:* [frontier-rendering-labs](tools.md#frontier-rendering-labs)  
*Where:* [`mathdot/research/vrs-breakpoint-challenge`](https://github.com/kasherdata/Mathdot/tree/4ea0e6d2e9bfb911b4a72440f4845224b125239f/mathdot/research/vrs-breakpoint-challenge), branch `review/grumbus-vrs-breakpoint-challenge`, commit 4ea0e6d2e9, 2026-12-29

<a id="vrs-dual-budget-allocation"></a>
**GPU-budget VRS: discrete dual-price allocation with a surrogate optimality certificate.** Coarse and fine shading tiles chosen for a fixed budget, with a proof how near to the best.  
*From its notes:* Public engine/literature: AMD FidelityFX Variable Shading uses prior luminance and motion vectors; … Static 55%: modeled current MSE .004116→.003500 (15.0% lower), 70% .0003175→.0002521 (20.6% lower), 85% .00001413→.00001309 (7.4% lower). … Small motion 55% .003646→.003172 (13.0%), 70% .0002873→.0002273 (20.9%), 85% .00001031→.00000915 (11.2%). … Newly appearing fine detail 55% .004107→.003766 (8.3%), 70% .0005038→.0004423 (12.2%);  
*Sources:* [gpuopen.com/fidelityfx-variable-shading/](https://gpuopen.com/fidelityfx-variable-shading/), [cst.cam.ac.uk/research/rainbow/projects/alsarr/](https://www.cst.cam.ac.uk/research/rainbow/projects/alsarr/)  
*Related:* [directional-detail-budget-sampling](antialiasing.md#directional-detail-budget-sampling)  
*Where:* [`mathdot/research/vrs-dual-budget-allocation`](https://github.com/kasherdata/Mathdot/tree/4ea0e6d2e9bfb911b4a72440f4845224b125239f/mathdot/research/vrs-dual-budget-allocation), branch `review/grumbus-vrs-breakpoint-challenge`, commit 4ea0e6d2e9, 2026-12-29

<a id="vrs-rgb-history-guards"></a>
**Adaptive VRS: RGB-aware quality and conservative history guards.** Coarser shading should look at color, not only brightness, and be careful with old frames.  
*From its notes:* servers/rendering/renderer_rd/shaders/effects/vrs_adaptive.glsl sha #: staggered full refresh every 8 frames, per-axis 3×3 neighbor-tile maximum, rate exponents 0/1/2 by contrast.5 and 1.12 vs threshold, min with other axis+1. … Choose 2x1 or1x2 lower-axis; choose2x2 if hypot(axis scores)=threshold (heuristic, not strict bound). … Aggressive ~65% tier native threshold .19379 (within .2), inv .65117, RMSE .06932, max .50980, .05 fraction .08411; cap2 inv .64922/RMSE .07078.  
*Sources:* [gpuopen.com/fidelityfx-variable-shading/](https://gpuopen.com/fidelityfx-variable-shading/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/variable-shadi](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/variable-shading/), [nvidia.com/en-gb/geforce/news/nvidia-adaptive-shading-a-deep](https://www.nvidia.com/en-gb/geforce/news/nvidia-adaptive-shading-a-deep-dive/), [cst.cam.ac.uk/research/rainbow/projects/alsarr/](https://www.cst.cam.ac.uk/research/rainbow/projects/alsarr/)  
*Related:* [vrs-authored-hardware-fixture](#vrs-authored-hardware-fixture)  
*Where:* [`mathdot/research/vrs-rgb-history-guards`](https://github.com/kasherdata/Mathdot/tree/74ae54e02340d101f5fbc3339d7be698617dc725/mathdot/research/vrs-rgb-history-guards), branch `review/vrs-rgb-history-guards`, commit 74ae54e023, 2026-12-29

### Right but tiny (1)

<a id="direct-ggx-invariant-hoist"></a>
**Standard direct-light GGX invariant precomputation.** Compute parts of the highlight once instead of per lamp. Same picture; compilers may do it already.  
*From its notes:* Review-only per-frame candidate, actual renderer/GPU benefit HOLD. … Not a new BRDF or approximation; existing direct-light arithmetic unchanged, only placement. … Do not substitute already-computed environmental NdotV (clamp upper1 vs direct max lower only) or environment f90 (50f0.g vs direct RGB dot). … Maximum relative nontrivial output difference ~1.07e−6 (absolute up to .171875 in very large specular contribution, not display-color error).  
*Sources:* [github.com/google/filament/blob/main/docs/Filament.md.html](https://github.com/google/filament/blob/main/docs/Filament.md.html), [github.com/KhronosGroup/SPIRV-Tools/blob/main/include/spirv-](https://github.com/KhronosGroup/SPIRV-Tools/blob/main/include/spirv-tools/optimizer.hpp)  
*Where:* [`mathdot/research/direct-ggx-invariant-hoist`](https://github.com/kasherdata/Mathdot/tree/970f046cfed8c33c1d9ca583ddd9799268e331cb/mathdot/research/direct-ggx-invariant-hoist), branch `review/direct-ggx-invariant-hoist`, commit 970f046cfe, 2026-12-29

### Record (1)

<a id="efficiency-memory-portfolio"></a>
**Efficiency and memory portfolio — evidence-ranked, no additive forecast.** Dots' ranked list of speed and memory ideas, with a warning not to add up their percentages.  
*From its notes:* This file inventories existing work, not a new algorithm or device test. … At a generic 6.25ms frame, +20% FPS needs 16.67% less end-to-end frame time (1.04ms); +30% FPS needs 23.08% less (1.44ms). … A 20–30% time reduction would instead be +25–42.86% FPS if entirely GPU limited. … A 30% smaller texture is not a 30% smaller game or 30% faster frame.  
*Related:* [cross-lane-synthesis](math.md#cross-lane-synthesis), [visible-quality-routing](tools.md#visible-quality-routing), [graphics-gpu-budget-handoff](tools.md#graphics-gpu-budget-handoff)  
*Where:* [`mathdot/research/efficiency-memory-portfolio`](https://github.com/kasherdata/Mathdot/tree/50c0270432f63bcb0911d39c5b9be97a1dca8416/mathdot/research/efficiency-memory-portfolio), branch `review/grumbus-efficiency-memory-portfolio`, commit 50c0270432, 2026-12-30

### Failed (2)

<a id="openai-stable-block-sort-lift"></a>
**Four-pass local block sorting — finite source transfer, HOLD.** Sort in four passes: would move more data than Godot's sorting.  
*From its notes:* No proof execution or claim of verifying headline tensor theorem. … Ordinary columnsort-style method, not invented sorting. … Stable merge path parallel baseline 1+q passes, 2N each (excluding boundary search overhead); radix 4×8bit passes for 32bit,8 for64bit plus histograms/scans, lower bound 2N per pass (actual more overhead). … At b512 k16 ideal traffic 65,536 record transfers vs merge81,920 (20% less) and native bitonic upper245,760;  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/exact.tex#L37-L83)  
*Where:* [`mathdot/research/openai-stable-block-sort-lift`](https://github.com/kasherdata/Mathdot/tree/d35cb4fcf12e2e36226f74acc3310327c70759f4/mathdot/research/openai-stable-block-sort-lift), branch `review/openai-stable-block-sort-lift`, commit d35cb4fcf1, 2026-12-30

<a id="proof-aabb-plane-extrema"></a>
**AABB-plane extremal evaluation: real source audit + cloud-native negative benchmark.** Choose box corners by sign: not faster in real code.  
*From its notes:* Independent elementary candidate: choose extremal corner for each coordinate according to normal sign and endpoint order; evaluate distances with original distance_to (normal.dot(p)-d) and same operation order. … If both extrema finite, all other corners lie between, since IEEE rounded multiplication by fixed finite sign and rounded addition/subtraction in same association are monotone. … Code sizes O3 legacy false/early/product 426/376/247 bytes, O2 266/269/247.  
*Sources:* [github.com/openai/math/blob/main/preprints/A-nine-dimensiona](https://github.com/openai/math/blob/main/preprints/A-nine-dimensional-counterexample-to-Borsuks-covering-assertion-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/The-affine-Bernst](https://github.com/openai/math/blob/main/preprints/The-affine-Bernstein-theorem-in-dimensions-three-through-nine-September-24-2026/main.pdf), [github.com/openai/math/blob/main/preprints/Tangent-flow-uniq](https://github.com/openai/math/blob/main/preprints/Tangent-flow-uniqueness-2026-09-24/paper.pdf), [github.com/openai/math/blob/main/preprints/Bi-Lipschitz-Coor](https://github.com/openai/math/blob/main/preprints/Bi-Lipschitz-Coordinates-at-Regular-Points-of-Noncollapsed-RCD-Spaces-September-25-2026/paper.pdf) and 3 more in the notes  
*Related:* [frontier-rendering-labs/character-focus-placement-fast](#frontier-rendering-labs-character-focus-placement-fast)  
*Where:* [`mathdot/research/proof-aabb-plane-extrema`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-aabb-plane-extrema), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

## Only for Godot

### Built (9)

<a id="c-adaptive-shading"></a>
**Shading rates on Direct3D 12.** Variable rate shading did nothing on Direct3D 12 because of three driver-layer faults; all fixed. On a Radeon RX 9060 XT it now saves about as much as on Vulkan.  
*From its notes:* Viewport.vrs_mode had no effect on Direct3D 12, neither with a texture nor adaptive. … Three faults in the driver, all corrected: … The Direct3D 12 column for now was repeated on a quiet PC, with the same result within 0.002 ms. … Making the rates costs about 0.13 ms at this size.  
*Where:* [`mathdot/checks/adaptive-shading`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/adaptive-shading), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="c-applied-research-1"></a>
**Applied research, batch 1.** Eleven engine switches from this research: skip SSIL samples without effect, skip unused sun shadow reads, narrow shadow blend, correct sheared objects and more. All off gives pixel-equal pictures in 12 scenes. Two paid off when timed and are on by default.  
*From its notes:* Eleven changes from the research, built into the Forward+ renderer. … Each has its own setting under rendering/. … Worth switching on: soft_sun_shadow_blend 0.1 for a sun with a light size. … A speedup becomes the default only if it gains somewhere and loses nowhere.  
*Related:* [smaa-corner-endpoint-reads](#smaa-corner-endpoint-reads)  
*Where:* [`mathdot/checks/applied-research-1`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/applied-research-1), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="decal-zero-weight-companion-samples"></a>
**Clustered decals: skip exactly zero-weight companion texture samples.** Skip a decal's normal and roughness reads where its alpha is exactly zero. Same picture.  
*From its notes:* This preserves ordered decal compositing and actual texture masks. … Not a threshold or opacity approximation. … Synthetic 128×128 authored alpha fields and box-footprint proxy (sizes 1,4,16 via mip proxy0,2,4); … 8×4 contiguous blocks estimate coherent subgroup-like skip, no actual GPU wave mapping.  
*Sources:* [docs.godotengine.org/en/stable/tutorials/3d/using_decals.htm](https://docs.godotengine.org/en/stable/tutorials/3d/using_decals.html), [docs.godotengine.org/en/latest/classes/class_decal.html](https://docs.godotengine.org/en/latest/classes/class_decal.html), [docs.vulkan.org/glsl/latest/chapters/builtinfunctions.html](https://docs.vulkan.org/glsl/latest/chapters/builtinfunctions.html)  
*Related:* [decal-normal-overlay-semantics](materials.md#decal-normal-overlay-semantics), [directional-pcf-zero-weight-pruning](shadows.md#directional-pcf-zero-weight-pruning)  
*Where:* [`mathdot/research/decal-zero-weight-companion-samples`](https://github.com/kasherdata/Mathdot/tree/e186f5c8ce1a47e2dc7b5a1bde350c14adcbf325/mathdot/research/decal-zero-weight-companion-samples), branch `review/decal-zero-weight-companion-samples`, commit e186f5c8ce, 2026-12-29

<a id="local-light-zero-contribution"></a>
**GPU-focused local-light zero-contribution specialist.** Skip lamp shadow reads on surfaces facing away: 46 to 52 % of pairs in the model. Built as skip_lamps_facing_away (off).  
*From its notes:* For admitted shader variants, avoid map sampling and other expensive light processing when the actual shared native NdotL used by final light_compute is nonpositive (or verified −roughness condition for diff wrap/Toon with appropriate specular mode). … Coherent textured walls with random surrounding lights: skips ~46–52% of shadow-eligible pairs / 47–50% of modeled taps, ~41–47% of active groups entirely skip eligible lights. … Negative timing/control likely, do not generalize.  
*Where:* [`mathdot/research/local-light-zero-contribution`](https://github.com/kasherdata/Mathdot/tree/5b2d121196548ed47fdfad6d08f251b3d4fe8c69/mathdot/research/local-light-zero-contribution), branch `review/grumbus-budgeted-pcf`, commit 5b2d121196, 2026-12-29

<a id="native-static-bone-bounds"></a>
**Native static skeletal bounds factoring — review-only, UNRUN.** Optional: keep the unmoving part of the bounds of animated characters (rd_static_bone_bounds, off). Exact; no steady whole-frame gain in a later check.  
*From its notes:* Narrow extension of the F32 parity/cost witness, base 0e7158da engine source. … Startup setting rendering/mathdot/rd_static_bone_bounds defaults false. … Cache memory 24 bytes per bone in single precision, 48 in double, up to 96/192 KiB per surface plus vector allocator overhead, default-off empty vector field does add object footprint. … For exact underlying native parity compile tests=yes, run --verbose.  
*Related:* [skinned-bounds-factor-cache](#skinned-bounds-factor-cache), [native-static-bone-bounds-performance](#native-static-bone-bounds-performance)  
*Where:* [`mathdot/research/native-static-bone-bounds`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-static-bone-bounds), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="sscs-exact-lit-range"></a>
**Screen-space contact shadow exact fully-lit scan rejection (research HOLD).** Contact shadows: skip groups of pixels that are provably lit. Same picture; needs contact shadows on. Built as skip_lit_contact_shadow_groups (off).  
*From its notes:* Goal: reduce GPU shared-memory scan and arithmetic cost without changing rendered shadows. … Fresh main #; source unchanged from prior review. … For short/long same thickness planar whole-wave skip97.92%/93.75% respectively. … Hard-black full-wave skip0% in representative scenarios.  
*Sources:* [gpuopen.com/learn/rdna-performance-guide/](https://gpuopen.com/learn/rdna-performance-guide/)  
*Where:* [`mathdot/research/sscs-exact-lit-range`](https://github.com/kasherdata/Mathdot/tree/6e9c2fa766409485666e6378339f3bbd6d920100/mathdot/research/sscs-exact-lit-range), branch `review/sscs-exact-lit-range`, commit 6e9c2fa766, 2026-12-29

<a id="ssil-exact-zero-tap-work"></a>
**Exact-zero SSIL tap rejection — equal-contribution GPU work hypothesis.** Screen-space bounced light: skip color reads that add nothing. One of the optional speed switches; same picture.  
*From its notes:* For valid finite nonnegative history colors, valid normal/depth/projection and finite weights, the color contribution is exactly zero whenever obscurance==0 or weight==0. … Default normal rejection=1 allows exact zero by design. … Normal-rejection=.5/0 skip only by zero obscurance/weight: 84.05% color skip and 53.0% all-color-skip tile proxy. … Quality0 and quality1 default each suggest about 95.2% and 94.5% color skip, 71.4% and 69.6% fully skipped tile proxy.  
*Related:* [volumetric-fog-tiled-filter](#volumetric-fog-tiled-filter)  
*Where:* [`mathdot/research/ssil-exact-zero-tap-work`](https://github.com/kasherdata/Mathdot/tree/9063833af5b67f374469ef45326ccf415ca6763d/mathdot/research/ssil-exact-zero-tap-work), branch `review/ssil-exact-zero-tap-work`, commit 9063833af5, 2026-12-29

<a id="standard-fog-max-exponential"></a>
**Standard distance + height fog: one exponential rather than two.** Distance and height fog with one exponential instead of two. Same picture. Built as single_exponent_fog (off).  
*From its notes:* Review-only per-fragment optimization; native GPU parity/performance HOLD. … Not volumetric fog, not new atmospheric physics. … Let d=min(0,-length(vertex)density), h=min(0,((inverse_viewvec4(vertex,1)).y−height)height_density), exactly source represented arguments. … Optional proof under validated device-specific positive relative error bound ε1 for actual same arithmetic path, a=min(d,h), b=max(d,h): E(a)≤E(b) if exp(a)(1+ε)≤exp(b)(1−ε), i.e. b−a≥log((1+ε)/(1−ε)).  
*Sources:* [docs.godotengine.org/en/4.8/classes/class_environment.html](https://docs.godotengine.org/en/4.8/classes/class_environment.html), [docs.godotengine.org/en/stable/tutorials/3d/environment_and_](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html), [registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.pdf](https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.pdf), [registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html)  
*Where:* [`mathdot/research/standard-fog-max-exponential`](https://github.com/kasherdata/Mathdot/tree/af8e205653994d47407b7c1d1819feb043320014/mathdot/research/standard-fog-max-exponential), branch `review/standard-fog-max-exponential`, commit af8e205653, 2026-12-29

<a id="volumetric-fog-tiled-filter"></a>
**Exact tiled volumetric-fog Gaussian filter.** Fog blur that shares its reads within a tile. Same picture; one of the optional speed switches.  
*From its notes:* L1134 and L1171–1226 dispatch density calculation, copy history before filter, two optional filter passes (axes 0 then 1), ping-pong final density back into original and integrate the result into persistent fog_map. … Fused alternative loads a 14×14 raw halo and computes horizontal output for 8×14 (112) cells, then vertical output for 8×8. … Without this the method is not equivalent. … Additional transient RGBA16F at 160×96×64 costs 7.5 MiB, potentially reducing benefit.  
*Sources:* [gpuopen.com/manuals/fidelityfx_sdk/techniques/blur/](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/blur/), [gpuopen.com/learn/occupancy-explained/](https://gpuopen.com/learn/occupancy-explained/)  
*Related:* [ssil-exact-zero-tap-work](#ssil-exact-zero-tap-work)  
*Where:* [`mathdot/research/volumetric-fog-tiled-filter`](https://github.com/kasherdata/Mathdot/tree/d1521ff5969eabd6700eaf4d7396e31fb1ce0707/mathdot/research/volumetric-fog-tiled-filter), branch `review/volumetric-fog-tiled-filter`, commit d1521ff596, 2026-12-29

### Ran on a graphics card (12)

<a id="frontier-rendering-labs-character-focus-adaptive-pressure"></a>
**Character Focus: calibrated actual-GPU pressure.** Its first load test on the Radeon gave no clear answer: the load was too small.  
*From its notes:* Prior actual Radeon runs (reported by benchmark operator): all three passed, 2x/base procedural RMSE .113625, normal .381295, motion .176883→.020119, root composite exact; but all cost proxies 1 ms and all modes had zero deadline misses, so this did not establish actual adaptive pressure behavior. … Calibration starts with 2 iterations, uses fixed coarse ladder and ≤5 integer bisections, refuses over 45ms sum GPU or 750ms post-draw elapsed (after four startup frames).  
*Related:* [frontier-rendering-labs/character-focus-adaptive-pressure-large](#frontier-rendering-labs-character-focus-adaptive-pressure-large), [frontier-rendering-labs/character-focus-render-load-adapter](#frontier-rendering-labs-character-focus-render-load-adapter)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-adaptive-pressure`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-adaptive-pressure), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-adaptive-pressure-large"></a>
**Character Focus: second bounded pressure attempt (larger viewport).** Second, larger load test for it.  
*From its notes:* Prior actual Radeon runs (reported by benchmark operator): all three passed, 2x/base procedural RMSE .113625, normal .381295, motion .176883→.020119, root composite exact; but all cost proxies 1 ms and all modes had zero deadline misses, so this did not establish actual adaptive pressure behavior. … Locked calibration: low background steps=2; choose measured portrait workload with 1x sum ≤9.5ms, 2x ≤12.5ms, ≥3ms total difference and ≥2.5ms portrait difference.  
*Related:* [frontier-rendering-labs/character-focus-adaptive-pressure](#frontier-rendering-labs-character-focus-adaptive-pressure), [frontier-rendering-labs/character-focus-render-load-adapter](#frontier-rendering-labs-character-focus-render-load-adapter)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-adaptive-pressure-large`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-adaptive-pressure-large), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-alpha-crop-guard"></a>
**Native binary hair cutout and narrow typed guard.** The same for cutout hair, with a strict guard at the edges.  
*From its notes:* Preregistered review-only sibling to the passed opaque perspective crop. … All earlier failures and passes stand separately. … Independent specialist fixture uses spatially bounded native 4× only for conservative projected authored hair-card support and retains baseline elsewhere, not a retuning of these failed 2× results. … Require containment in fixed 128×96 ROI and native 4× dimensions ≤256×192, area ≤49,152 pixels, the prior native 2× crop extent/budget, or refuse.  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-alpha-crop-guard`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-alpha-crop-guard), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-gpu-acceptance"></a>
**Character Focus: bounded actual-GPU acceptance.** Picture test on a Radeon passed: fine pattern error falls to 11 %, normal detail to 38 %, flicker from .177 to .020.  
*From its notes:* This sibling adds an automated fixture without changing the engine or original demo. … Fixed 256×192 output, 1× and 2× native bilinear 3D scaling; static same-camera reference rendered at actual 1024×768, native 1× (not unsupported 4× scaling). … 2× procedural linear screenshot RMSE ≤85% of 1×, normal-map error ≤110% of baseline; procedural phase-to-phase residual versus reference also emitted (diagnostic, not a hard gate). … No threshold tuning to convert failure into success.  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-gpu-acceptance`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-gpu-acceptance), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-gpu-composite"></a>
**GPU-resident specialist compositing prototype.** Pasting without going through the processor; exact outside the crop.  
*From its notes:* Existing mipmapped and custom world-shader exclusions remain. … Full native 256×192 3D SubViewport and conservative projected local native4× crop textures are sampled directly by a CanvasItem ShaderMaterial in a third 256×192 2D SubViewport. … Candidate local native extent/area remains =256×192/49152 pixels, plus one 256×192 output canvas pass. … B full1×+bounded local4×+GPU canvas composite, 24 settled / 24 measured frames, cap30, final static scene only.  
*Related:* [frontier-rendering-labs/character-focus-revision-seal](#frontier-rendering-labs-character-focus-revision-seal), [frontier-rendering-labs/character-focus-placement-fast](#frontier-rendering-labs-character-focus-placement-fast)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-gpu-composite`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-gpu-composite), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-perspective-crop-heldout"></a>
**Perspective shared-world local crop: distinct held-out native test.** Test with a perspective camera, planned before the run.  
*From its notes:* Preregistered research only; production HOLD. … Earlier two orthographic tests failed their original saturated-average class gate; independent orthographic heldout passed with ROI .299555 and zero unanimous control errors. … Also require native 1× crop-vs-full-image registration RMSE ≤.01 all phases. … Native fixed 256×192 baseline, local 128×96 crop rendered natively at 2× axis, full native 1024×768 test-only reference.  
*Related:* [frontier-rendering-labs/character-focus-world-crop-heldout](#frontier-rendering-labs-character-focus-world-crop-heldout), [frontier-rendering-labs/character-focus-placement-fast](#frontier-rendering-labs-character-focus-placement-fast)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-perspective-crop-heldout`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-perspective-crop-heldout), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-revision-seal"></a>
**Character focus revision seal.** Safety wrapper; pasting costs about .013 ms, all of it .087 ms in the small test.  
*From its notes:* Previous GPU composite test actual Radeon PASS all eight phases plus one-draw motion, one RGB code max interior, byte-exact exterior; native canvas pass .013ms, enabled sum GPU proxy .087ms vs bypass .035/.049ms. … Remaining static per-frame full manifest/property guard median 3809µs p95 5583µs. … Full camera, exact local frustum, bounded pixel area, 4× display-linear GPU box average, no-mip binary authored alpha-cutout recipe unchanged. … Explicit unowned create call must refuse.  
*Related:* [frontier-rendering-labs/character-focus-gpu-composite](#frontier-rendering-labs-character-focus-gpu-composite)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-revision-seal`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-revision-seal), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-rid-only"></a>
**RenderingServer-only isolated synthetic viewport/composite smoke.** Smallest version with the low-level server only: 99 % less local error, exact outside.  
*From its notes:* The root SceneTree/window already exists as fixture runner only. … Actual GPU canvas shader samples integer baseline/crop texels, 4×4 local average in display-linear sRGB decode/encode, exterior baseline texel untouched. … Compare actual output to full native4× reference: aggregate ≥15% local ROI error reduction, at least 31 unanimous red/green/magenta samples each, 61 mixed per phase; zero unanimous class errors, mixed color-edge RMSE nonregression.  
*Related:* [native-material-mcp-fixture](tools.md#native-material-mcp-fixture), [native-terrain-mcp-fixture](tools.md#native-terrain-mcp-fixture)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-rid-only`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-rid-only), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-world-crop"></a>
**Character Focus: opaque shared-world crop correctness experiment.** First shared-world test failed its own color rule at saturated edges.  
*From its notes:* The 256×192 orthographic baseline is rendered at native 1×. … Explicit native 256×192 crop texture = 2× per local axis. … Compare to a 4×4 linearized average of the 4× full screenshot. … Report candidate and baseline disagreements in both groups, candidate failures whose 3×3 reference neighborhood is unanimous, raw 2× subpixel qualification counts (zero/mixed/all), histogram and raw linear RGB examples including the four native local samples and sixteen full-reference samples.  
*Related:* [frontier-rendering-labs/character-focus-world-crop-heldout](#frontier-rendering-labs-character-focus-world-crop-heldout)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-world-crop`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-world-crop), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-world-crop-heldout"></a>
**Independent held-out shared-world opaque crop test.** Independent repeat of that test with a corrected rule.  
*From its notes:* Prior ../character-focus-world-crop/test.gd and diagnose.gd both failed their original saturated-average color gate; retain those failures unchanged. … Candidate is still baseline full native 1× plus local 128×96 crop rendered at 2× through the same World3D and orthographic registered camera. … Report their actual display-linear RGB error relative to 4× reference and require aggregate RMSE nonregression against 1×. … Keep original ≥15% aggregate ROI RMSE reduction (ratio ≤.85).  
*Related:* [frontier-rendering-labs/character-focus-world-crop](#frontier-rendering-labs-character-focus-world-crop), [frontier-rendering-labs/character-focus-perspective-crop-heldout](#frontier-rendering-labs-character-focus-perspective-crop-heldout)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-world-crop-heldout`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-world-crop-heldout), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-static-bone-bounds-performance"></a>
**Native static skeletal bounds: uninstrumented performance fixture — UNRUN.** Speed test for that with 96 characters of 64 bones.  
*From its notes:* Only test assets added, no engine/timing instrumentation. … Parent engine review # (exact uninstrumented FP guard). … Resource readback samples are approximate metadata coverage; upper cache payload is authored live surface bone records 24 bytes single precision (48 double); actual memory monitor MEMORY_STATIC may be unavailable (0), and it is allocator-wide rather than precise per-surface memory. … Don't hide negative workloads or failed arms.  
*Related:* [native-static-bone-bounds](#native-static-bone-bounds), [skinned-bounds-factor-cache](#skinned-bounds-factor-cache)  
*Where:* [`mathdot/research/native-static-bone-bounds-performance`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-static-bone-bounds-performance), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="quality-frame-budget-receipts"></a>
**Quality versus frame budget: actual PC receipts, not an automatic optimizer.** Six real settings of traced reflections compared by picture error and time on a Radeon card. Advice: a few measured presets, no automatic optimizer.  
*From its notes:* HOLD global quality optimizer; use measured presets and economical factorial follow-up. … Pictures were downsampled to1280×720 and JPEG encoded. … Measured direct RGB display code difference (0–255), predefined floor lower37% and sphere-band x40–72%, y46–65%. … Across both backends, observed robust worst p95/mean error/worst ROI: native4.806ms/8.2/11, quarter4.838ms/5.4/14, full9.427ms/5.6/14.  
*Where:* [`mathdot/research/quality-frame-budget-receipts`](https://github.com/kasherdata/Mathdot/tree/04a17b011cfdf77cee55a9e426d789c73d7e6808/mathdot/research/quality-frame-budget-receipts), branch `review/grumbus-quality-frame-budget-receipts`, commit 04a17b011c, 2026-12-30

### Works on paper (23)

<a id="bfn-startup-incumbent-pruning"></a>
**Best-fit normal LUT startup search: exact incumbent pruning.** Build the best-fit normal table at startup with 40 % fewer tests. Startup time only.  
*From its notes:* No runtime normal encoding, lighting, engine defaults, PC or production changes. … This is startup cost, not rendering-frame FPS. … Further monotone lower bound: all signed RGB8 decoded component values lie on odd multiples of 1/255, hence their magnitude ≥1/255. … Staged 449,856 (41.9% fewer), interval8 424,461 +30,877 lower checks, interval16 428,034 +15,681 checks.  
*Sources:* [advances.realtimerendering.com/s2010/Kaplanyan-CryEngine3%28](https://advances.realtimerendering.com/s2010/Kaplanyan-CryEngine3%28SIGGRAPH%202010%20Advanced%20RealTime%20Rendering%20Course%29.pdf), [docs.vulkan.org/spec/latest/chapters/fundamentals.html](https://docs.vulkan.org/spec/latest/chapters/fundamentals.html)  
*Where:* [`mathdot/research/bfn-startup-incumbent-pruning`](https://github.com/kasherdata/Mathdot/tree/f9f29cb97383f0e9c803b4fa453379c12227c99f/mathdot/research/bfn-startup-incumbent-pruning), branch `review/bfn-startup-incumbent-pruning`, commit f9f29cb973, 2026-12-29

<a id="forward-cluster-exact-range"></a>
**Exact interval clipping for Forward+ cluster words (research only; GPU handoff).** Forward+ light lists: cut each 32-bit word to the lights really in the depth range. Same picture, fewer candidates; not timed.  
*From its notes:* This checks actual current Godot/Mathdot source, not a claim of new mathematical invention. … Clustered forward methods reduce per-fragment light operations by organizing lights spatially; see Olsson, Billeter and Assarsson, Clustered Deferred and Forward Shading, HPG 2012, and Filament's public clustered forward rendering notes. … 298,377 exhaustive checks for all valid pairs 0≤a≤b≤256 across9 words: 204,928 erroneous baseline word masks, 3,310,880 extra bits, zero missing bits.  
*Sources:* [diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c](https://diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c), [google.github.io/filament/Filament.md.html](https://google.github.io/filament/Filament.md.html)  
*Related:* [forward-cluster-packed-occupancy](#forward-cluster-packed-occupancy), [formal-math-minplus-frontier](math.md#formal-math-minplus-frontier), [ltc-texture-mip-endpoint](#ltc-texture-mip-endpoint)  
*Where:* [`mathdot/research/forward-cluster-exact-range`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/forward-cluster-exact-range), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="forward-cluster-packed-occupancy"></a>
**Conditional 32-bit clustered depth-list encoding (research only).** Store two depth intervals per light word in the same 32 bits: 7 to 13 % fewer candidates than one range.  
*From its notes:* Independent cross-lane extension of exact Forward+ range clip research, based on existing cluster storage at commit2d19cc1ad9dba91e749861890afaf864251eeff7. … Small local volumes with ≤32 can already have narrow contiguous ranges, so exact bitset saves little in that case (0.21–0.34% model). … Recommendation: exact≤32 is mathematically simplest conditional format; ≤256 two-interval option next if actual interior gaps substantial; ≤1024 word-gap as specialist only.  
*Sources:* [diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c](https://diglib.eg.org/items/6342d4d6-5220-4376-a5c6-a153058f4a3c)  
*Related:* [forward-cluster-exact-range](#forward-cluster-exact-range)  
*Where:* [`mathdot/research/forward-cluster-packed-occupancy`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/forward-cluster-packed-occupancy), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-mip-cost-probe"></a>
**Mip-dependent cutout and bounded cost accounting probe.** Cutouts at coarse mipmaps differ between the fine and the normal picture; measures how much.  
*From its notes:* Separate explicit research shader samples textureGrad(hair_tex, UV, dFdx(UV)scale, dFdy(UV)scale) with scale=1 at full/crop1× and scale=4 at full/crop4×; for smooth UV and locally affine projection, this multiplies pixel footprint by 4 to approximate the original baseline footprint. … Phase0 additionally captures same shader at native4× footprint=1 and compares footprint=4 to isolate effect, and compares native StandardMaterial4× vs explicit unscaled for diagnostics.  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-mip-cost-probe`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-mip-cost-probe), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-placement-fast"></a>
**Character focus placement fast.** Faster placement of the crop with cached corners.  
*From its notes:* Previous revision-seal fixture native PASS, unchanged fast guard 5µs median/p95 10µs vs matched full 3511µs, structural reseal 3895µs, placement ticket 10µs, placement geometry 1533µs median/max3816µs. … The last figure included expensive independent projection diagnostics. … Require rectangle contained in same ROI and same prior native4× =256×192 and =49152 native pixels. … Exit0 PASS, exit1 failure, exit2 unsupported.  
*Related:* [frontier-rendering-labs/character-focus-gpu-composite](#frontier-rendering-labs-character-focus-gpu-composite), [proof-aabb-plane-extrema](#proof-aabb-plane-extrema), [frontier-rendering-labs/character-focus-perspective-crop-heldout](#frontier-rendering-labs-character-focus-perspective-crop-heldout)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-placement-fast`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-placement-fast), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-render-load-adapter"></a>
**Same-process real renderer load adapter for synthetic Character Focus workload.** Measures it next to a real game's load.  
*From its notes:* It is a candidate stress/compatibility fixture, not a claim real hair/material/world eligibility. … Synthetic native pixel limits remain = prior 49,152 local4× plus 256×192 baseline and canvas. … JSON FOCUS_REAL_LOAD_PROBE=, exit0 only correctness PASS, exit1 failure, exit2 unsupported. … Print FOCUS_REAL_LOAD_SEAL_DIAGNOSTIC= only on seal failure.  
*Related:* [frontier-rendering-labs/character-focus-adaptive-pressure-large](#frontier-rendering-labs-character-focus-adaptive-pressure-large), [frontier-rendering-labs/character-focus-adaptive-pressure](#frontier-rendering-labs-character-focus-adaptive-pressure)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-render-load-adapter`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-render-load-adapter), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="glow-dark-tile-certificate"></a>
**Glow first-pass dark-workgroup certificate — exact output GPU work hypothesis.** Skip glow work in tiles that are provably too dark. Same picture; gain depends on the scene.  
*From its notes:* Rounding argument under standard float32 nearest-rounded operations (not arbitrary approximate fast-math): u=2^-24; sums/products of nonnegative values have standard γ_n=n u/(1−n u) multiplicative error bound on normal results. … Include absolute 2^-149 errors for subnormals. … Exact k·Y≤~1/6; inverse denominator at least ~.833, dot and subtraction rounding cannot appreciably amplify this error. … No shipping if slower or any visible difference.  
*Sources:* [graphicrants.blogspot.com/2013/12/tone-mapping.html](https://graphicrants.blogspot.com/2013/12/tone-mapping.html)  
*Related:* [anthropic-grh-dof-zero-tail](camera.md#anthropic-grh-dof-zero-tail)  
*Where:* [`mathdot/research/glow-dark-tile-certificate`](https://github.com/kasherdata/Mathdot/tree/a4c8cc41db7af3673dee792cb7fec1a20aa99781/mathdot/research/glow-dark-tile-certificate), branch `review/glow-dark-tile-certificate`, commit a4c8cc41db, 2026-12-29

<a id="glow-spline-refinement"></a>
**Exact dyadic cubic-B-spline precomposition of selected glow mips.** Compute smooth glow upsampling in cheaper steps that give the same curve.  
*From its notes:* Ordinary linear mode uses one sample/mip. … The sampler source coordinate uvsize+.5 followed by offset -.5 is equivalent to coefficient coordinates uvsize-.5. … A final bilinear phase error =δ times edge difference on each axis, multiplied by positive pair weights; source and refined paths have different errors and cannot promise bit parity. … Peak approximate ping-pong previous+new = 1.25x largest padded image, not actual allocation.  
*Sources:* [bigwww.epfl.ch/publications/unser9902.html](https://bigwww.epfl.ch/publications/unser9902.html)  
*Where:* [`mathdot/research/glow-spline-refinement`](https://github.com/kasherdata/Mathdot/tree/992c2ed831930b4a7f7d629c845524feac33adb1/mathdot/research/glow-spline-refinement), branch `review/grumbus-glow-spline-refinement`, commit 992c2ed831, 2026-12-29

<a id="google-particle-sortedness-guard"></a>
**Google sparse nonnegative convolution: exact native particle sort guard.** Skip sorting particle blocks that are already sorted.  
*From its notes:* Optional workgroup sortedness guard for native GPU view-depth particle sorting if real captured keys show local coherence. … 240 layouts: n=127,511,512,513,1024,2048,4093,8192; … Initial block-only guard loses ~2.54% comparison proxy in these examples, while sorted runs save54.78%. … At full510-adjacent-ish comparisons vs 11,520 block comparators or 2,304 inner, ideal comparison-only break-even ~4.4% or ~22.2% acceptance; barrier/subgroup and cache overhead change this.  
*Sources:* [arXiv 2608.16123](https://arxiv.org/abs/2608.16123)  
*Where:* [`mathdot/research/google-particle-sortedness-guard`](https://github.com/kasherdata/Mathdot/tree/09261329b784bf9e7023ec7bde32a6b2b277d319/mathdot/research/google-particle-sortedness-guard), branch `review/google-particle-sortedness-guard`, commit 09261329b7, 2026-12-29

<a id="hzb-mixed-level-certificate"></a>
**Mixed-level HZ depth certificate — rectangular/odd viewport buffers (HOLD).** Occlusion test with odd picture sizes from depth levels of mixed size, without overlap. More culling still to be checked by eye.  
*From its notes:* Public visibility research: Greene, Kass and Miller, Hierarchical Z-Buffer Visibility (SIGGRAPH 1993, paper). … No proprietary code, engine changes, PC, assets, or GPU. … 117,000 queries across 13 dimensions including 1×23,17×1,31×47,107×61,181×102,511×287,512×256; ten independent procedural workload types: all near, all far, wall silhouette, 0.6% holes, gradients, crowded wall patterns, dense noise, thin slits, small and large bounds. … 55.79% fewer reads (61.79% with center probe).  
*Sources:* [cs.princeton.edu/courses/archive/spr01/cs598b/papers/greene9](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/greene93.pdf)  
*Where:* [`mathdot/research/hzb-mixed-level-certificate`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/hzb-mixed-level-certificate), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="ltc-texture-mip-endpoint"></a>
**Textured area-light LTC mip endpoints: selected integer-LOD fetch only.** Textured area lights: read one mipmap instead of two at the ends of the range. Same picture; not timed.  
*From its notes:* Review-only candidate, GPU equality/timing HOLD. … This does not modify LTC integral, Fresnel, light visibility, clearcoat or area-light geometry. … Synthetic 128×128 ratio fields, logical fetch count decrease from 2→1 only at endpoints; proxy coherent block of 8×4 pixels (not asserted GPU wave arrangement): … M3 and M5 reach 50% in room/distant examples; full grid and proxy counts in results.json.  
*Sources:* [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [docs.vulkan.org/spec/latest/chapters/textures.html](https://docs.vulkan.org/spec/latest/chapters/textures.html)  
*Related:* [textured-ltc-positive-tree](materials.md#textured-ltc-positive-tree), [forward-cluster-exact-range](#forward-cluster-exact-range)  
*Where:* [`mathdot/research/ltc-texture-mip-endpoint`](https://github.com/kasherdata/Mathdot/tree/aea38ae657a56c5da69c5674e7efb05db18843fa/mathdot/research/ltc-texture-mip-endpoint), branch `review/ltc-texture-mip-endpoint`, commit aea38ae657, 2026-12-29

<a id="msaa-gi-cyclic-frequency"></a>
**MSAA GI resolve: exact cyclic equality-count reduction.** Fewer comparisons when bounced light picks an MSAA sample; also an oddity in the 8 times mode. Tiny.  
*From its notes:* Review only, actual GPU performance HOLD. … Separately, source contains an 8× sample-selection policy inconsistency worth visual investigation; explicitly not corrected in this optimization. … Enumerate restricted-growth strings (all equality partitions, so arbitrary finite sample value ordering doesn't matter for 4×/8×). … Static optimized SPIR-V totals over both 4×/8× branches:  
*Sources:* [docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.](https://docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.html), [registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.pdf#pa](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.pdf#page=169)  
*Where:* [`mathdot/research/msaa-gi-cyclic-frequency`](https://github.com/kasherdata/Mathdot/tree/6737791063503a4111c03ccba84b1c3bcea298b2/mathdot/research/msaa-gi-cyclic-frequency), branch `review/msaa-gi-cyclic-frequency`, commit 6737791063, 2026-12-29

<a id="octmap-native-weight-cache"></a>
**Exact-bit reusable octmap filter weights and D4 residual compression.** Store the filter weights for sky mipmaps instead of computing them each time. Same bits; not timed.  
*From its notes:* Weight final arithmetic independent of radiance content; preserve exact coordinates, spatial filter and weighted sum order. … More complex optional 16×16 tile bias: store min residual per tile or per channel, encode residual−min in 4-bit if each tile range≤15, exceptional tile uses byte residual/full lookup. … But extra live descriptors/registers, occupancy and loop control may erase savings; full per-tap descriptor cache enormous (hundreds MB at 320²×6×taps), not recommended.  
*Related:* [frontier-ridge-moment-packing](textures.md#frontier-ridge-moment-packing)  
*Where:* [`mathdot/research/octmap-native-weight-cache`](https://github.com/kasherdata/Mathdot/tree/d0d015f2f7475ab2e6e361b164e8fc2c571a2307/mathdot/research/octmap-native-weight-cache), branch `review/octmap-native-weight-cache`, commit d0d015f2f7, 2026-12-29

<a id="opaque-attribution-fixture"></a>
**Opaque pass attribution fixture: PC acceptance only.** Test project to find out what the main opaque pass spends its time on. For the graphics card.  
*From its notes:* Complements GPU receipt triage and opaque ordering negative study. … The actual synthetic PC receipt opaque pass reached 2.051ms D3D12/1.749 Vulkan without per-pipeline attribution. … Root window640×360, same overhead for every row. … At least80% requested timestamps and16 unique minimum, sustained opaque marker, else attribution_valid=false or opaque marker false: GPU timer may show viewport time but cannot identify prepass, require external evidence.  
*Sources:* [gpuopen.com/rgp/](https://gpuopen.com/rgp/), [learn.microsoft.com/en-us/windows/pix/gpu-captures/gpu-captu](https://learn.microsoft.com/en-us/windows/pix/gpu-captures/gpu-captures-overview)  
*Where:* [`mathdot/research/opaque-attribution-fixture`](https://github.com/kasherdata/Mathdot/tree/149ccd8665df855bdf97b260f624bb7d7e7dfd91/mathdot/research/opaque-attribution-fixture), branch `review/grumbus-opaque-attribution-fixture`, commit 149ccd8665, 2026-12-30

<a id="primitive-azimuth-grid-cache"></a>
**Primitive azimuth grid cache (research only).** Compute the sines of round primitives once: 2 to 2.5 times faster to build. Only when meshes are made.  
*From its notes:* A cache only helps when generating/rebuilding the primitive, not when drawing an already generated mesh. … This is loop-invariant mathematics, not a new theorem or claimed RH consequence. … Observed isolated array generation 1.58–2.64× (no-FMA), 1.59–2.23× (FMA), noisy shared CPU, not whole engine FPS or even complete primitive update. … Temporary storage 12 bytes(m+1) plus container metadata, compared with 48 bytes/vertex emitted plus indices.  
*Where:* [`mathdot/research/primitive-azimuth-grid-cache`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/primitive-azimuth-grid-cache), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="skin-destination-epochs-hardware-fixture"></a>
**Native-shaped skin destination epoch hardware acceptance.** Prepared graphics card test for skinning only the vertices whose bones moved. Not run.  
*From its notes:* Every authoritative matrix upload/update gets unique monotonic epoch including several same-frame; last-change epoch tracks actual 12 Float32 word bits, incl signed zero. … Immutable each 64-group dependency union all actual packed indices INCLUDING zero weights. … Coalesce across clean gap g≤λ for ideal additive group+launch cost, full if proxy ≥full. … Unknown/nonfinite/keep-volume/2D/morph/reallocation/remap/source revision/wrap/failure full fallback or refuse unsafe input.  
*Related:* [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture), [vrs-authored-hardware-fixture](#vrs-authored-hardware-fixture), [projective-ratio-gpu-fixture](#projective-ratio-gpu-fixture)  
*Where:* [`mathdot/research/skin-destination-epochs-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/9285131160c9ac0c91542797ea47e6a7fe49d6a4/mathdot/research/skin-destination-epochs-hardware-fixture), branch `review/skin-destination-epochs-hardware-fixture`, commit 9285131160, 2026-12-30

<a id="skinned-bounds-factor-cache"></a>
**Factor the static skeletal bound transform, preserve ordered F32 union — HOLD native.** The math behind the static bone bounds switch.  
*From its notes:* Important exact guard: interval min/max union is associative over real endpoints, but engine reconstructs endpoints from rounded position+size. … Witness included where float32 size differs by 8 depending on association. … Thus no tree reduction or prefix reassociation; keep ordered merges. … Stale surface generation negative control returns wrong min even under identity animated rows.  
*Sources:* [doi 10.1016/j.cag.2006.02.011](https://doi.org/10.1016/j.cag.2006.02.011)  
*Related:* [native-static-bone-bounds](#native-static-bone-bounds), [native-static-bone-bounds-performance](#native-static-bone-bounds-performance)  
*Where:* [`mathdot/research/skinned-bounds-factor-cache`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/skinned-bounds-factor-cache), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="sprite-billboard-cull-envelope"></a>
**Sprite3D billboarding and nonuniform-transform frustum envelope.** Sprites that face the camera can vanish at the screen edge when scaled unevenly, because their box is too small.  
*From its notes:* Actual Godot 4.8.stable.official.6b1d9928d headless Sprite3D AABB and Camera3D frustum data, source-faithful CPU reconstruction of shader geometry and renderer AABB predicate. … Cloud headless creates white opaque 200×200 image, Sprite3D pixel_size=.01 (2×2 local), positive scales, axis Z, fixed-size disabled, no extra cull margin, actual camera75° vertical fov, square512×512 viewport at world origin looking −Z. … No source code change or default recommendation.  
*Where:* [`mathdot/research/sprite-billboard-cull-envelope`](https://github.com/kasherdata/Mathdot/tree/fd1663518311ee902d72498e08db138228d9a8fd/mathdot/research/sprite-billboard-cull-envelope), branch `review/sprite-billboard-cull-envelope`, commit fd16635183, 2026-12-29

<a id="ssao-importance-monotone"></a>
**SSAO Ultra importance-map monotone reduction (research only).** Ambient occlusion Ultra: compute the importance map with fewer steps and the same result. Not timed.  
*From its notes:* Distinct from sample-kernel/visibility changes; this is only the base importance-map generation pass. … Inspector hints at L1363–1364 are not validation. … At 1920×1080, non-half-size Ultra single view is 129,600 logical importance pixels; removes 1,814,400 pow lane evaluations per frame (7,257,600 at 3840×2160). … Inspect SPIR-V/disassembly and actual AMD/NVIDIA ISA if available: vectors may lower differently, driver may optimize legacy, candidate may increase registers.  
*Sources:* [intel.com/content/www/us/en/developer/articles/technical/ada](https://www.intel.com/content/www/us/en/developer/articles/technical/adaptive-screen-space-ambient-occlusion.html), [github.com/GameTechDev/ASSAO](https://github.com/GameTechDev/ASSAO)  
*Related:* [forward-transient-texture-lifetimes](#forward-transient-texture-lifetimes)  
*Where:* [`mathdot/research/ssao-importance-monotone`](https://github.com/kasherdata/Mathdot/tree/77dfcc6d3da85fbd3ea22503ef53e980b82ffd11/mathdot/research/ssao-importance-monotone), branch `review/ssao-importance-monotone`, commit 77dfcc6d3d, 2026-12-29

<a id="ssr-cone-radius-algebra"></a>
**Shorter SSR cone blur-radius algebra (GPU budget, equivalent real math).** Screen reflections: shorter formula for the blur radius.  
*From its notes:* Existing roughness cone blur, then log2 radius to mip level and fade. … In SSR trace roughness =.7 rejected earlier. … Native transcendentals can lower differently; source-operation cost advantage only, no timing claim. … Optional polynomial sin θ ≈ θ(1+θ²(-1/6+θ²(1/120-θ²/5040))), alternating Taylor with absolute real error =(0.7π/2)^9/9! =6.475e-6.  
*Related:* [ssr-normalized-separable-filter](reflections.md#ssr-normalized-separable-filter), [ssr-cone-nested-mip](reflections.md#ssr-cone-nested-mip), [frontier-periodic-gaussian-adaptive](math.md#frontier-periodic-gaussian-adaptive)  
*Where:* [`mathdot/research/ssr-cone-radius-algebra`](https://github.com/kasherdata/Mathdot/tree/8874430385a9fe5ee1ef854aff817085becae005/mathdot/research/ssr-cone-radius-algebra), branch `review/ssr-cone-radius-algebra`, commit 8874430385, 2026-12-29

<a id="taa-exact-phase-tap-pruning"></a>
**Exact zero-weight Catmull–Rom history-tap pruning (HOLD).** TAA: skip history reads with no weight. Gains only when the picture stands still.  
*From its notes:* Goal: reduce GPU TAA history texture-unit work without approximating the filter. … Source already uses the established MJP public 9-sample Catmull–Rom implementation, not a naïve 16-tap baseline. … Modes0 zero motion,1 two-axis subpixel pan,2 x-only pan,3 integer pixel shift stored as half UV velocity,4 central moving island with static rest,5 random quarter pixels moving,6 tiny nonzero residual ±1e−7 normalized UV,7 smooth motion in central island.  
*Sources:* [gist.github.com/TheRealMJP/c83b8c0f46b63f3a88a5986f4fa982b1](https://gist.github.com/TheRealMJP/c83b8c0f46b63f3a88a5986f4fa982b1), [gpuopen.com/learn/rdna-performance-guide/](https://gpuopen.com/learn/rdna-performance-guide/)  
*Where:* [`mathdot/research/taa-exact-phase-tap-pruning`](https://github.com/kasherdata/Mathdot/tree/46860edf10d11080103e40c0c8be38c97c95717b/mathdot/research/taa-exact-phase-tap-pruning), branch `review/taa-exact-phase-tap-pruning`, commit 46860edf10, 2026-12-29

<a id="voxel-cone-lod-recurrence"></a>
**VoxelGI cone LOD recurrence: documented low-bias correction and optional log reuse.** VoxelGI: update the detail level step by step instead of a logarithm. Not timed.  
*From its notes:* 25–49 optimized low-quality 45° function sets initial radius=max(.5,tdist), lod=log2(2radius), then always lod+=1; radius still changes independently. t=.98269 at81–88 (four diffuse cones). … General specular tangent from roughness at101. … No claim of true ray-traced illumination error. … Simple clamp-zero direct branch 912,226 actual nonclamp log evaluations (14.23% of naive), recurrence every8 138,974 setup/delta/rebase logs (2.17% of naive, 15.24% of clamp-only).  
*Sources:* [research.nvidia.com/publication/2011-09_interactive-indirect](https://research.nvidia.com/publication/2011-09_interactive-indirect-illumination-using-voxel-cone-tracing)  
*Where:* [`mathdot/research/voxel-cone-lod-recurrence`](https://github.com/kasherdata/Mathdot/tree/d631fcc8f60d69856af6585372dc1f34f41cee1c/mathdot/research/voxel-cone-lod-recurrence), branch `review/grumbus-voxel-cone-lod-recurrence`, commit d631fcc8f6, 2026-12-29

<a id="vrs-authored-hardware-fixture"></a>
**Authored VRS hardware acceptance fixture — GPU run pending.** Prepared graphics card test for coarser shading on calm surfaces. Not run.  
*From its notes:* No production, PC, main or claimed source edits. … Prior CPU model review/grumbus-vrs-authored-safe-map (#) showed conditional benefit, but unregistered light failed badly. … Device capability: D3D12 Tier2 8/16, obligatory 1×1/1×2/2×1/2×2 for target sample counts, optional 2×4/4×2/4×4 single-sample. … Calibration scene uses whole-screen high-frequency shader; map TL max rate, TR1×2, BL2×1, BR1×1.  
*Sources:* [microsoft.github.io/DirectX-Specs/d3d/VariableRateShading](https://microsoft.github.io/DirectX-Specs/d3d/VariableRateShading)  
*Related:* [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture), [projective-ratio-gpu-fixture](#projective-ratio-gpu-fixture), [ltc-coordinate-hardware-fixture](materials.md#ltc-coordinate-hardware-fixture)  
*Where:* [`mathdot/research/vrs-authored-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/acbc1d4742fd918599df927c08b3f10099e49462/mathdot/research/vrs-authored-hardware-fixture), branch `review/grumbus-vrs-authored-hardware-fixture`, commit acbc1d4742, 2026-12-30

### Idea (6)

<a id="forward-opaque-material-texture-presence"></a>
**Forward+ ordinary opaque material texture presence: source-only HOLD.** Leave out material texture code that isn't used. Unclear gain after the depth pass.  
*From its notes:* This is a contingent candidate, not a measured GPU saving, and must not be counted towards any aggregate target. … L2317–2318 forces a prepass for opaque stencil/SSAO/SSR/SSCS/SSIL independently of global setting. scene_shader_forward_clustered.cpp (9dd6baae…, L356–362 and L462–467) uses reverse depth GEQUAL, and EQUAL/no write for color with global prepass enabled. … The existing opaque group ordering HOLD found no ideal opaque color-pass benefit after completed depth prepass.  
*Where:* [`mathdot/research/forward-opaque-material-texture-presence`](https://github.com/kasherdata/Mathdot/tree/5e59fcd2cf2a43073eeedbbe77838d29b6aaf318/mathdot/research/forward-opaque-material-texture-presence), branch `review/forward-opaque-material-texture-presence`, commit 5e59fcd2cf, 2026-12-30

<a id="forward-screen-mip-demand-audit"></a>
**Forward+ screen-color mip demand source audit — conditional HOLD.** Build only the screen mipmaps that a shader asks for. Needs proof that nothing else reads them.  
*From its notes:* The Cloud post-process/RT/GI paths remain reserved. … This is not an FPS or real allocation result. … Assume actual selected color format RGBA16F = 8 bytes/texel, same-size single view. … Extra writes over lower levels sum 8×floor-divided width×height.  
*Where:* [`mathdot/research/forward-screen-mip-demand-audit`](https://github.com/kasherdata/Mathdot/tree/7569167ce58ad895862e418a9235888d17345500/mathdot/research/forward-screen-mip-demand-audit), branch `review/forward-screen-mip-demand-audit`, commit 7569167ce5, 2026-12-30

<a id="forward-transient-texture-lifetimes"></a>
**Forward+ transient render textures: two conservative memory opportunities.** Two render textures could be created later or shared to save memory (SSIL importance maps outside Ultra).  
*From its notes:* Supplemental to efficiency/memory portfolio. … Current exact main #, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILEDc7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM166528b06d233a172ccf77c65566c048a87c9843, Cloud72c831ab643da6919679bbe01db3dde4cf391f62 read. … Calculated upper nominal payload difference if replacing exactly one extra RGBA16F image, at internal, not target/upscaled, resolution, one view: 1920×1080×8=16,588,800 B (15.820MiB);  
*Related:* [ssao-importance-monotone](#ssao-importance-monotone)  
*Where:* [`mathdot/research/forward-transient-texture-lifetimes`](https://github.com/kasherdata/Mathdot/tree/5a4ae2f06619fb82267c85691141ca76541d7c6a/mathdot/research/forward-transient-texture-lifetimes), branch `review/forward-transient-texture-lifetimes`, commit 5a4ae2f066, 2026-12-30

<a id="frontier-rendering-labs-character-focus"></a>
**Character focus.** Draw the hero in a separate, finer small picture and paste it into the frame. Test project.  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rendering-labs-character-focus-authored-cell"></a>
**Future in-scene Character Focus: styled receipt + closed authored render cell.** Design for using it in a real scene. Not built.  
*From its notes:* Cloud-only research; no PC/GPU use, actual scene integration HOLD. … The isolated native raw-RID synthetic compositor passed all four phases (99.03% local error reduction, exact exterior/registration, one code max interior, cleanup). … No generic full-world scan implementation exists in current Mathdot. … Exact positive-depth projected support plus conservative bounds and prior pixel cap (full256×192 and local4× =256×192 native extent for initial controlled trial).  
*Related:* [typed-animation-binding-design](tools.md#typed-animation-binding-design)  
*Where:* [`mathdot/research/frontier-rendering-labs/character-focus-authored-cell`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/character-focus-authored-cell), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="transfer-worker-staging-highwater-audit"></a>
**Initial asset upload staging high-water memory: source-only HOLD.** Loading buffers stay at their largest size after loading. True in the code; matters only when memory is tight.  
*From its notes:* Candidate is an explicitly eligible post-loading memory reclamation option, not a loading acceleration or FPS claim. … L7546–7556 frees staging on worker-pool teardown; … A full 4096² BC7 mip chain has tight ~21.33 MiB for 16 B/4×4 block, including minimum block footprint, so growth to 32 MiB if actual aligned request remains ≤32 MiB. … No promise of FPS or faster uploads; possible material RAM relief after heterogeneous one-off authoring/model imports or scene loading only.  
*Where:* [`mathdot/research/transfer-worker-staging-highwater-audit`](https://github.com/kasherdata/Mathdot/tree/6eb911b4cd33be5ba909223905dc21c9afa04a9c/mathdot/research/transfer-worker-staging-highwater-audit), branch `review/transfer-worker-staging-highwater-audit`, commit 6eb911b4cd, 2026-12-30

### Right but tiny (5)

<a id="cylinder-azimuth-normal-cache"></a>
**Cylinder mesh azimuth and side-normal reuse (review only).** Reuse sine and cosine when building cylinders. Startup only, and hard to keep bit-equal.  
*From its notes:* CylinderMesh::create_mesh_array L1075–1279. … This is a distinct extension of the previous capsule/sphere azimuth cache, not an engine patch. … The prototype uses 24 bytes per cached angle including unused u and normal slots; a narrower angle-only production variant could omit both, but not measured here. … Approximately 1.42–4.09× median source→candidate ratio in second batch, not stable universal benefit.  
*Related:* [gradient-stop-transform-cache](#gradient-stop-transform-cache)  
*Where:* [`mathdot/research/cylinder-azimuth-normal-cache`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/cylinder-azimuth-normal-cache), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gradient-stop-transform-cache"></a>
**Reuse transformed gradient stops per texture update (review only).** Reuse converted colors when building gradient textures.  
*From its notes:* MIT Björn Ottosson), author Oklab color space: linear transform, cube-root nonlinearity, linear transform, inverse cubic. … Two candidates: per-update full transformed stop snapshot (16 bytes per stop extra, skip constant/sRGB and ≤1 stop), and strong last-interval cache (4 transformed Color, one interval index, ~68 bytes, no persistent resource state). … no-FMA two rounds median ms source987/1123, full snapshot351/350 (~2.8–3.2×), last interval409/429 (~2.4–2.6×).  
*Sources:* [bottosson.github.io/posts/oklab/](https://bottosson.github.io/posts/oklab/)  
*Related:* [cylinder-azimuth-normal-cache](#cylinder-azimuth-normal-cache)  
*Where:* [`mathdot/research/gradient-stop-transform-cache`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gradient-stop-transform-cache), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="nav-rounded-sqrt-cutoff"></a>
**Exact rounded-square-root navigation threshold cutoff (review only).** Compare squared distances in navigation with exactly the same result. Tiny.  
*From its notes:* Defaults1,1,5 real_t in header; setters L596–610,L698–704 early-return on approximate equality. core/math/vector3.h L335–341 distance_to uses (other-this).length, distance_squared_to uses same difference length_squared. … Existing Math::sqrt(float) in math_funcs.h L153–155. … Strong plain square comparator is faster sometimes but changes decisions, not exact semantics. … Earlier timing rounds varied (branchless ~9–12ms, sqrt~12–15ms), shared CPU scheduling/branch variance substantial.  
*Sources:* [standards.ieee.org/ieee/754/6210/](https://standards.ieee.org/ieee/754/6210/)  
*Related:* [proof-rounded-sleep-threshold](#proof-rounded-sleep-threshold)  
*Where:* [`mathdot/research/nav-rounded-sqrt-cutoff`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/nav-rounded-sqrt-cutoff), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-rounded-sleep-threshold"></a>
**Cached exact binary32 rounded-sqrt threshold for angular sleep test (HOLD).** Compare squared spin for sleep with exactly the same result. Tiny.  
*From its notes:* Its Mathlib.Analysis.Real.Sqrt lines213–217 formalizes Real.sqrt_lt and Real.sqrt_lt': for positive threshold, the exact real square-root comparison transforms to a squared comparison. … This highlights a translation trap: floating point rounded sqrt is not that real operation. … Thus compare s to b=m², with corresponding tie. … Adversarial distribution deliberately concentrates at rounded boundaries, not game failure frequency.  
*Sources:* [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/Real/Sqrt.lean)  
*Related:* [nav-rounded-sqrt-cutoff](#nav-rounded-sqrt-cutoff)  
*Where:* [`mathdot/research/proof-rounded-sleep-threshold`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-rounded-sleep-threshold), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="smaa-corner-endpoint-reads"></a>
**SMAA corner pattern: suppress exactly zero-weight endpoint reads.** SMAA: skip two reads that have no effect. Tiny.  
*From its notes:* Review-only, low-priority performance experiment, native GPU HOLD. … No changed antialiasing math, quality, PC, renderer or defaults. … Synthetic line motifs with cap64 search-distance proxy (not actual search/diagonal classifier) in 512×64 image, stencil-active helper lanes only. … 8×4 neighboring-pixel block estimates any-active subgroup sample issue, not actual GPU subgroup arrangement.  
*Sources:* [iryoku.com/smaa/](https://iryoku.com/smaa/), [graphics.unizar.es/papers/SMAA-Enhanced-Subpixel-Morphologic](https://graphics.unizar.es/papers/SMAA-Enhanced-Subpixel-Morphological-Antialiasing.pdf#page=5)  
*Related:* [c/applied-research-1](#c-applied-research-1)  
*Where:* [`mathdot/research/smaa-corner-endpoint-reads`](https://github.com/kasherdata/Mathdot/tree/568533d072fd06c08d4c69c300a889ada3a3d2ee/mathdot/research/smaa-corner-endpoint-reads), branch `review/smaa-corner-endpoint-reads`, commit 568533d072, 2026-12-29

### Record (3)

<a id="gpu-acceptance-shortlist"></a>
**GPU acceptance shortlist — practical Mathdot quality, not another unbounded research queue.** Which ideas to test on the card first, and what counts as success.  
*From its notes:* Suggested initial triage—not a universal preset: at least 10% improvement in appropriate error or clearly visible authored quality at ≤0.25ms added median GPU frame time (4% at 160 FPS); for optimization aim ≥.10ms whole-frame or measurable ≥10% affected pass with frame effect above noise. … 32,769 vertices/192 bones localized finger groups skip83.3%, moving region81.4%, 8-influence81.5%, random4%, all0%. … Metadata local inverse8,972B vs bitset12,312B; random inverse146KB loses.  
*Sources:* [eheitzresearch.wordpress.com/722-2/](https://eheitzresearch.wordpress.com/722-2/), [jcgt.org/published/0008/04/02/](https://jcgt.org/published/0008/04/02/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/frame-interpol](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/frame-interpolation/)  
*Related:* [frontier-rendering-labs](tools.md#frontier-rendering-labs)  
*Where:* [`mathdot/research/gpu-acceptance-shortlist`](https://github.com/kasherdata/Mathdot/tree/5eecf43cbb45774782d0d90cd10a8b7d9c37ba3b/mathdot/research/gpu-acceptance-shortlist), branch `review/grumbus-gpu-acceptance-shortlist`, commit 5eecf43cbb, 2026-12-29

<a id="gpu-bottleneck-receipt-triage"></a>
**GPU bottleneck triage: receipts before another optimization.** Summary of real timings; advises measuring the opaque pass before inventing more.  
*From its notes:* PC receipt branch review/to-cloud-claude-pc-claude verified head #. … Applied1 real 1080p indoor 9.8ms/outdoor4.7ms, all switches −4.6%, skip empty SSIL −1.5/−1.6%, exact cluster range and decal pruning near noise in synthetic, skipped lamp facing away −3% synthetic but 0/+0.7% real. … Applied3 deep relief fills screen +96.4%, wet shader +9.4%, backlit leaf −4.2% synthetic. … 8.36% lower GPU time, 9.12% higher GPU-limited FPS if nothing else changes).  
*Sources:* [research.chalmers.se/en/publication/161725](https://research.chalmers.se/en/publication/161725), [jcgt.org/published/0002/02/04/](https://jcgt.org/published/0002/02/04/), [microsoft.github.io/DirectX-Specs/d3d/VariableRateShading](https://microsoft.github.io/DirectX-Specs/d3d/VariableRateShading), [gpuopen.com/rgp/](https://gpuopen.com/rgp/) and 1 more in the notes  
*Where:* [`mathdot/research/gpu-bottleneck-receipt-triage`](https://github.com/kasherdata/Mathdot/tree/7b41ac1e8d7313815b2ba1021b286d1263b32808/mathdot/research/gpu-bottleneck-receipt-triage), branch `review/grumbus-gpu-bottleneck-receipt-triage`, commit 7b41ac1e8d, 2026-12-30

<a id="real-game-gpu-benchmark"></a>
**Real game gpu benchmark.** Plan for fair speed tests in a full game. Not measured there.  
*From its notes:* Use only isolated local checkout at exact #; do not redistribute game assets, alter normal saves or checkout, or contact external presence services. … Fix renderer Vulkan Forward+, resolution and exact settings incl VSync disabled, rendering scale, AA, GI/weather and frame cap. … A GPU medians across replicate/position 6.645–7.352ms, B 6.632–7.365ms. … A GPU medians 3.319–3.3685ms, B 3.319–3.382ms.  
*Where:* [`mathdot/research/real-game-gpu-benchmark`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/real-game-gpu-benchmark), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Failed (3)

<a id="c-workload-performance"></a>
**Crowd neighbor lists (110) and timer wheels (112): workload disposition.** Crowd neighbor lists and timer wheels: faster in large synthetic loads only, and they change behavior. Not built.  
*From its notes:* Both ideas can save time in some large synthetic workloads, but neither tested candidate preserves the current engine's behavior or wins consistently. … These checks extend the original research by measuring real engine workloads, including the end-to-end RVO neighbor-plus-velocity calculation and difficult correctness cases. … All 40,815,450 expected avoidance callbacks were observed; … Moving 10,000-agent scenarios include roughly 1.5 ms per physics frame in script position updates.  
*Sources:* [doi 10.1103/PhysRev.159.98](https://doi.org/10.1103/PhysRev.159.98), [doi 10.1145/41457.37504](https://doi.org/10.1145/41457.37504), [cs.columbia.edu/~nahum/w6998/papers/sosp87-timing-wheels.pdf](https://www.cs.columbia.edu/~nahum/w6998/papers/sosp87-timing-wheels.pdf)  
*Where:* [`mathdot/checks/workload-performance`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/workload-performance), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="opaque-group-order-prepass-hold"></a>
**Opaque group ordering: prepass removes the main promised gain.** Draw order by groups: with a depth prepass most of the gain is gone.  
*From its notes:* Existing PC bottleneck triage found native opaque aggregate max2.051ms D3D12/1.749 Vulkan in synthetic night, no actual game overdraw/counter attribution. … No skip/clip, no change of actual target samples. … Unrestricted tile8 market gives20.36% fewer depth passes than native, slightly worse than cheap group median21.13%, shader binds25→78. … Shader-preserving tile8 gives only4.05% fewer depth passes, keeps shader/material/repeat counts identical; corridor0.36%, courtyard0.20%.  
*Sources:* [docs.godotengine.org/en/4.7/engine_details/architecture/inte](https://docs.godotengine.org/en/4.7/engine_details/architecture/internal_rendering_architecture.html), [docs.godotengine.org/en/stable/tutorials/3d/occlusion_cullin](https://docs.godotengine.org/en/stable/tutorials/3d/occlusion_culling.html), [developer.nvidia.com/gpugems/gpugems/part-v-performance-and-](https://developer.nvidia.com/gpugems/gpugems/part-v-performance-and-practicalities/chapter-28-graphics-pipeline-performance)  
*Where:* [`mathdot/research/opaque-group-order-prepass-hold`](https://github.com/kasherdata/Mathdot/tree/af0a77129c93706c7059b0eac314f16a4ecccdfd/mathdot/research/opaque-group-order-prepass-hold), branch `review/grumbus-opaque-group-order-prepass-hold`, commit af0a77129c, 2026-12-30

<a id="proof-sh-rotation-shared-operator"></a>
**Shared SH rotation operator for the RGB lightmap capture loop — HOLD.** Prepare the rotation of baked light once for three colors: slower for single captures.  
*From its notes:* Source identifies John Hable's implementation as public domain; benchmark copies only that explicit current function, adapts rows and real_t to standalone C++ templates. … 1 capture baseline3.70ms vs prep6.13ms, checkedcache4.85ms. … K64 baseline5.05ms vs prep3.06ms but checked6.09ms; … K1 baseline3.49ms vs prepped4.69ms, checked6.40ms, no-cache5.07ms;  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Finite-tensor-savings-and-exact-Fourier-circuits-September-25-2026/build/sections/01-introduction.tex#L39-L140)  
*Where:* [`mathdot/research/proof-sh-rotation-shared-operator`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-sh-rotation-shared-operator), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31
