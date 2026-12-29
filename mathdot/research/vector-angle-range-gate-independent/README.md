# Independent review of Vector3.angle_to float32 range gate

Candidate under review: `52d8ef0bbb74e018192f0f0d7df5bca5e6efe48f` (research-only strict input and post-result range screens, not engine patch). This branch independently tests its exact isolated function definitions, fresh adversarial data, FMA contraction, and selected actual old native Mathdot baseline behavior. No production edit, no PC/GPU. Review decision: **worth surgical source review for range recovery only**, not generic accuracy or automatic merge.

Source relevant blob `core/math/vector3.h` 7d8562651f0fde9b7053cc3fb07835e73fe973db, `core/math/math_funcs.h` 438521b4d2541d42f40b4bfb1998277b1052e546, verified on review and original branch. angle_to lines355–356 = atan2(cross.length,dot). signed_angle_to separately computes its own cross.length/dot and sign from cross·axis; not changing that semantic. Mathdot native probe executed existing cloud `edf98d6e890c844dd0e39c70e69ca526d1ce80a8` whose relevant blob matches; not current full matched engine. Original author had official stock cloud native baseline.

## Analysis / scope
Strict gate accepts zero or finite nonzero components in [2^-8,2^30]. Those F32 values lie on lattice 2^-31, exact products on 2^-62; rounded products and differences remain on that lattice/coarser grids. Nonzero cross squared is at least2^-124, normal, while max cross magnitude ≤2^61, square≤2^122, sum bounded. This prevents range over/underflow of nonzero cross norms in the given model, not cancellation-to-zero nor angular accuracy. Restrictive per-component gate unnecessarily refuses ordinary axis components near zero.

Post-result gate accepts legacy computed cross squared s finite normal positive and dot d finite; under IEEE RNE without FTZ/DAZ/traps/fast-math, overflowed terms cannot combine into later finite s/d in these expressions. Individual product or cross terms may underflow despite normal final s, and F32 rounded cancellation persists. Accepted function output is the same atan2(sqrt(s),d) as legacy under matching compilation. Fallback widens finite nonzero F32 directions before cross/dot arithmetic; product of two finite F32 values fits binary64 exponent/mantissa even at extreme binary32 exponents. Does not claim all exact angular bits for arbitrary binary64 inputs, nondefault floating environment, compiler options or GPU. Trapping FE exceptions could fire while computing legacy intermediate before fallback; no trap-mode claim.

## Independent reproduction
`python generate.py cases.bin`; `g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math review.cpp -o review; ./review cases.bin`; compare `-march=native -ffp-contract=fast -fno-fast-math` on same data. g++14.2. Fixed NumPy/Python seeds. cases.bin SHA256 4d11bf5adb74d8bd42a83cba6c5bc0a8fc6bbc1c1f8746a30ddbd915e403ed23, bytes14,777,024. Python independent common F32 integer lattice exact products and dot; final double hypot/atan2 then float32 rounding. 386,786 finite nonzero pairs (raw independent component bit patterns, 1–5 ULP parallel/antiparallel perturbations, exponent transitions, exact product cancellation), 74,996 truly unsupported (signed zeros, NaN payloads/sign bits/signaling NaNs, infinities). Some nominal invalid-family random combinations are finite nonzero and are evaluated on normal oracle, not misclassified.

| metric | contraction off | FMA contraction fast |
|---|---:|---:|
| accepted post-result range gate |119,056|129,372|
| accepted post-gate bit differences vs same-build legacy|0|0|
| accepted strict bit differences|0|0|
| legacy nonfinite among finite pairs|26,543|0|
| legacy >2e−6 absolute errors|92,247|120,675|
| post gate nonfinite or >2e−6 absolute errors|0|0|
| strict gate nonfinite or >2e−6 absolute errors|0|0|
| wide direct oracle bit discrepancies (observed)|0|0|
| maximum post error|2.38419e−7|2.38419e−7|
| changed post result worse absolute than legacy|0|0|
| unsupported finite bit differences|0|0|
| unsupported finite/NaN classification difference|0|0|
| unsupported arbitrary NaN payload/sign bit differences|38,669|7,217|

NaN payload differences occur under compiler propagation and recomputing/reordering equivalent legacy arithmetic; this is not observed semantic classification change, but strict bit-parity claims must exclude arbitrary NaN payload/sign. Original author's eight canonical controls not contradicted. Negative signed-zero dot with atan2(+0,−0) yields π, preserved in tested finite unsupported outputs. If preserving arbitrary NaN payload is required, need explicit contract and compiler-specific validation rather than assuming branch recomputation guarantees bit identity. FMA contraction changes underlying legacy rounding and can change path decisions; accepted parity tested within each compilation, not across different builds.

Counterexamples:
- Ordinary complete product cancellation a=(1+2^-23,1,0), b=(1,1−2^-23,0). Exact cross z=−2^-46, true angle≈7.10543e−15. Non-FMA legacy and actual old Mathdot return0. Post gate refuses s=0 and widens, changing ordinary input bits intentionally. Strict gate accepts and preserves zero. FMA may retain cancellation residue; no blanket ordinary-bit-parity claim.
- Accepted near-parallel case independent bit witness a=[800928701,2948345267,791827558], b=[1614623678,3762040244,1605522535]. Exact angle1.427605589e−9; actual native angle2.467345439e−8. Relative error |error|/exact≈16.28, tiny absolute. Under FMA independent accepted set had example up to79.82× relative error (different witness, tiny absolute). These disprove any relative-accuracy claim; no observed accepted output >2e−6 absolute error.
- Tiny orthogonal vectors consisting of represented minimum positive subnormal components on different axes: actual Mathdot angle0 despite exact π/2. Post gate should recover via wide direct under standard non-FTZ/DAZ; no matched patched native test.
- Native signed_angle_to on same tiny/near-cancel inputs has its own legacy behavior, including possible ± sign; deliberately out of scope for this unsigned correction. Do not route signed method through changed unsigned method without separate sign stability/compatibility proof.

## Actual native selected controls
`mathdot --headless --path native_fixture --script res://probe.gd`. Actual edf98d6e8 logs included: ordinary cancellation unsigned0, tiny orthogonal unsigned0, huge orthogonal unsignedπ/2 (legacy may already give right finite atan2 of infinite cross, gate still refuses), +/- infinity and mixed NaN controls retained their observed classifications, negative-zero unsignedπ, selected near-parallel values. No engine patch or modified native candidate. All broad arithmetic tests standalone C++20. 

## Recommendation
Post-result risk gate remains attractive relative to strict input range check: preserve accepted bit behavior in matching build, widen only on range-failure/zero cross, restore observed catastrophic magnitude errors. It intentionally can improve ordinary tiny cancellation angles when the guard refuses, so not a literal all-ordinary bit preserving change. No guarantee of relative angular accuracy; optional explicit robust method preferable for callers that need high-accuracy tiny angles. Before source integration independently review actual Math::atan2/cross/dot expression and build flags, F32-only scope, invalid fallback/signed-zero contract, no unintended signed-angle change, actual matched current native regression and performance. No automatic core patch, no PC.