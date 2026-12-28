# Planar-chart UV deviation audit for mesh LODs — research / HOLD

Base d867903a0197699fd03167294920397d8cf4e476. Research only, no mesh optimizer/importer/renderer changes, no private assets. The synthetic experiment is independently implemented, not a run or reproduction of Meshoptimizer. Native ImporterMesh dump generator and analyzer are provided for separate actual validation.

## Primary research and source question

Garland & Heckbert, *Simplifying Surfaces with Color and Texture using Quadric Error Metrics*, 1998, [DOI 10.1109/VISUAL.1998.745312](https://doi.org/10.1109/VISUAL.1998.745312), [author paper](https://publications.ri.cmu.edu/storage/publications/pub_files/pub2/garland_michael_1998_1/garland_michael_1998_1.pdf). Cohen, Olano & Manocha, *Appearance-Preserving Simplification*, 1998, [DOI 10.1145/280814.280832](https://doi.org/10.1145/280814.280832), [author paper](https://gamma-web.iacs.umd.edu/APS/APS.pdf). Cohen et al., *Simplification Envelopes*, 1996, [DOI 10.1145/237170.237220](https://doi.org/10.1145/237170.237220), [author paper](https://www.cs.umd.edu/~varshney/papers/simp_env.pdf). The existing literature already establishes attribute-aware QEM, texture slippage and error-envelope ideas; this is a narrow planar-chart audit/test specialization, not a novelty claim.

Mathdot/Godot `scene/resources/3d/importer_mesh.cpp:570–847`: processes surfaces separately. :669–675 checks UV/UV2 proximity when merging vertices along with normals/tangent sign/color, :775–776 locks geometric borders (material subset boundaries), :725–755 supplies **six attribute channels only (normal + RGB color)** to simplifier. UV/UV2 interpolation error is absent from this metric; :789–801 passes no explicit vertex lock array, with standard simplifier topology restrictions/border flags. :830–839 remaps LOD indices to the original vertices and records scaled accumulated simplified error as LOD distance; :815 monotonic error heuristic. `modules/meshoptimizer/register_types.cpp:44–46` binds native Meshoptimizer functions. `thirdparty/meshoptimizer/meshoptimizer.h:468–485,520–541` documents options and attribute weighting. `servers/rendering/renderer_rd/forward_clustered/render_forward_clustered.cpp:1244–1246` uses stored screen mesh LOD threshold and scale/distance. This is a source-backed missing metric, not a claim that seams are generally broken or actual native result is poor. Interior UV mapping can vary even with exactly flat geometry, constant normals/color and preserved seam topology.

## Mathematical audit

On a verified common planar chart domain, old and candidate UV maps are piecewise affine functions of the same position (projected chart point). Intersect the triangulations. On each convex intersection polygon their UV difference is affine. A convex norm, including anisotropically texture-resolution-scaled Euclidean norm, attains its maximum at some polygon vertex; therefore evaluate original vertices, candidate vertices and edge intersections via polygon clipping. This detects slippage that comparing only existing vertices misses. Integrate squared difference over triangle fan of intersection polygon exactly in ideal arithmetic: for vertex differences d0,d1,d2, mean squared norm = (sum |di|² + sum pairwise dot(di,dj))/6. Area-weight to RMS. This code uses 1024² texel scale. These are deviations against **the original triangulation interpolant**, not a continuous analytic UV function, not physical screen pixels, not a color difference. Texture content, texture filtering, distance and anisotropy can affect perceptual relevance.

Only common exactly planar, single-valued geometry charts within confirmed domain. Arbitrary nonplanar, overlap, folds, ambiguous seam assignments, topology changes, differing material labels or missing data: refuse rather than claim a bound. For synthetic rectangular tilings the domain is constructed by design. Generic native analyzer additionally checks positive orientation, all projected vertices in rectangle, total triangle area and positive-area pairwise overlap before overlay. Floating tolerances (EPS 1e-10, total area tolerance 1e-7, overlap area tolerance 1e-8 in normalized rectangle); not formal robust predicates, only a numerical source-specific audit. Area equality alone insufficient: duplicate one triangle and omit equal-area neighbor fools area-only test, explicit overlap guard rejects. Actual 3D engine LODs generally outside narrow planar audit. A production arbitrary-mesh certificate requires robust predicates/correspondence and spatial acceleration, not this O(T²) prototype.

## Reproduce synthetic experiment

```sh
node fixture.mjs > rerun.json
node guard_negatives.mjs
```

Exact V8-tested bodies wrapped for Node, no dependencies. `results.json` contains full actual V8 results, including per-case metrics and analyzer unit controls.

200 independent 32² chart cases, 5 families ×40; original 2048 triangles. Split into 16 fixed 8×8 blocks. Coarse block fan from existing center to all 32 existing boundary vertices (32 triangles); fine original 128/block. Both methods retain all block boundaries (stronger than normal outer-border lock) and exactly 8 fine blocks -> 1280 triangles. Geometry-only baseline regular checker refinement independent of UV (on planar geometry all candidates have identical geometry, no UV ranking); UV-aware choose the 8 largest exact maximum texel deviations to refine. No native meshopt run, no claim that the geometry-only baseline matches its chosen connectivity. Separate 1-texel guard refines all blocks failing certificate instead of promising a fixed budget.

3200 overlays, 102400 independent random sampled chart positions, **zero sampled bound violations**, max area disagreement 4.27e-14, protected split-chart seam error 0.

| Family | Equal-budget mean max texel error regular→UV-aware | RMS regular→UV-aware | ≤1 texel passes out of40 | Guard triangles mean |
|---|---:|---:|---:|---:|
| Affine | numerical zero→zero | zero→zero |40→40|512|
| Localized warp |4.29882→.16526|.32916→.01079|0→39|953.6|
| Smooth wave |9.34193→7.79304|1.58348→1.26709|0→0|2048|
| High frequency |17.05794→15.57963|3.42812→3.20128|0→0|2048|
| Split-chart seam |5.24433→.23928|.40444→.01596|0→36|984.8|

No max-channel worse at equal budget (by construction of independent block minimax choice), RMS **worsens 2/40 smooth and 10/40 high-frequency cases**; this is not a universal visual metric win. The certified 1-texel guard preserves the entire original mesh in high-frequency and smooth-wave controls. Diagonal flip with all four corner UVs exact, same geometry: overlay intersection error153.6 texels vs vertex-only zero. Other synthetic coarse candidates' vertex-only max understates actual bound by up to2.2734 texels. Hole area0.5 vs1 rejects. Wrong seam-side UV merge yields819.2 texel deviation; separate chart processing maintains seam vertices. Area-only duplicate/hole control falsely appears valid, explicit rectangular overlap guard rejects.

## Optional actual native LOD fixture / analyzer (not run by author)

Run using actual built Mathdot/Godot with meshoptimizer and ImporterMesh available:
```sh
godot --headless --path . -s dump_native_lods.gd -- /absolute/disposable/native-lods.json
node audit_native.mjs /absolute/disposable/native-lods.json
```

Generator uses synthetic 33×33 plane, same geometry/normals/indices with affine/localized/high-frequency UV, native ImporterMesh.generate_lods(60,0,[]), dumps all native LOD arrays and stored size. The generic analyzer also accepts externally produced JSON array of entries `{family,positions:[[x,y,z],...],uvs:[[u,v],...],base_indices:[...],lods:[{size,indices:[...]}]}`. It accepts exactly axis-aligned coplanar, single-chart rectangular geometry, normalizes two varying axes to unit rectangle (affine projection preserves UV overlay correspondence), rejects duplicate projected positions, malformed/zero-area triangles, winding changes, holes/overlaps; empty native LOD lists report no_lods, invalid candidate reports refuse. It outputs per LOD size, triangle count, max/RMS texel error, vertex-only max, area, one-texel threshold, index hashes for cross-family comparison. Native sizes are not directly comparable to UV texel error (different units). Analyzer unit fixtures: flip accepted error153.6, duplicate/hole/empty LOD rejected, no_lods explicitly, nonplanar refused. Actual native fixture and analyzer on engine output **not run by this lane**.

HOLD: require actual Godot/Mathdot native synthetic LOD result, then an independently authored eligible planar chart and real render/motion minification before any import change. Consider a conservative offline guard/asset helper first, not a universal UV weight or LOD disable. No changes to default generation, engine, PR, or production workload. 
