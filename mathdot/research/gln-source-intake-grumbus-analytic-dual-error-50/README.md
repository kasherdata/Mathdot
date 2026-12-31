# GLn source-only screen: analytic value and derivative error

Prior canonical count 2502, commit 3f0f7cf846f51fd7f668aa2cafc29732eb8c530a. Upstream constantterm/gln exact commit 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. 80 pinned file bodies retrieved and blob-matched, 50 path-disjoint selected mathematical modules, 98 selected proof body anchors, 15,948 LF-split lines in selected retrieved files. These are selected excerpts, not all lines audited or proof validation. No Lean or upstream code executed. Fingerprints are FNV1a over UTF-16 code units. Lexical markers include comments and are not proof status.

## Actual source

* [CauchyEstimate.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Motives/AbelianVarieties/Shtukas/Abelian/Curves/PeakedTheta/CauchyEstimate.lean#L7-L24), blob b903ab37c307a1001285dde4a2469f2e3d4a9624. The proof identifies formal power-series coefficients with the analytic derivatives, invokes a sphere derivative bound, divides by the factorial and rewrites the exponential-radius factor. It explicitly assumes complex differentiability on the disk and a bound there. A second lemma obtains existence of a bound by continuity on the compact disk (not an efficient numerical estimate).
* BoundedSpan.lean L15–28 uses finite-dimensional span, a finite selected basis and a bounded preimage norm to represent all bounded values. GaussianSequences.lean and GaussianTail.lean address clipping/grid approximation and smooth tail behavior. Other files cover exact operator and analytic bounds.

## Independent finite analogue: simultaneous value/derivative segment admission

For a known authored analytic scalar response f(x) with complex extension holomorphic on a neighborhood of |z−c|≤R and independently certified |f(z)|≤M, let p_n be its degree-n Taylor polynomial at c. For x in |x−c|≤r<R, q=r/R, Cauchy's coefficient bound and geometric summation give

|f−p_n| ≤ M q^(n+1)/(1−q),

|f'−p_n'| ≤ (M/R) q^n[(n+1)−nq]/(1−q)^2.

The derivative formula follows by differentiating the absolute geometric tail inside its radius. At r=0 take the continuous limiting expression; n=0 derivative bound M/R. For coefficients encoded as approximations with independent absolute errors δ_k, add Σ δ_k r^k to the value bound and Σ_{k≥1} k δ_k r^(k−1) to the derivative bound. Prefer scaled coordinate (x−c)/R and stored scaled coefficients for numerical conditioning; still account for evaluation rounding.

Conditional use: offline table compression for a *known analytic* one-dimensional material or numerical response where both signal and slope matter (e.g. differentiable parameter interpolation, controlled changes in a known optical transfer). One may select larger local subintervals where a singularity-distance and complex amplitude bound permit a low-degree polynomial meeting both budgets. Example analytic reciprocal f(z)=1/(a+z) has M≤1/(|a+c|−R) when R<|a+c|, but ordinary reciprocal evaluation is stronger than approximating this one isolated function. Near poles the radius shrinks and bounds refuse. No inference from samples, no claim that visibility, clamped BRDF, piecewise alpha masks, Fresnel branch transitions, arbitrary texture lookups or real game image histories are holomorphic. Positive conservation requires separate proof; polynomial error alone cannot enforce it.

Strong conventional baseline local Chebyshev/minimax rational approximants, uniform/adaptive hardware LUT, native analytic expression, fitted polynomials with actual dense derivative/error test. Taylor centers/scales and coefficient storage and dispatch may increase costs; derivative bounds can be conservative. HOLD unless a specific broad response table and actual gameplay-visible/byte advantage against those controls emerge. No implementation, hardware performance or upstream proof claims.

Coordination refresh: Mathdot main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; failed results c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board 2d14e92e0778077b47344d749868113749e1262f. Independent research-only branch. No PC or claimed source edits.
