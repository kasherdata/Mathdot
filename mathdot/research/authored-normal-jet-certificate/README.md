# Certified authored-chart normal recovery via polynomial jets — research-only HOLD

Cross-disciplinary inspiration: Zienkiewicz and Zhu, finite-element superconvergent patch recovery, *International Journal for Numerical Methods in Engineering* (1992), https://doi.org/10.1002/nme.1620330702 ; Cazals and Pouget, *Estimating differential quantities using polynomial fitting of osculating jets*, CAGD 2005, https://doi.org/10.1016/j.cagd.2004.09.004 and author conference paper https://diglib.eg.org/items/162a3809-5e38-480d-9739-4c5155313fd3 ; Nelson Max, *Weights for Computing Vertex Normals from Facet Normals*, 1999, https://doi.org/10.1080/10867651.1999.10487501 . Established polynomial reproduction mathematics, original certificate and experiment, no novelty claim.

## Actual Mathdot baseline at bc882fd19804e3f04e3bfdf3ec993fae93c40a69

`scene/resources/surface_tool.cpp:1161–1210` deindexes triangles, forms face normals with `Plane`, and accumulates by smoothing group with weight ||edgeA×edgeB||/(||edgeA||²||edgeB||²) then normalizes; flat group uses face normal. This is the strong Max sphere-exact weighting, not naive unit/area averaging. `core/math/plane.h` clockwise convention reverses usual cross sign; fixture ring uses corresponding orientation. Ideal directed normal U=sum cross(edgeA,edgeB)/(||edgeA||²||edgeB||²) on a CCW projected neighbor ring (equivalent to Godot clockwise triangle fan). Main tests use independent float32 emulation of actual weight/face-normal arithmetic (not native build). Selector also accepts caller-provided actual baseline vector as exact binary64 input; when provided, fallback returns original values unchanged. Otherwise compares ideal rational Max direction. No production interpolation/normal-map or actual renderer claim.

## Conditional exact certificate

Scope only explicit single authored height chart z=f(x,y), center and neighbor x,y coordinates exact and known in chart frame, 5–32 distinct projected neighbors with one positive winding, no crease/split smoothing group, known third-partial bound M over every center-to-sample segment, known absolute height sample error ε (including center). Unknown scan/AI mesh, arbitrary orientation without exact chart, x/y uncertainty, seams, uncertain provenance, singular fit or malformed data refuse. No automatic metadata inference.

Construct rows X_i=(x_i,y_i,x_i²,x_i y_i,y_i²) from center-relative projected coordinates. Exact rational normal equations G=XᵀX, solve G^-1 via pivoted rational elimination; the first two rows W of G^-1 Xᵀ yield gradient estimate ĝ=W(z_i−z_center). In exact arithmetic no numerical conditioning loss from solving the Gram system; poorly conditioned weights inflate certified errors. Verify W X=[I₂ 0] exactly. Taylor remainder for each known sample bounded by M(|x|+|y|)^3/6 +2ε (third partials individually bounded by M; multinomial directional derivative bound). Then true gradient g belongs to exact rectangle ĝ_j ± E_j, E_j=sum_i |W_ji| remainder_i. This is finite-element derivative recovery style reasoning applied to a known chart, not point-cloud detection.

Proposed output normal is float32-rounded normalize(−ĝ_x,−ĝ_y,1). Take its exact represented vector V and baseline vector U. For any true gradient g, true normal direction W=(-g_x,-g_y,1). Compare V·W/||V|| to U·W/||U||; positive denominator ||W|| cancels in comparison. Difference is affine in g, so all four gradient-box corners suffice. No trigonometric numerical uncertainty in accept decision: compare dot signs first, then squared rational products (reverse order when both dots negative). If every corner non-worse, certificate implies no worse *angular* direction error for every true gradient consistent with bounds. Output float32 rounding included before certificate. If candidate moves <.01° from baseline, retain baseline as a separate practical anti-churn rule; this float64 test only removes candidates, not establish correctness. Bound arithmetic exact BigInt reduced rational, 8192-bit intermediate cap; unsupported inputs refuse.

## Results (CPU only)

480 seeded irregular 5–14 neighbor rings across 8 families: 420 valid, 166 selected, 254 fallback, 60 explicitly unsupported crease refused. **Zero selected angular regressions**, 97 unguarded raw quadratic-fit regressions. Mean normal angular error in degrees, float32 Max model→guarded:
- Plane ~9e−7 unchanged (anti-churn).
- Quadratic .932101→4.598e−7 (60/60 selected; max5.12308→.000001303).
- Noisy quadratic .912092→.097432 (41/60; raw fit .01617 but not universally safe).
- Near-flat cubic .763036→.013622 (60/60).
- Ordinary cubic1.116354→1.104782 (4/60).
- Sinusoid .918376→.913453 (1/60).
- Sphere .00008952 unchanged: all60 fallback, raw jet worse57; Max has an important quality advantage here.

Independent exact analytic gradient from known generated functions, stable atan2 angle measurement rather than acos near 1. Height-bound assumptions explicit; sphere/sinusoid numeric sample reference includes quantization allowance. No held-out private model, native engine accuracy or shader interpolation/lighting claim. Seven refusal controls: unknown scope, negative/NaN bound, duplicate, reversed winding, collinear, repeated winding.

**Critical nonidentifiability witness**: identical sampled ring from a quadratic and another smooth polynomial formed by adding (δ·p) ∏_i ||p−p_i||²/||p_i||². At every neighbor and center it vanishes exactly; at center gradient changes by δ. Set alternate gradient to Max direction, so its Max error is zero but candidate error2.441°. Original quadratic candidate error zero and Max2.441°. Same samples, same fitted residual, different true normals. Falsely claiming M=0 would incorrectly certify both. Thus no estimating a trusted derivative bound merely from residual, smoothing heuristics or agreement with another fit.

## Reproduce

```sh
node fixture.mjs > generated-results.json
node guard_fixture.mjs > generated-guards.json
```
Standalone deterministic CPU JS; results included. API exactRing({scope:'authored-smooth-height-chart-with-bound',points,center,thirdBound,error,baselineNormal?}). Explicit metadata/provenance only. Exact proof is relative to declared chart/error assumptions, actual provided baseline direction and float32 output direction; not a proof of native sampling/normal normalization, texture tangent frame, visible shading or vertex-normal interpolation between samples. Local improvements may cancel or redistribute errors in raster interpolation.

**HOLD engine changes.** Potential offline niche: procedural height/terrain or analytically authored smooth surfaces with known derivative bound and sample errors, where no exact analytic normal is directly available (otherwise use analytic normal itself). Need actual authored chart with provenance and native baseline dump before proposing helper. Do not change generic SurfaceTool normal generation, scan/rig normals, smoothing groups or real game asset defaults.
