# Independent Bosun #12–14 standalone numerical review

Research only. Exact published fork heads: #12 `fe1f9484f460c4b2562a4cf0461a8e04d414f418`; #13 `75e192da3a21fa059cb293fc333a35a845dea72d`; #14 `a3433fb8cb2591fe7f3220616b71254a73d6a95a`. Four files per PR. Examined standalone C++17 numerical source, no real sockets/network services, no game runtime or user assets. Reproduced on disposable cloud scratch using g++ Debian 14.2.0-19, `-std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror` (#14 also `-pedantic`). Header, test and expected JSON matched exact GitHub blob hashes before compilation. All output JSON byte-identical to published. Did not rerun sanitizer or other configurations, native integration, real network, or GPU.

| PR | Passed | Mutations | SHA256 reproduced results.json | Decision |
|---|---:|---:|---|---|
| #12 | 122 stdout (121 JSON) | 10/10 | d77dc849582806b092162cd7acc32239999ede23826453b34436851e73a0560e | retain mathematical study only |
| #13 | 383/383 | 10/10 | f7acbaeebeeb0706f20e5ef498dae9223f1de71f93dc59f28bdd12ccd4e1c01b | retain mathematical study, scheduler specificity HOLD |
| #14 | 504/504 | 10/10 | 4977ca24310c2d7003484c1cef40216554c5d848b46a3b5f4ef6f359d0cf883f | retain mathematical study, generalized solver/performance HOLD |

## #12
Convex input-delay cost minimization, fixed generated burstiness and clock-model evidence, camera/reconciliation exact critical-damping propagator and monotone interpolation have useful mathematical grounding. Results only apply to the assumed modeled distribution/control parameters. Explicit Euler at oversize dt is a deliberately weak comparator; compare conventional analytic damping, ordinary dead reckoning, and existing quaternion/spline interpolation on representative animation trajectories. Don't claim digest collision resistance/security or full distributed synchronization from synthetic checks. The 121 JSON vs 122 stdout distinction is benign: oracle lines 1602–1605 writes JSON then adds the serialization success check. However oracle 914–916 reports MAX observed total wire bytes (1298) while reporting LAST trial reduction (362.8118×); these aren't the same trial. For the indicated 320,000 B snapshot, worst observed total wire reduction is 320000/1298≈246.53×, excluding external protocol overhead; report per-trial min/median/max with paired numerator/denominator.

## #13
Published Cauchy 495/495 tested erasure patterns and 99.625% synthetic cross-tick delivery reproduced. The comparison is within the chosen tick-coherent loss process and averaged wire cost; strong baseline includes standard block/interleaved erasure repair with comparable block delay, symbol counts, full framing and loss distributions. Smallest-three quaternion quantization and manifold tangent residual are conventional useful methods; test against existing smallest-three codecs, and full wire costs including mode/frame/ack overhead. Don't duplicate current MathdotRepair/StateCoder classes. No network runtime recommendation.

Independently reproduced **two purely numeric source defects** in scheduler using actual published header:
* `bandwidth_sync.h:425–487`: a single item (positive utility 5e-13, weight1, budget1) returns empty (utility0), because source uses fixed 1e-12 threshold at 459,471. Thus “exact for every positive input” is false. Restrict domain or use deterministic exact/tolerance-budgeted quantized utilities.
* `bandwidth_sync.h:654–664`: fuzzy comparisons are not strict weak ordering. Direct evaluation using three benign numerical items (same byte weight 1; IDs1,2,3; utilities 1, 1+0.75e-12, 1+1.5e-12) returned comparator(a,b)=1, comparator(b,c)=1, comparator(c,a)=1. **No invocation of an invalid std::sort** was needed. Universal half-optimal guarantee for the implementation therefore HOLD until strict ordering, finite/capped utility domain, and appropriate integer/tie treatment are shown. Compare against ordinary exact DP or conventional approximation beyond round-robin/velocity-blind baselines.

## #14
500/500 spatial queries and 240/240 two-stage deterministic circular-body old-union-new rollback matches reproduce exactly. A correctly traversed grid/BVH/kd-tree with build/update/query costs is stronger than brute force or deliberately incomplete single Morton prefix. Body-step reduction 72.081× is a work count, not timing: `authority_rollback.h:1594–1598` loops dirty×dirty, 1635–1646 loops active×dirty, 1670 sorts neighbors, 1624 zero-initializes N-body array every tick, 1707 copies all final states. Must include broadphase occupancy, contact work, memory, snapshots and native sequential constraint solver/warm-start effects. The additive pair response permits one-hop per tick proof in the specific model; real sequential impulse constraints require islands/propagation proof.

Independently reproduced near-unit-damping cancellation in `authority_rollback.h:885–899` with long-double recurrence c=1+γc, S+=c, actual source called on same represented γ:
* γ=.999999899, K=3: source 6.003838092136898 vs recurrence 5.999999596000010, relative +0.00063974939922446.
* γ=.99999989999, K=3: source 5.997002438335733 vs recurrence 5.99999959996001, relative −0.00049952697068463.
* γ=.9999998, K=2: source 2.999200522780860 vs 2.9999998, relative −0.00026642575747519.
Stable recurrence or outward bounded near-unit sum is necessary before a correctness envelope can be asserted for more than sampled parameters. Preserve research-only, no production authority/rollback/default changes.

No PR merge, engine modification, or PC execution.
