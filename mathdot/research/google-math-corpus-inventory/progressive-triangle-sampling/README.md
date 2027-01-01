# Quasi-uniform triangle area sampling: measured conditional benefit, no generic replacement

Source: [Xu & Goda, arXiv:2511.07909v2](https://arxiv.org/abs/2511.07909v2), formalized source pinned in P2 batch3. `TriangularVanDerCorput.lean` blob 81b1da6f97044c2e08229d5d97fd75c39d08bec0, lines 47,125,140,982,1115. Corrected formula: partial mesh ratio bound depends on maximum median, longest side/area and shortest side, not the printed false min or exact arbitrary-shape separation rescale. Equilateral complete prefixes have ratio 2. Native actual Mathdot `core/math/face3.cpp:123–132` blob 6a21056093a60f48f8f6d9f27350d8e357cb212a samples uniform triangle by sorting two independent uniform variates. It is a **random point API**, not a quadrature API; modifying its randomness would be wrong. No native area-light integral workload established.

## Methods
- Native IID sorted samples (same distribution, JS RNG, not native timing).
- Digital shifted 2D Sobol via Gray code and direction recurrence, fold square to triangle.
- Independently shifted R2 irrational 2D sequence, fold square.
- Source deterministic base-4 recursive triangle subdivision (centroid sequence). At 4^k this is identical to ordinary uniform subtriangle centroid quadrature, a standard deterministic baseline; *not* a newly invented midpoint rule. At other counts prefix is progressive, one point per region for completed levels.
- Randomized variant: four common independent uniform base-4 XOR digits, per-sample uniform IID tail inside selected subtriangle. This yields marginal uniform distribution in ideal exact random arithmetic for N<=256, and preserves one point per depth-4 cell at full N=256. Different randomizations correlated within one prefix, so empirical replicate RMSE, not independent sample variance formula. JS RNG finite precision, no cryptographic/production independence claim. 
- Equal-cell uniform jittered stratification when N=4^k (same-count); omitted otherwise rather than spending a different sample budget.

All candidates use equal integrand evaluations. Digit construction O(log N) centroid (max 4 steps here), random shift 4 transforms+2 draws/sample, native 2 draws and compare, R2 two arithmetic progressions/fold, Sobol O(log N) reference implementation can be optimized incrementally. No native time measured. Deterministic full centroid arrays can be cached; not necessarily appropriate for every material or shadow.

## Experiment
Independent design/heldout PRNG seeds. 4 triangle shapes (equilateral, right, skew, skinny); physically motivated parallel-plane area geometry term h²/(h²+dx²+dy²)² times mixed diffuse and anisotropic Gaussian lobe; variant smooth full visibility, single line occlusion, narrow slit via two opposing lines. 24 independently generated phase/orientation/receiver-height/lobe-width cases per split/shape/visibility family; each sample budget 4,8,16,25,64,100,256, 12 randomized replicate seeds. 48,384 paired trial cells, of which 24,192 heldout. Deterministic centroid repeats same estimate 12 times (4,032 unique field-budget cases overall). Numerical reference separately clips triangle to convex visible polygon then triangulates and integrates via product 48-point Gauss–Legendre; compared to 32-point result (max heldout absolute discrepancy 1.83e-7, min positive reference 0.00623946, assertions reject all-zero/invalid masks). Reference is numerical, not a certified bound. 

Heldout mean of per-shape RMSE, compare strongest conventional randomized baseline at each budget:
| family | N | deterministic centroid | shifted+jittered vdC | best conventional |
|---|---:|---:|---:|---:|
| smooth |16|0.05000|0.18275|R2 0.16058|
| smooth |64|0.01062|0.04129|Sobol 0.02162|
| smooth |256|0.00262|0.01509|Sobol 0.01236|
| edge |64|0.02574|0.04822|Sobol 0.03222|
| edge |256|0.00619|0.01767|stratified 0.01653|
| slit |4|0.39968|0.36144|IID 0.34521|
| slit |64|0.02619|0.06339|Sobol 0.03854|
| slit |256|0.01204|0.02122|R2 0.01753|

Deterministic centroid wins 71/84 shape/family/budget heldout cells relative to best randomized comparator, loses 13; worst 1.64x RMSE. This is a biased quadrature comparison, not a variance reduction claim. Randomized vdC wins only 18/84 and loses 66, worst 2.58x. The deterministic complete-prefix midpoint is standard and generally the strongest on this smooth workload. A fixed sharp slit placed between centroid x coordinates on right triangle misses every sample despite exact positive constant-integrand area fraction 0.05556, 0.01389, 0.02083, 0.0008681 at n=4,16,64,256 respectively; deterministic estimators are not unbiased and analytic worst-case visibility counterexample remains even with excellent coverage.

Coverage diagnostic uses 96-grid approximation to fill distance and exhaustive pairwise separation, not exact covering bound: equilateral all full-prefix ratios ~2; right ~3.162; skew ~7.574; skinny n=4 ~9.994, n>=16 ~46.297. Matches need for corrected shape-sensitive theorem, not a guarantee of integration performance.

**Disposition HOLD** for generic sampling, native random API and stochastic lighting; randomized version loses strong baselines. Deterministic centroid/cell quadrature is useful in controlled explicitly smooth authored single-triangle offline integration, and its progressive prefix is a useful option for adaptive error estimates only with validated integrand regularity, not visibility. No native engine edits, image comparison, GPU result, user PC, or production changes. Re-run `node witness.js`; results JSON reports all per-group stats and exact analytic slit counterexamples.
