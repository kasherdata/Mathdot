# Directional material-aware mesh LOD and planar UV overlay witness (review only)

Initial target: **static exactly planar, single-chart, opaque painted surfaces with strongly directional albedo** (e.g. directional cloth print or painted linear trim on flat geometry), not deformable characters, arbitrary PBR or all mesh assets. Preserve directional texture motion while rendering the same triangle count. No new runtime library, no engine changes, no GPU/PC or private assets.

## Public research context

[Garland & Heckbert, *Simplifying Surfaces with Color and Texture using Quadric Error Metrics* (1998)](https://publications.ri.cmu.edu/simplifying-surfaces-with-color-and-texture-using-quadric-error-metrics) motivates attributes in simplification; [Lindstrom & Turk, *Image-Driven Simplification* (2000)](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf) motivates image/silhouette/texture/shading metrics rather than geometric deviation alone. [Meshoptimizer public documentation](https://github.com/zeux/meshoptimizer) already describes texture-coordinate weights. Direction-specific appearance covariance + post-candidate planar overlay check here is an independent specialist application, **not a new QEM method or claimed mathematical novelty** and not copied from a proprietary renderer. Public modern virtualized-geometry presentations (e.g. [Karis et al., SIGGRAPH 2021 Advances course, publicly presented mesh simplification](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf#page=55)) explain that material unknown at import complicates attribute error, reinforcing our narrow known-material gate; our approach does not implement virtualized geometry, clusters, streaming or proprietary source.

## Exact current Mathdot comparator

Base `2d19cc1ad9dba91e749861890afaf864251eeff7`. `scene/resources/3d/importer_mesh.cpp:570–845` generates LODs; 643–702 merges position matches with tolerances for UVs/UV2, normals, tangent sign, vertex color. This preserves chart seams by requiring UV match at merged duplicate vertices but **does not penalize UV interpolation distortion inside an existing chart**. 725–755 sets six attributes (normal XYZ weight1, color RGB weight1 if present); UV not included. 759–843 sets half-index targets, sparse+lock border+prune, optional regularization for deformable, current error MAX(previous×1.5, step), distance metadata current_error×mesh scale; source also halts at max error or insufficient reduction. The fixtures use nondeformable, duplicate-free, colorless single-chart indexed meshes; first/prune passes succeeded, all generated 1024,512,256 triangles from2048, so no prune retry, stop discrepancy or remap is invoked in this sample. Actual vendored meshoptimizer source compiled unchanged:
- thirdparty/meshoptimizer/meshoptimizer.h blob ff69785b52cc5ee481315925787546d9deeb30d8
- simplifier.cpp blob 85c502524f439be82198dc451caba27a62b720de
- allocator.cpp blob 058fbf3129cae10f91df463789e5b295e5fac093
Exact local git blob checks matched. g++ Debian14.2.0-19, -O3 -DNDEBUG. No Godot editor or renderer build; isolated actual library calls + synthetic software rasterizer.

## Candidate and fair controls

For small UV displacement δ, local albedo error T(U+δ)−T(U)≈∇T·δ. Its directional squared mean is δᵀGδ with G=E[∇T∇Tᵀ]. For rank-one directional material let dominant unit eigenvector a and perpendicular b. Add two UV attributes to the existing normal/color set: sqrt(1.9)·aᵀU, sqrt(0.1)·bᵀU, both weighted4, keeping trace of UV penalty comparable to isotropic4. Secondary positive weight regularizes UV distortion orthogonal to authored grain. Nothing changes geometry or stored UVs; meshoptimizer still outputs existing vertex indices. Initial samples use known procedural texture directions; the held-out sample estimates G from a 24×24 finite-difference grid (h=1e−5), then uses atan2 eigenvector. Fixed modes before held-out:
0 actual Godot normal/color weights (unused color zero);
1 UV isotropic1; 2 UV isotropic4; 3 UV isotropic8 (strong conventional comparators);
4 directional regularized UV4 (for crossing controls mode4 equals isotropic4; constant albedo projected UV zero matches baseline). Material direction must be known at import and remain identical in use.

Software rasterizer uses three orthographic poses (yaw 0,.55,1.0; pitch 0,.25,−.3), 96² samples filtered in 2×2 boxes for 48² output; perspective, actual texels/mips, shader normal maps, skinning, shadow, and temporal AA are not evaluated. Reference original indexed surface uses exactly same sampled shader, texture and normals. Measured common covered sample albedo, antialiased screen grayscale error (analytic diffuse + narrow Blinn highlight), normal vector error, specular-only error, depth and silhouette mismatch. Not physical PBR/actual engine pixels. Locked border makes these planar silhouette checks a meaningful parity control but **not** hard-surface external outline simplification evidence. Real closed and multi-chart surfaces outside initial certificate.

## Results

Primary 2,400 generated LOD rows (4 geometry types ×4 UV charts ×2 phases ×5 materials ×5 modes ×3 levels; each evaluated in 3 views). Each mode target exact same triangle count. Planar nonaffine directional subset 54 matched pairs:
| mode | mean texture RMSE | mean screen RMSE | depth/normal/spec/silhouette deviation |
|---|---:|---:|---|
| Godot baseline | .036167 | .018161 | zero |
| UV1 | .019920 | .009838 | zero |
| UV4 | .020277 | .010009 | zero |
| UV8 | .020219 | .009985 | zero |
| directional UV4 | .014554 | .007127 | zero |
All54 candidate screen errors smaller than each comparator. Mean screen reduction60.8% vs Godot and27.6% vs best isotropic. Curved controls often worsen specular/normal/depth and sometimes silhouette despite average albedo gains; e.g. curved warped directional mean spec RMSE .031678 baseline→.033046 candidate. Affine UV controls show no global benefit, constant texture remains exact color, crossing controls mode4 does not improve isotropic4. **HOLD global use.**

Independent held-out 1,800 planar LOD rows: phases3–8, stripe angle and frequency changed (3–13 cycles), material covariance estimated solely from finite difference samples. 162 nonaffine directional cases, equal actual triangle counts all modes. Mean texture RMSE .04197482→.01885343, mean screen RMSE .01967284→.00863208 (56.12% lower). Best isotropic UV1 mean screen .01158739 (25.50% improvement); candidate 162/162 lower screen error than baseline, UV1 and UV4; 161/162 lower vs UV8, one worse. Zero geometry/normal/spec/silhouette error changes. All affine, crossing, constant controls reported in results. No blanket Pareto guarantee vs all alternative weights.

## Important runtime selection and workload

Actual `servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp:1220–1248` uses distance from camera to transformed AABB (or1 for ortho) and model scale×LOD bias. `storage_rd/mesh_storage.h::mesh_surface_get_lod` loops levels until edge_length×model scale/distance threshold > screen threshold. `core/math/projection.cpp:1005–1010` projection multiplier 2/columns[0][0]; `renderer_viewport.cpp:334` threshold normalized by viewport width; viewport default1 pixel. Thus added UV metric inflates edge_length and can cause **finer** LOD selection at larger projected size, not just rearrange triangles for free.

For identity scale/bias, ortho world width2.75, same held-out nonaffine stripe charts, actual scalar selection at48px output all modes choose256 triangles and measured improvement holds at equal work. Simulated selection (no higher-resolution rendering) average triangle counts:
| viewport width | Godot | UV1 | UV4 | UV8 | directional4 |
|---:|---:|---:|---:|---:|---:|
|48|256|256|256|256|256|
|96|256|256|256|355.6|256|
|192|256|256|355.6|512|331.9|
|512|256|284.4|512|853.3|512|
|1080|256|483.6|853.3|1365.3|749.0|
|1920|256|512|1365.3|2048|1043.0|
So this is mainly a material quality improvement, same triangle budget at matched levels, possible quality-for-cost at near camera. Cannot claim FPS gains. If adopting, retain original geometric error and separate opt-in material fidelity metadata/threshold with independently calibrated appearance and geometry checks; don't pretend an appearance weight is a geometric unit or bypass actual screen-selection controls. Offline import arithmetic timed but nonisolated and not a runtime frame cost.

## Planar overlay fidelity bound (third independent held-out suite)

For an exactly planar chart, both original and simplified UV maps are piecewise affine in physical chart coordinates; usual perspective-correct barycentrics also recover the physical plane interpolation. Overlay original and simplified triangles; each nonempty intersection is convex. On this polygon, signed projected UV residual aᵀ(U−U') is affine, so absolute maximum occurs at an overlay vertex. Vertices are contained original/simplified triangle corners or edge intersections. Enumerating them gives an ideal-arithmetic global residual bound E; for known texture T=f(aᵀU), with derivative magnitude≤L, global |T(U)−T(U')|≤L E (cap by range). For sinusoid L=.44·2π·frequency. General anisotropic G is a small-error heuristic, **not** a universal Lipschitz bound on arbitrary textured materials. The overlay bound captures exact directional structure for this specialist and can reject badly simplified candidates.

Independent phases9–11, new directions/frequencies, 270 cases (54 levels per mode, 512/256 triangle levels). Integer grid orientation and segment-intersection predicates exact int64 in this bounded fixture; actual UV interpolation/max evaluated long double at rational intersection coordinates, with numerical tolerance for sampled checks. All triangles positive oriented and exact sum area=2048 (grid area×2), but signed area by itself isn't a full manifold/no-overlap proof; production must verify matching cover and boundary, use exact/outward arithmetic and topology/complexity guards. All270 cases passed validity check, zero observed texture errors above bound (+1e−6). Candidate mean directional sup residual .0197278→.0075348 (61.8% lower vs base) and texture Lipschitz bound .3817594→.1566912. Bound better54/54 vs Godot; better than every isotropic comparator46/54, hence fallback on the other8. Actual max sampled texture error also better54/54 vs Godot. Full UV norm worse than isotropic methods on many cases (candidate mean .01717 vs iso~.0119), demonstrating intentional tradeoff along insensitive direction. **Do not admit unknown/overridden multi-use materials, normals/roughness maps, alpha, triplanar/world textures, anisotropic/mip filtering interactions, animated/deformed UV, UV2/lightmap or material changes.** The same-mip continuous albedo bound doesn't include changed UV derivatives/mip choice. A texture with small but nonzero secondary gradient requires an explicit outward bound including residual along both axes, not a blind rank-one assumption.

## Implementation recommendation for Claude (research handoff, no patch)

1. Offline opt-in prototype of candidate LOD index sets only, keep exact existing source comparator per surface. Strict gate: static duplicate-free planar chart, closed nonoverlap coverage/boundary equivalence, finite data, constant normals/material chart, exactly known texture and actual sampler/transform revision; chart monotonic topology/UV orientation and finite geometric attributes. Refuse any other path or use original LOD. Explicitly prebudget UV overlay pair/intersection visits and robust clipping: naïve all-pair expensive; grid/BVH broadphase then certify every intersected region, use exact/widened arithmetic. No unsupported chart accepted by sampling.
2. Compare directional and isotropic candidate LODs using same triangle counts; select only better certified directional error and unchanged geometry/normals, no topology regressions. Keep original LOD metadata on original fallback. Need actual screenshot quality across changing mip/anisotropic footprints with authored texture sample, distinct LOD transitions, oblique perspective, rapid movement, TAA and no-TAA, realistic painted surfaces. If texture is constant/affine or isotropic, existing strong path wins or use baseline. Nonaffine planar stripe is the tested niche, not all geometry.
3. Matched native renderer builds: actual LOD levels and triangles, same viewport projection/model/LOD bias, visual reference full-resolution and old LOD at equal triangle count AND actual source selection. Test resize and 48–1920 effective projected scales, visible/depth/shadow/normal buffers, artist material overrides and texture revision; disable candidate on material mismatch. No alpha/specular/normal-map or skinned claims. Assess total CPU import time and memory of extra candidate/certificate; runtime CPU/GPU main/depth/shadow frame p50/p95, not index count alone. Use actual authorized crowded scenes where many painted walls/trim reuse a material; compare eligibility fraction. No automatic global switch or high fidelity guarantee before these true visual tests.

## Reproduce

From exact base repository in disposable scratch with existing licensed meshoptimizer sources, compile each original fixture against vendored source:
```
g++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wno-misleading-indentation -I thirdparty/meshoptimizer mathdot/research/material-directional-lod-certificate/witness.cpp thirdparty/meshoptimizer/simplifier.cpp thirdparty/meshoptimizer/allocator.cpp -o witness
./witness > results.csv
# repeat for heldout.cpp -> heldout.csv and overlay.cpp -> overlay.csv
python mathdot/research/material-directional-lod-certificate/summarize.py > summary.json
```
Do not compare host import timing bytes; `summary.json` includes stable metric hashes excluding import_ms plus numerical aggregates. Actual GPU/engine and authors’ art not tested. 
