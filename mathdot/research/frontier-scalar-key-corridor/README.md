# Exact scalar linear animation-key corridor (offline, HOLD native)

**Status: independent, synthetic research.** No native engine code or importer defaults changed. This is a classical minimum-cardinality polygonal approximation for an explicit absolute-error budget, not a claim of new mathematics, nor a result about Riemann hypothesis. It concerns plain piecewise-linear scalar animation tracks (e.g. blend shapes and scalar values), distinct from Mathdot's existing quaternion continuous-path bound, fixed-budget hierarchy marker minimax, and Hermite acceleration-energy bound.

Primary source: H. Imai and M. Iri (1986), [Computational-geometric methods for polygonal approximations of a curve](https://doi.org/10.1016/S0734-189X(86)80027-5), Computer Vision, Graphics and Image Processing 36(1), 31–41. The publisher's abstract explicitly addresses a minimum-vertex approximation using source vertices; the exact rational slope-corridor construction below is independently derived for the time-aligned scalar error metric used here. No theorem about graphics performance follows from this reference.

## Existing baseline

At Mathdot revision [b12e2639](https://github.com/kasherdata/Mathdot/commit/b12e263964488771882c1e6f0c2a857d3883a2e7), animation.cpp blob c57f0f12f2f500f02d74d597913af4a0ff90807b:

- [`Animation::_float_track_optimize_key`](https://github.com/kasherdata/Mathdot/blob/b12e263964488771882c1e6f0c2a857d3883a2e7/scene/resources/animation.cpp#L4262-L4291) uses local position/value precision, velocity equality and same-sign relative velocity error, rather than a global absolute track error relative to immutable source keys.
- [`Animation::_blend_shape_track_optimize`](https://github.com/kasherdata/Mathdot/blob/b12e263964488771882c1e6f0c2a857d3883a2e7/scene/resources/animation.cpp#L4488-L4517) repeatedly removes intermediate keys, accepts nearest or linear interpolation, and may erase a final nearly constant key.
- This experiment's baseline is a source-style JavaScript model for non-overlapping plain-linear inputs, velocity tolerance .01 and precision .001. It does not invoke Godot, reproduce float32 arithmetic, or promise the actual native optimizer's exact key count; the generated times avoid overlap. Native API does not claim the external absolute error threshold imposed here.

## Continuous guarantee and exact minimum

Given source keys `(t_i,y_i)`, strictly increasing integer time ticks and integer fixed-point values, use only subsequences of original keys with mandatory first and last keys. For two retained indices i<j, the chord slope is s=(y_j-y_i)/(t_j-t_i). A candidate chord stays within absolute error epsilon iff every intermediate source key k imposes

    (y_k-y_i-epsilon)/(t_k-t_i) <= s <= (y_k-y_i+epsilon)/(t_k-t_i).

Both original curve and candidate are linear between original key times, so their signed difference is affine there. Its absolute maximum is attained at an endpoint. Hence source-key tests are a certificate for the complete real-valued piecewise-linear curve, not a dense time-sample surrogate. This does not cover nonlinear easing, spline tangent changes, extrapolation/seam semantics, or decoded/quantized values different from those tested.

Sweep j upward for each i. Store current intersection of the prior slope constraints as rational lower/upper endpoints, with positive denominators; test each candidate j against that existing interval, then incorporate constraint j for subsequent endpoints. Stop only after the interval is empty, not at the first infeasible chord. All comparisons use integer cross-products, permitted by the fixture's conservative BigInt-derived bound that ensures Number arithmetic stays within exact safe-integer range. Reject invalid input instead of silently rounding. Maintain minimum-link shortest path in the ordered DAG: for every feasible (i,j), relax D[j] from D[i]+1. First and last are preserved; induction over increasing j proves minimum cardinality among all feasible original-key subsequences. An independent complete subset enumeration and direct cubic-time BigInt DAG validate smaller cases. The whole-track independent BigInt certificate checks every accepted large result. No arbitrary new key times or free key amplitudes are considered.

Complexity: O(n^2) edge candidates in the worst case, O(n) memory, often fewer when slope constraints quickly contradict. A single globally valid chord is a direct fast path; an explicit DP candidate-test cap throws away partial DP and falls back to exact-error RDP (vertical error, original key endpoints). RDP is not minimum count and itself has quadratic worst-case work; the cap bounds only DP tests, not total wall time. Production offline use should use a total work budget and safe unchanged-source fallback. No runtime or GPU benefit follows from fewer keys alone.

## Reproduce and results

```sh
node run.cjs > rerun.json
```

No dependencies, no assets. Integer times are milliseconds, values 1/10000 of a scalar unit. The time scaling affects only the source-style heuristic velocity rule; the corridor uses the exact integer representation. Eight generated families (smooth, pulse, drift, slow, saw, noisy, straight, almostline), 18 seeds per family, 320 keys, tolerances .001, .0025, .01. Total 432 main trials; every candidate and RDP result is independently certified by exact BigInt arithmetic. Additionally 1,000 cases with 4–13 keys are exhaustively checked, checksum 7277. Each of 144 trials per tolerance begins with 320 keys (46,080 keys). Every exact optimization returned no more keys than RDP and zero absolute error violations:

| absolute epsilon | exact optimal key count | RDP count | local heuristic count | local heuristic external bound violations | DP / RDP candidate tests |
|---|---:|---:|---:|---:|---:|
| 0.001 | 8441 | 9178 | 29869 | 18/144 | 2064629 / 217573 |
| 0.0025 | 6789 | 7257 | 29869 | 0/144 | 2770880 / 205176 |
| 0.01 | 3344 | 3951 | 29869 | 0/144 | 468565 / 171834 |

This is a guaranteed scalar error model on quantized synthetic source values. It also certifies exact original large values as generated; the large straight value track can exceed 1.0 and is not a blend-shape-specific range. No authored art was used. DP more expensive than RDP on many smooth trajectories. Fixed-key budgets or per-joint pose-error weights have different objectives and are not solved here. Timing numbers in results.json are uncalibrated V8 wall-clock sums in a shared tool; candidate counts are dissimilar unit work, not a CPU time ratio.

### Adversarial controls

- Source-local velocity-heuristic witness: t=[0,1,2] seconds, values=[0,.4975,1], external epsilon=.001. Adjacent velocity ratio is 4975/5025=.99004975, so model removes middle key. The chord shifts its midpoint from .4975 to .5, absolute discrepancy .0025. Corridor must retain the middle. Source optimizer does not promise the externally imposed absolute tolerance, and this is a modeled native witness pending actual engine interpolation.
- Farthest valid successor is not optimally safe for compression count. Recorded exact trap t=[0,1,3,5,8,9,11,12,13,16], values=[5,-8,-2,4,-7,-7,0,3,-4,0], epsilon=4, optimal indices [0,1,3,4,6,9], farthest [0,1,3,5,7,8,9].
- Feasible chords need not be monotonic in the endpoint index: t=[0,4,8,10,12], values=[5,4,-3,0,-3], epsilon=3. From index 0, chord to index 3 invalid, to index 4 valid. Empty slope intersection is the correct stopping criterion, not an invalid endpoint.
- 4,096 keys: straight certifies direct two-key path; noisy optimum 3,771 versus RDP 3,778; almostline and pulse reach the explicit 200,000 DP candidate cap, then certified RDP gives 4 and 120 keys (not minimum claims). All four independently verified in BigInt. Five malformed/overflow examples reject (equal times, negative epsilon, fractional timestamp, NaN value, too-large safe-product bound).

## Native gate / HOLD

No current engine integration. The scalar model uses exact fixed-point arithmetic; converting arbitrary authored float/times is not free, and could invalidate a claimed native absolute bound. A native tool must verify actual interpolation (all-unit transitions, plain linear scalar continuous update mode, explicit unchanged endpoints, no wrapped loop semantics or compression decode changes), account for value/time quantization error, reject unsupported/nonfinite/time-degenerate values and preserve existing metadata. Capped fallback must not ship uncertified tracks. Verify true float32/native runtime values and world-space visual movement, and compare actual real animation cost, size, import time and held-out assets before any opt-in. In-place default optimization behavior unchanged.

**Decision: HOLD native.** Standalone diagnostic/certificate and a promising opt-in offline algorithm for scalar tracks, not a universal improvement or production merge.
