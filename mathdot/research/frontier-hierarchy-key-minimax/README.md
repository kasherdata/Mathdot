# Offline hierarchy-aware bottleneck key selection

Independent synthetic follow-up to Bosun's [hierarchy-aware shared pose key selection](https://github.com/kasherdata/Mathdot/blob/mathdot-4.8/mathdot/checks/bosun-lifting/pose_keys.py). The original source uses 3D rotations, SLERP and greedily places shared pose keys. Its small exact minimax witness motivates this larger (but still deliberately small) planar test. This experiment independently creates a 19-joint branching planar skeleton; scalar joint angles are deliberately within a non-wrapping domain, linear interpolation and FK with two rigid axis markers per joint are not real skinned vertices. Float32 key angle/translation storage roundtrip is included. No actual production animation, GPU, native codec or runtime optimization is tested.

Run `OPENBLAS_NUM_THREADS=1 python3 benchmark.py > results.json` (NumPy). 3 distinct analytic motion families (walk, greeting-like gesture, bursts) × 3 seeds, each with 61 candidate source frames at 30 Hz across 2 s and 481 dense evaluation frames at 240 Hz. Equal shared key budgets 8,12 across each method. All algorithms know only sampled source poses and root translations. Uniform index selection, local max angular/root greedy, hierarchy rigid-marker max position greedy, restricted DP with candidate set from a 2K-key hierarchy greedy, and full all-frame DP. Key value quantization is identical. Different models of storage from real quaternion codecs; equal per-key byte count within this fixture.

For each interval (i,j), compute its maximum sampled marker displacement cost after decoding float32 endpoints and interpolating all source frames including endpoints. For fixed candidate set, bottleneck path recurrence D[b,j]=min_{i<j} max(D[b-1,i], C(i,j)), D[0,0]=0. Exactly optimal *among the candidate source-frame paths for the sampled max-position objective*, by induction on key count; no claim of continuous-time optimality, minimized tip percentile, or arbitrary codec. Restricted DP includes the original greedy K-key path (nested refinement to 2K), so never worse than greedy on this identical sampled objective. Independent exhaustive enumeration of all 4-key partitions over 9 source frames agrees with the DP on all 18 trial-budget runs.

Median across nine clips per budget:

| method | 8 keys dense worst mm | 12 keys dense worst mm | 8/12 keys cost evaluations |
|---|---:|---:|---:|
| uniform |250.64|179.34|0/0|
| local greedy |276.40|204.05|11/19|
| hierarchy greedy |199.22|120.90|11/19|
| restricted DP |199.22|110.54|120/276|
| full DP |172.65|99.68|1830/1830|

Full DP improves dense max vs hierarchy greedy all 18 runs (8 keys median -13.3%, 12 -17.6%); restricted improves 5/9 and 6/9 respectively, no dense-max regressions observed here. Restricted can still be up to 1.38× full DP dense error. Median tip-p95 at 12 keys worsens 64.27→71.06 mm full DP vs hierarchy greedy, reflecting different objectives. Offline Python median encode ~10/16ms greedy, 120/285ms restricted and 1983/1842ms full DP; not an engine throughput measure. Uniform treated as zero selection time. Exact full source key preservation still misses a deliberately aliased unseen 30Hz subframe oscillation with 96.83mm dense max error; no key selection can recover missing motion. Requires animation-specific joint/contact/skin/velocity/rotation thresholds, actual dense reference, actual codec overhead and representative native comparisons before adopting. HOLD global defaults; promising offline opt-in for clips where worst-case hierarchical position is the real objective, not for blind compression.
