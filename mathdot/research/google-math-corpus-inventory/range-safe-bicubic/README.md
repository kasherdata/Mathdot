# Selective range-safe C1 bicubic reconstruction for scalar material channels

Research-only offline resampling. Keep native cubic as default.

## Primary sources and reading
Pinned [Google PaperLib](https://github.com/google-deepmind/formal-papers/tree/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib) (formal library, not independently built):
- [CatmullRomSpline/BezierConversion.lean:142,396](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/Approximation/CatmullRomSpline/BezierConversion.lean#L142) cubic control convex hull and exact endpoint/tangent conversion.
- [BicubicBezier.lean:124,131](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/Approximation/BicubicBezier.lean#L124) Bernstein weights nonnegative on [0,1] and partition unity; product gives convex hull for 2D patch.
- [CubicConvolution.lean:126–136](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/Approximation/CubicConvolution.lean#L126) Keys compact cubic kernel; original theory [Keys, Cubic convolution interpolation for digital image processing (1981)](https://doi.org/10.1109/TASSP.1981.1163711).
- [BezierBlossom/SubdivisionConvergence.lean:719](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/Approximation/BezierBlossom/SubdivisionConvergence.lean#L719) strict-positive trivariate controls under sufficiently fine subdivision (strict margin important; ours uses finite subdivision, not completeness).
- BSplineInsertion.lean:226–243 verified convex-combination bounds read, defer NURBS authoring; no new knot insertion method.
Actual [Mathdot Image::_bicubic_interp_kernel at core/io/image.cpp:903–914](https://github.com/kasherdata/Mathdot/blob/4226ef5e03c296bb64f6094bb88c649416e9660c/core/io/image.cpp#L903) uses Keys a=-0.5. The witness models periodic upsampling (not all native image clamp/boundary or scale-aware downsampling details).

## Construction
For scalar f∈[0,1] at each texel, central differenced derivatives dx, dy, dxy give tensor Catmull-Rom bicubic Hermite. Define v=(dx/3,dy/3,dxy/9). In each incident patch, four Bernstein controls contributed by that texel are f, f+sx*v0, f+sy*v1, f+sx*v0+sy*v1+sx*sy*v2, where sx,sy∈{-1,+1} correspond to corner and interior direction. Convex hull of tensor Bernstein guarantees entire patch stays in [0,1] if these controls do. Control constraints at a shared vertex are eight linear directions with two-sided inequalities (including redundant sign directions). Zero derivatives always feasible. Use simple uniform tangent scaling or Euclidean projection of v through Dykstra halfspace algorithm (60-sweep limit, recheck, uniform fallback). This is not globally optimal image reconstruction; objective only proximity of those scaled derivatives. A shared adjusted vertex supplies the *same* values and first/mixed derivatives to its incident patches, guaranteeing C1 in ideal arithmetic, unlike independent cell-wise blend factors which may introduce edge discontinuities.

Raw control hull can include overshoots even when actual patch stays in legal interval. Selective repair: certify raw patch via recursive de Casteljau subdivision up to depth4; accept entire patch only if all resulting controls in range. For any unresolved/out-of-range patch activate its four vertices and use their feasible projected derivatives globally. Check ALL patches again because changed neighboring derivatives may alter previously safe patches. Activation monotonically grows; if stalled, all-vertex feasible projection fallback. In ideal arithmetic all-active projected patch controls satisfy range. Empirical binary64 implementation accepts 2e-14 numerical tolerance, does not pretend interval-certified outward arithmetic. Float32 inputs, binary64 processing, no native/GPU parity. Original application is combining selective subdivision certification + shared tangent repair + revalidation, not the classical spline/convex hull result itself.

## Witness
`node experiment.js > results.json`. Seven analytic periodic texture classes ×16 seeds =112 16x16 float32 source maps. 25 separately jittered subpixel samples per cell =716,800 total. Baselines: raw Catmull-Rom, per-sample clamp, bilinear, separable PCHIP (harmonic monotone slopes), global tangent scale, per-vertex uniform scale, per-vertex always-projected, selective projection. Truth defined by original analytic function, not unavailable high-res photographic data. Every method uses same samples. Lower RMSE better:

| family | raw | clamp | PCHIP | all projected | selective |
|---|---:|---:|---:|---:|---:|
| smooth |.000173|.000173|.001229|.000173|.000173|
| saturated sine |.000419|.000419|.002816|.001147|.000419|
| soft edges |.023072|.022774|.020954|.019780|.020066|
| binary hard edges |.206848|.203634|.206307|.208990|.208990|
| spots |.006868|.006859|.009708|.006765|.006806|
| near Nyquist |.120995|.120995|.144772|.121172|.120995|
| clipped smooth |.006531|.005966|.006977|.005917|.005917|

Raw cubic 119,170 samples outside [0,1] (1e-12 detection slack), worst excursion .154652. All feasible constrained approaches, PCHIP and ordinary clamp had zero observed excursions; selective zero control check violations, zero value and first-gradient differences at all tested seams, including wrapped edges. Four malformed/out-of-range input channels refused. Selective preserved raw everywhere in saturated sine and near-Nyquist cases where unconditional hull projection needlessly reduced fidelity. Soft edge selective improves RMSE 13.0% over raw, 11.9% over clamp; hard edge clamp beats all C1 variants (selective 2.63% higher RMSE), and near-Nyquist huge unavoidable error remains. No claim of invented high-frequency detail.

Cost and conditions: 28,672 base cells, 94,828 subdivision net visits (~3.3/cell), 11,903 vertex activations (includes already feasible neighbors), zero failed selective passes; full projected preprocessing 2,526,816 halfspace visits across suite. The witness eagerly computes all projected derivatives for baselines, not optimized lazy runtime. Offline only; once prepared, evaluation same cubic degree but requires derivatives or controls rather than ordinary raw texel fetches. No FPS claim. Existing clamp cheap and competitive; choose explicitly authored smooth bounded scalar maps when C1 continuity or physical range matters, not binary masks, HDR emissive color, normalized vector normal maps, or near-Nyquist restoration. Need real texture and native fp precision/roundoff tests, atlas boundary/nonperiodic conditions and memory comparison before any implementation.

## PaperLib coverage
Exact tree inventory for five useful categories in `../paperlib-index/`: Dynamics 1364, Geometry 2321, LinearAlgebra 1058, NumericalAnalysis 1317, Optimization 1858, total 7918 files, all five recursive tree responses untruncated. Index records blob SHA, size and read disposition. Other top-level paths explicitly not recursively indexed yet. Five modules' selected statements were read, not all files.
