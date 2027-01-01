# Review: sign-preserving near-collinear Quaternion::slerpni

Status: isolated review candidate. The asset-free C++ witness passed, but Godot's full native test suite has NOT been built or run for this branch. Do not merge until both precision builds and the native tests pass. No performance or default animation quality claim. Baseline: 29bd206883cc2b8f23103d193785ddb943f4c02f.

The existing `abs(dot)>0.9999f` branch returns the start regardless of weight. For normalized inputs a 1° rotation gives an incorrect midpoint and endpoint. Negating its destination selects a 359° non-inverted arc but the old method still freezes. Exact endpoints now preserve the caller's raw signs. The ordinary interpolation expression is unchanged at non-endpoint weights. Existing math-check error behavior is retained; outside the normalized domain the previous near-branch fallback remains.

For normalized a,b, set r=conj(a)*b, θ=atan2(norm(r.xyz),r.w) without sign flipping. The interpolated quaternion is a*[axis*sin(tθ),cos(tθ)], normalized after composition. To avoid catastrophic cancellation near opposite inputs, use four signed product sums in double precision, with explicit FMA product residuals and a bounded TwoSum expansion (up to eight terms). Scale the small vector before norm. Exact equal/opposite inputs have no resolvable great-circle axis; for exact antipodes retain the previous interior fallback, but return b at weight 1. A finite phase overflow or unresolvable underflow follows that fallback rather than choosing a new axis. These transformations assume ordinary IEEE floating point, not unsafe reassociation or flush-to-zero semantics; no claim about recovering an axis already lost by quantization.

Prior independent numerical study (BigInt dyadic oracle, 60,000 input cases across float32/float64 with ordinary and near ± paths) found compensated full-relative interpolation max physical error 9.44e-8/1.01e-15 radians respectively; ordinary path is deliberately not replaced in this candidate. Threshold hybrid ordinary-side near-negative max signed S3 error in float32 2.87e-4 rad and normalization drift 8.26e-4 are inherited from old formula. Float64 maxima 1.59e-12/3.39e-12. Those are separate numerical research results, not a native validation of this patch.

Compile the asset-free witness (its helper is identical to the candidate; minimal scalar quaternion wrapper is NOT Godot):
```sh
c++ -std=c++17 -O2 -ffp-contract=off -Wall -Wextra -Werror slerpni_near_witness.cpp -o /tmp/q32 && /tmp/q32
c++ -std=c++17 -O2 -ffp-contract=off -Wall -Wextra -Werror -DREAL_DOUBLE slerpni_near_witness.cpp -o /tmp/q64 && /tmp/q64
```
Observed: each 1,001 analytic checks passed, plus exact equal/opposite fallbacks. Max signed component-distance float32 0, float64 2.3551386880256624e-16. Witness uses simple known-axis and exactly dyadic perturbation cases; it is not randomized evidence for the entire engine. Compiler and flags above passed. Native test additions exercise signed endpoints, 1° and 359° arc, extrapolation, exact antipode fallback, quantized axis and unchanged ordinary formula. Run native tests for both real_t precisions and MATH_CHECKS configurations, check threshold/platform behavior, then benchmark near-path overhead before any claim of benefit.

References: Shoemake (1985), DOI 10.1145/325165.325242 (quaternion spherical interpolation); Ogita, Rump, Oishi (2005), DOI 10.1137/030601818 (accurate sums and dot products). Neither work implies the precise review implementation or its speed.
