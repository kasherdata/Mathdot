# Independent challenge: certified bilinear displacement versus established right-triangulated adaptive terrain

2026-12-30. Research only. Recommendation: **HOLD the new quadtree center-fan layout**; retain the independently confirmed continuous heightfield error certificate as an optional offline postcondition on existing adaptive mesh generation. No runtime, PC, GPU, main, board or ledger edits. Base review commit 2e7c151e9686b4da8de2a2ac0ab637fc6c88ebb9; parent witness blob c0d7adc96e8fd95ac1297e6fc594958afacdd486.

## Independent mathematics and topology

Parent residual theorem is correct: h minus the affine face is bilinear minus affine on a clipped cell. Hessian eigenvalues ±mixed coefficient exclude a strict interior extreme, except affine/constant degeneracy which reduces to boundary. Along any clipped edge, coefficient of t² is mixed height difference times ΔxΔy, so endpoints plus the in-range stationary point suffice. I independently generate each clipped convex polygon by collecting contained cell corners, contained triangle vertices, and explicit triangle-edge/grid-line intersections, sorting around centroid. Direct mixed coefficient (rather than parent midpoint reconstruction) supplies the edge quadratic. Across the same 12 field/tolerance cases, all parent meshes have area 1024, correct boundary/interior edge incidence, no measured height violations, independent maximum difference 1.81e-16. These are F64 numerical tests with intersection tolerances; exact rational or outward rounding is still required before claiming a production certificate. The one-cell simple bound follows because barycentric interpolation error of xy is covariance of a finite distribution on the vertices; Cauchy–Schwarz and range variance ≤range²/4 yield |mixed|ΔxΔy/4.

Screen bound also algebraically correct: difference of two perspective ratios for the same planar parameter and fixed displacement direction n is δ(n_x Z−X n_z)/(Z(Z+δ n_z)). Both positive depths must be bounded below, and appropriate coordinates above. This is a corresponding-point position bound in the pinhole projection, not a guarantee of pixel coverage, matching visible surface, normals, shadows, temporal stability, or silhouette at occlusion boundaries. Unbounded perspective near plane, arbitrary curved base/displacement field, and differing geometry/height seams refuse. Topological watertightness in each tested patch follows from matching edge subdivision and conforming splits, not merely shared edge counts; cross-chart world-space seam equivalence still needs separate validation.

## Strong established comparator

[ROAM terrain paper](https://www.cognigraph.com/ROAM_homepage/) and [Mapbox MARTINI RTIN](https://github.com/mapbox/martini) already establish right-triangulated hierarchical terrain reduction. [Mapbox Delatin](https://github.com/mapbox/delatin) also provides greedy Delaunay adaptation from Garland/Heckbert. No claim to invent them or reproduce their code. Independent implementation starts with 2 right isosceles triangles, bisects longest edge, recursively bisects incompatible base neighbor until diamond can split, updates explicit edge map, and uses same continuous residual tolerance on all resulting triangles. It supports subtexel dyadic vertices and refuses at finite max depth. Not actual vendored meshoptimizer, exact RTIN production library benchmark, nor optimal arbitrary-TIN simplifier.

All 12 RTIN meshes satisfied same continuous F64 witness, area, incidence check. Counts equal in 2/12, lower in 10/12 at same target height tolerance:

|field|tol|parent fan|RTIN|
|---|---:|---:|---:|
|smooth|0.035|64|64|
|smooth|0.012|256|256|
|smooth|0.004|1024|704|
|localized|0.035|502|183|
|localized|0.012|1148|433|
|localized|0.004|1726|872|
|ridge|0.035|1392|538|
|ridge|0.012|1910|1066|
|ridge|0.004|3493|2708|
|busy|0.035|3798|1950|
|busy|0.012|4352|3642|
|busy|0.004|11676|11656|

Fan and RTIN can terminate at different actual maximum heights; equal tolerance is not equal actual error or equal cost. The parent sample-only total was separately corrected in its README. RTIN exact residual evaluation count ranges 126–23,310, not runtime CPU benchmark or FPS.

## Independent CPU appearance test

Software triangle raster at 220×156, orthographic .23/.8 rad elevation, z-buffer, 16 height factor relative to xy cell spacing, fixed Lambertian flat-face lighting. Fine 1/8 texel reference (131,072 triangles) is an approximation of bilinear geometry, not analytic ray tracing; no texture/normal map, perspective or temporal AA. Silhouette intersection-over-union, shading RMSE on common visible pixels. At equal .012 height tolerance RTIN reduces triangle counts (localized 433 vs 1148; ridge 1066 vs 1910), but its flat-face shading RMSE is larger. Same height tolerance is not normal/visual tolerance. At matched fan triangle budget, tightening RTIN tolerance supplies better geometry and shading:

|field/elevation|tri fan/RTIN|max height fan/RTIN|flat shading RMSE fan/RTIN|silhouette IoU fan/RTIN|
|---|---:|---:|---:|---:|
|localized 0.23|1148/1147|0.011703/0.002093|0.01966/0.01370|1.00000/1.00000|
|localized 0.8|1148/1147|0.011703/0.002093|0.01749/0.01166|1.00000/1.00000|
|ridge 0.23|1910/1908|0.009804/0.006383|0.04630/0.04044|0.98853/0.99743|
|ridge 0.8|1910/1908|0.009804/0.006383|0.04115/0.03276|0.99487/0.99909|

Comparison.svg is 2× downsampled 32-gray visualization of equal-tolerance case; metrics use full 220×156 samples (not quantized image). For real authored relief, compare actual rendered normals from matching derivatives/material as well as geometric silhouettes, shadow maps, grazing camera motion, collision policy, and perspective use. Matched-budget RTIN is a materially stronger choice here; cannot infer field-wide speed or quality from these 4 synthetic fields. Claude should test existing native meshoptimizer and Delaunay terrain simplifier before considering custom topology; exact residual guard can be used to validate any planar triangles on the original heightfield, subject to exactness and eligible geometry. No default change.

Run `node witness.mjs --svg` from this folder to reproduce metrics and visualization, reading pinned sibling parent witness. Source is independent except shared synthetic input fields, affine plane helper and parent comparator. The checker confirms the actual parent method but is not itself directed-rounded arithmetic.
