# GLn source intake: four-knot concavity envelope for scalar LUTs

Public source-only receipt, constantterm/gln commit `9924a353b78b2920c20fdf585ae0e302d6206451`, recursive tree `67b01c7c25b2ab0d38bded4db7c131a31dd541ce`. Canonical prior 1752 at `ceabccf875738293b40e9ef95c41c28d246cff2e`. Read 77 complete files; retained 50 pure mathematical modules, 96 actual selected proof/term body anchors, 6961 LF-split lines, all exact tree/content blob matches. Zero overlap against conservative prior tracked source set; proposed 1802 after adoption, not completion denominator. Exclusions not counted. TSV excerpt fingerprints FNV1a64 over UTF-16 code units joined by LF; exact blob SHA authoritative. Source screening only, no Lean execution or proof validation.

## Actual source

- [RelationContinuityPrice.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/RankTwo/Heights/CompleteSystems/RelationContinuityPrice.lean), blob `5509c2b2211edef094b9ab2b7fa352e81bb17342`. L7–22 obtains one small second difference of a monotone bounded concave function by comparing adjacent secants, summing their differences telescopically and pigeonhole. L26–41 bounds another model-specific relation change via second difference. Existence of one small bending cell emphatically is not uniform small curvature.
- [Equicontinuity.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Ramanujan/Automorphic/Spectrum/Equicontinuity.lean), blob `e535b8c549fb99dd2769e08ac029c9b081702bc7`, L10–22 shows sorted values either contain a separating gap or lie within an interval bounded by count times gap threshold. L32–41 begins compact-core estimate in source-specific setting. Basic sorting/cluster logic, no compressed-data guarantee.
- MaassForms/Variety/Degree/HighPowers.lean L16–37 adds means/variance bounds under independent convolution; not used if actual filter samples correlated.

## Independent finite concavity envelope

For known authored scalar response f concave throughout [x0,x3], four true increasing knots x0<x1<x2<x3 define adjacent secants sL=(f1-f0)/(x1-x0), s=(f2-f1)/(x2-x1), sR=(f3-f2)/(x3-x2). Concavity ensures sL>=s>=sR. For any x=x1+t in central interval, h=x2-x1, chord c=f1+s*t, concavity yields c<=f(x) and two exterior secant upper lines:
```
f(x)<=min(f1+sL*t, f2-sR*(h-t)).
0<=f(x)-c<=min((sL-s)*t, (s-sR)*(h-t)).
```
The maximum of the right side is h*(sL-s)*(s-sR)/(sL-sR), bounded by h*(sL-sR)/4. For sL=sR, all three slopes equal and f is exactly the chord in central interval; avoid division. For globally convex function apply to -f. This is ordinary concavity/secant geometry, not a new theorem or directly a GLn renderer result. No second derivative or hidden samples needed if global shape premise is proved from actual authoring/analytic function. Sparse samples alone cannot certify shape.

If each decoded knot has absolute error <=eps, central decoded chord differs from true chord by <=eps for actual interpolation fraction. Use robust exterior slope difference upper bound
```
D = (sL_dec + 2*eps/(x1-x0)) - (sR_dec - 2*eps/(x3-x2)).
|f(x)-c_dec(x)| <= eps + h*D/4.
```
Here D>=0 is required by the premise; inconsistency (D<0) refuses rather than clamping away invalid metadata. If D=0, only central endpoint decode error remains. With exact authored knot values and different errors, replace 2eps by the relevant pair error sum. Include coordinate decode, sampler interpolation and rounded arithmetic separately. End intervals without exterior samples need certified endpoint derivative or explicit finer samples; unknown discontinuity, nonconcavity, near-zero spacing, chart switch and varying channel mixed shape refuse. Chord bias is one-sided before rounding only; no claim about perceptual color, physical positivity/passivity, vector directional table or unknown shader response.

Potential memory use is offline knot reduction for actually authored globally concave scalar tables (or partitioned known convex cells), e.g. monotone scalar response curves with analytic domain, then exact bounded interpolation at runtime. Offline remove knots only if the *new* neighboring exterior secants certify all new intervals; do not sum local errors incorrectly across deleted knots. Uniform native texture LUT has cheap interpolation and no index-search overhead. Strong ordinary adaptive knot LUT, monotone PCHIP/Hermite with actual derivative data, analytic direct evaluation, standard compression and uniform hardware-filtered LUT are required comparators at equal bytes/read budget. Sparse nonuniform lookup metadata/search may erase memory savings or speed, and source does not identify a broad measured workload. HOLD unless actual ordinary-first table inventory and visible game-size accuracy/memory improvement. No implementation claim; no glass-specific detour.

## Coordination

Fresh main `bf6c9467a24c384a09d6a12cf8eea650d17ce5eb`, ledger `184867dbd58008d5f5c85144749bffd0cbe3bf1d`, failed results `c7d37281d2a4489cb4f1eae6caff17fdd07e90d5`, SWARM `166528b06d233a172ccf77c65566c048a87c9843`, Cloud board `2d14e92e0778077b47344d749868113749e1262f`, unchanged before archive. Unique review-only research files, no main/PC/engine/claimed edits, prototype, proof verification, GPU or visual measurement.
