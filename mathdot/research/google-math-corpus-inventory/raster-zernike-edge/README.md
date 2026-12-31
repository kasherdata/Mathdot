# Raster Zernike polynomial moments: strong row-run baseline wins

Research source [Koehl/Tillmann, arXiv:2607.11158v1](https://arxiv.org/abs/2607.11158), pinned in P2 batch 6. `EdgeIntegrand.lean` blob dc4764bedbc36930ad7964975ab8e2deb5232452, :363 polynomial, :471 degree <=n, :1422 weighted contours; `MeshAndAlgorithm.lean:987` internal raster edge cancellation exact Clenshaw–Curtis. Current Mathdot `scene/resources/bit_map.cpp` blob 05d7c9086c236f01dfe5e044dc9456b36039e3b5:51–65 alpha threshold from LA8, :524–551 opaque polygons marching+reduction. An offline diagnostic can compare source mask moments after simplification/resampling, **not** replace the bitmap/polygon creator. No actual user asset or active silhouette-comparison workload was established, synthetic QA only.

## Exact real formulation and comparators
Raster cells cover square [-0.7,0.7]² wholly inside unit disk, common axis-oriented origin and scale. Piecewise constant weights I/255; binary uses 0/255, alpha remains weighted coverage (not bitmap threshold). Complex polynomial unnormalized moment for m>=0: integrate (x-iy)^m Σ c_k (x²+y²)^k over weighted cells. Standard normalized basis has common per-mode sqrt((n+1)/pi) factor, omitted identically from all methods; no per-image renormalization, no translation/scale invariance. For homogeneous degree d=m+2k, divergence theorem gives boundary integrand divided by d+2 times x dy-y dx (polynomial). Cancel equal neighboring raster-cell contributions and merge contiguous collinear edges with same signed difference; holes orient automatically through delta. Use Gauss-Legendre order ceil((n+1)/2), polynomial exact in real arithmetic, instead of source's exact Clenshaw–Curtis. This is established calculus, not a new theorem. Compensated edge sum; direct monomial coefficient evaluation **not** numerically stable at high order. No quaternion or RGB claim.

Compare (0) strong separable x-run integration: one row scan merges equal-valued pixels, x integral from antiderivative differences, y cell moments then Cartesian polynomial coefficient combination; (1) edge cancellation and integration including both full raster scans and synthesis; (2) direct per-pixel Cartesian monomial integral accumulation; (3) pixel-center sampled polynomial (accuracy diagnostic only, not timed). All methods same input/range and 13 modes through n=12. Strong row-run uses exact real polynomial cell integrals; never compares edge exactness solely to approximate midpoint.

## Test and results
Isolated cloud x86_64 g++14.2.0 `-std=c++20 -O3 -ffp-contract=off -fno-fast-math`; no Mathdot build/PC/GPU. Nine shapes: rectangle, ellipse, ring with hole, asymmetric cutout and island, checker, seeded dense noise, quantized smooth alpha, single off-center pixel, full mask. 32²,128²,512², five seeds/order rotations: 405 full setup+output timing trials (3 methods) plus 135 midpoint diagnostics. Reference long double row-run analytic integrals (not certified) and independent 100-digit Decimal full-pixel analytic oracle for 90 high-order masks/modes (9 N32 masks ×10 modes n16..48) with exact integer factorial coefficients and rational boundaries. All raw mask bytes published for reproduction. No claim of exact floating-point or universal accuracy.
Low suite maximum absolute error vs long double ref: edge 4.05e-15, row-run 2.77e-13, direct pixel 5.02e-11, midpoint 1.77e-3. At 512² medians:
| shape | row-run ms | edge ms | direct pixel ms | edge segments |
|---|---:|---:|---:|---:|
| rectangle |0.596|2.051|7.425|4|
| ellipse |0.602|2.660|7.818|872|
| ring |0.601|3.191|9.033|1552|
| cutout |0.609|2.626|5.712|816|
| checker |1.813|414.966|9.294|524288|
| dense noise |2.733|235.702|13.142|196794|
| alpha |2.780|114.688|17.301|143356|
| single |0.581|2.346|0.228|4|
| full |0.578|2.035|17.400|4|

Edge loses strong row-run in all these medians, even rectangle with four merged boundaries because full raster scans dominate; no savings from already-known explicit polygon boundary evaluated in isolation. Dense boundaries are catastrophic. For high-order n=48, high-precision reference shows raw max double errors row-run 0.03589, edge 0.002272; long double still errors 3.33e-6 and 1.59e-6 respectively. At n32 double row-run 6.34e-8, edge 9.27e-9; high-order algebraic cancellation can create nontrivial errors despite proof of real-arithmetic exactness. A stable orthogonal recurrence and precision-aware fallback would be required. 

100-digit oracle zero-mode area discrepancy <=2e-100 for all nine masks. Rotation magnitude error <=8.9e-100 on exact 90° grid rotation. Reflection magnitude discrepancy <=1e-99 between asymmetric cutout and horizontal mirror, **IoU 0.2757**, thus magnitude-only similarity is not a faithful silhouette/perceptual identity metric; preserve signed complex phase or compare IoU/pixel coverage/full shape. No guarantee finite moments uniquely identify all shapes, and changing crop/scale invalidates otherwise comparable coordinates.

**Disposition HOLD** engine/offline raster edge optimization; exact row-run baseline faster, use it or explicitly known contour integration only if an actual QA need exists. Existing bitmap outline/IoU are simpler for topology and mirror errors. High order requires stable reference. Reproduction: `g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math witness.cpp -o witness && ./witness > results.csv`, `python3 oracle.py results.csv > oracle.json`. 
