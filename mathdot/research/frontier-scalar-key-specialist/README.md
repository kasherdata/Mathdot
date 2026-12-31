# Certified specialist selection for scalar linear animation-key reduction (HOLD native)

Independent follow-up to [the exact scalar key corridor study](https://github.com/kasherdata/Mathdot/tree/4196485dd252522b2bbfc6f6058a7ec3e9451efd/mathdot/research/frontier-scalar-key-corridor), which adapts the classical Imai–Iri [polygonal approximation problem](https://doi.org/10.1016/S0734-189X(86)80027-5) to a piecewise-linear scalar time function. This is a cost/quality selector, not a new claim about the Riemann hypothesis or a native implementation. No engine source, importer, game, or platform defaults changed. Existing exact integer time/value semantics and native caveats carry forward.

## Certificate and lower bound

Let t_i be strictly increasing integer time ticks, y_i fixed-point integer values, e>=0 tolerance. The source and reduced curves are plain-linear between original key times, original endpoints compulsory, and retained keys are a subset of original keys. The prior exact corridor shortest-path algorithm tests slopes via integer comparisons and minimizes retained key count, but is O(n^2) worst case. Validated time-aligned recursive deviation splitting (RDP) is cheaper on many smooth clips, is not cardinality optimal and also has O(n^2) worst-case work. Both use an independent BigInt cross-product verification at all original keys. The difference of two linear functions is affine between original key times; this certifies the whole continuous plain-linear span, not nonlinear/quaternion/skeletal behavior.

For i<j<k, a forbidden interval arises if

    abs((y_j-y_i)*(t_k-t_i) - (y_k-y_i)*(t_j-t_i)) > 2*e*(t_k-t_i).

Suppose one affine approximant covers all three with residuals at most e. The endpoint residuals' linear combination at t_j has magnitude at most e by convexity. Adding the middle residual gives at most 2e. A strict opposite inequality contradicts one segment, so every feasible retained-key solution must contain at least one key strictly inside (i,k). Equality at 2e is not a contradiction. A key merely at i or k cannot resolve the forbidden interval.

For any selected set of forbidden intervals, minimum integer point stabbing gives a lower bound LB on total retained keys: two mandatory endpoints plus min stabbing count. Sort by right endpoint (implementation stores maximum left endpoint at each right index), place a point k-1 when the previous point is <=i. Exchange proof: any feasible hit in the earliest-ending interval can be replaced by its rightmost interior point without missing a later-ending interval previously hit. Thus the greedy stabbing count is exact for these sampled interval constraints and LB remains a valid lower bound for the true optimum. For each same right endpoint, the largest left endpoint dominates the others.

When RDP retains K keys and K=LB, it is optimal. Near selector: skip DP when K-LB <= max(1, floor(.05*LB)); the returned error-certified path is at most that many keys above optimum. RDP with K<=3 trivially meets the near rule because LB>=2. If the gate fails, use exact corridor up to 200,000 candidates then return cached validated RDP if the cap is exhausted. Exact DP is never worse than RDP; the selector cannot return more keys than the validated RDP fallback. A cap fallback is not an optimality claim.

## Economical dispatch

1. Test at most 48 evenly spaced adjacent triples for residual > e (not 2e). This is only a workload predictor, never a correctness gate. If at least 65% exceed e, try capped exact corridor directly, RDP only if needed as fallback.
2. Otherwise compute RDP with reused forbidden intervals (tested interval's maximum residual >2e). Hard cap speculative RDP at 12n residual evaluations. On abort discard partial state and run the exact capped corridor, with ordinary fully validated RDP fallback if needed. Partial RDP is never exported.
3. If RDP completes, skip trivially at K<=3. For K*16>=n bypass detector and use capped exact DP (density predictor for short contradiction corridors). Otherwise reuse forbidden intervals for LB and, if needed, test at most six symmetric index-window triples (h=1,2,4,8,16,32, clamped to adjacent retained keys) around each interior retained key. Scan the stabbing bounds. Use near rule if satisfied.
4. Uncertain case: DP, preserve cached RDP as exact-error fallback. Always certify output independently.

Counting candidate/residual/triple tests and integer bound scans as one proxy unit each, speculative overhead over direct capped DP-first is bounded by at most 20n+50 such units (12n RDP comparisons, <=2n scans, <=6K triples, 48 samples and abort step). Allocations/copying and different instruction costs are not captured; not a wall-time bound. DP cap bounds only DP candidates, not total time; fallback RDP can still be quadratic. Production offline code needs an explicit total work/latency budget and unchanged-source abort path. Both direct baseline and final dispatch count complete-edge fast-probe field checks and do not recompute an already-completed RDP fallback.

## Reproduction and stages

Run standalone Node.js, no dependencies or assets:

    node lower_bound_dev.cjs > dev-rerun.json
    node lite_holdout.cjs > lite-rerun.json
    node dispatch_holdout.cjs > dispatch-rerun.json
    node bounded_dispatch_final.cjs > final-rerun.json

Four experiments use disjoint generated seed/shape/length cohorts. Dev and lite independently exhaustively enumerate small source subsets (2,000 each; checksum 13587 and 13637). Lower bound never exceeds exhaustive optimum; near gate always meets certified gap. Later stages certify each path at every input key with BigInt and compare to a separately computed fallback. Results preserve actual V8 observations. No actual native C++/Godot compression, GPU timings or authored assets used. V8 timing sums alternate or rotate per-case algorithm order with millisecond timers; variable/noisy. Proxy counts imperfect, not native CPU time.

### Development and frozen lite holdout

- Dev (360 generated 256/1024-key clips): RDP+always capped DP 57,744 keys. Naive exact-only dyadic gate retains same count but regresses work; near dyadic gate 57,758 (+14 total, <=1 per clip), lowers DP work. Reuse-only near retains same observed count, skips 36 mostly low-curvature cases. Dev counted repeated RDP at fallback, removed in subsequent fair timing.
- Independent lite holdout (352 generated 384/1536-key clips; 337,920 source keys, two harder families): cached-RDP+DP baseline 66,530 keys, DP proxy 21,491,737. Lite-target 66,537 (+7, <=1 per clip), DP proxy 17,221,723 plus 13,458 triple checks and 336,512 scan entries. 59 early skips, including 27 nontrivial targeted. Alternating V8 4,808 vs 4,189 ms. Both paths paid RDP first, so it does not establish benefit against direct DP-first.
- Dispatch holdout (312 generated 512/2048-key clips; 399,360 source keys): direct DP-first 97,766 keys, 23,026,222 proxy, 3,156 ms; RDP+DP same keys, 52,890,454 proxy, 5,289 ms. Plain lite RDP-first 97,769 keys, 48,110,271 proxy, 4,677 ms. Unbounded sample dispatch 97,769 keys (+3 total, <=1 per clip), 20,594,337 proxy, 2,651 ms. Deliberately aliased sample hides all sampled roughness while rest alternates: direct 65k proxy vs dispatch 1.322M, 16→129 ms. Motivates hard RDP probe cap; sampling itself never proves cost or fidelity.

### Final hard-capped dispatch, fresh held-out cohort

336 clips, 14 procedural families, 640/1920 keys, tolerances 11/27 in value units 1/10000, six fresh seeds each; 430,080 source keys. Direct baseline exact 244/336 clips, budget fallback 92. Every output independently verified with BigInt. No tested output worse in retained key count than original certified RDP (106,965 total keys). Exact proof applies only to integer domain, not native decoded float tracks.

| method | total retained keys | proxy operations | rotating V8 wall-clock sum (ms) | DP-first routes | RDP-near skips | hard RDP aborts |
|---|---:|---:|---:|---:|---:|---:|
| direct | 103789 | 28918581 | 3545 | 336 | 0 | 0 |
| rdp_dp | 103789 | 56962594 | 5279 | 0 | 0 | 0 |
| lite | 103793 | 52272831 | 4834 | 0 | 38 | 0 |
| dispatch | 103793 | 26917327 | 3111 | 72 | 38 | 0 |
| bounded_dispatch | 103793 | 26048019 | 3053 | 154 | 38 | 82 |

Bounded dispatch saves approximately 9.9% proxy and 13.9% measured V8 sum against stronger direct DP-first in this cohort, not universally. Four extra keys (+0.0039% overall vs direct, maximum one per clip), same continuous error guarantee; cap fallback has no global optimality claim. 154 DP-first routes include 82 early aborts. 38 near-bound early skips (exact or near).

| family | direct / bounded keys | direct / bounded proxy | bounded early skips | hard aborts | V8 ms direct / bounded |
|---|---:|---:|---:|---:|---:|
| longline | 81 / 81 | 3994888 / 85506 | 24 | 0 | 532 / 7 |
| multisine | 2526 / 2526 | 714004 / 1017944 | 0 | 0 | 99 / 120 |
| microbend | 230 / 230 | 3182603 / 3281709 | 0 | 0 | 398 / 404 |
| ramps | 196 / 196 | 3077691 / 2172886 | 8 | 0 | 372 / 264 |
| impulse | 1100 / 1100 | 3274877 / 3371767 | 0 | 0 | 378 / 389 |
| noisy | 28408 / 28408 | 65482 / 66634 | 0 | 0 | 16 / 11 |
| alternating | 29682 / 29682 | 67074 / 68226 | 0 | 0 | 13 / 15 |
| sine-small | 485 / 485 | 2455213 / 2749823 | 0 | 10 | 274 / 303 |
| stepnoise | 406 / 410 | 2889744 / 2822924 | 6 | 0 | 325 / 313 |
| staggered | 2679 / 2679 | 652222 / 1022038 | 0 | 24 | 78 / 102 |
| almost_budget | 265 / 265 | 3119298 / 3222293 | 0 | 0 | 481 / 490 |
| sample_spikes | 3504 / 3504 | 498110 / 499262 | 0 | 0 | 65 / 63 |
| sample_alias | 29021 / 29021 | 65602 / 435418 | 0 | 24 | 14 / 44 |
| burst | 5206 / 5206 | 4861773 / 5231589 | 0 | 24 | 500 / 528 |

Longline and ramps benefit considerably; noisy and alternating use direct DP-first with only 48 sample checks. Some clips still lose due to speculative overhead: multisine, staggered, burst, especially sample_alias. Alias: direct 65,602 proxy, unbounded dispatch 1,253,212, bounded 435,418; 14→115→44 ms. Hard cap mitigates worst probe regression, not universal win. Samples are scheduling heuristics only; never use a sample to certify animation error. The near rule intentionally accepts a small bounded cardinality penalty for speed. A strict optimal key count should use exact-only route; the dev cohort's expensive exact-only gate was not worthwhile.

## Decision

HOLD native. Useful bounded offline dispatch candidate only. Need actual authored plain-linear scalar track distributions, native time/value quantization, transition/ease guards, loop metadata/endpoints, end-to-end time/storage/visual tests, true total work cap and unchanged-source fallback. Nonfinite/malformed/overlapping times must reject or fall back. No default merge from synthetic findings. Keep stronger direct DP-first baseline and alias/cost counterexamples; choose simpler baseline if actual workload does not justify dispatch.
