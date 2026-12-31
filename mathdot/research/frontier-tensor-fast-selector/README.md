# Fast source-locality routing without advance workload identity

Original CPU follow-up to frontier-tensor-native-workload. User asked whether the condition can be detected fast enough to pay for itself. Same deterministic source-tile gather/shading, 1024² output, 16² tiles, three source layers, integer filter, exact reference equality. No real renderer or actual GPU inference.

```
g++ -O3 -std=c++17 -Wall -Wextra -Werror benchmark.cpp -o /tmp/mathdot-select
/tmp/mathdot-select > results.csv
/tmp/mathdot-select > repeat.csv
g++ -O3 -std=c++17 -Wall -Wextra -Werror refine.cpp -o /tmp/mathdot-refine
/tmp/mathdot-refine > refine-results.csv
```

Candidate rule v1 is transparent, does not inspect material/family labels or timings: exact unique source-layer tile count using a 12,288-bit set and 256 sampled output positions each checking a right and down neighbor when valid (at most 512 pairs). Choose source-layer Morton only if distinct sources ≥1024 and fewer than 25% sampled pairs have same source layer and Manhattan coordinate distance ≤3; otherwise row. All methods include setup plus second (warmed) identical render per round. Seven rounds rotated order, discard first two, median of five. Detection time included for method3. Baselines method0 row,1 output Morton,2 source Morton. No arbitrary workload input; all synthetic fixed workloads. Discovery5 families ×4 seeds, heldout8 families ×4 disjoint seeds (added partially shuffled, locally scattered/layer-changing, repeated larger tile set), two independent timing runs. No timing-tuned weights or family labels in selector. Mean across 32 heldout case medians (equal weight, not a representative game distribution):
| run | row | output Morton | source Morton | conditional v1 |
|---|---:|---:|---:|---:|
| first |7.576ms|8.249ms|7.199ms|6.608ms|
| repeat |6.893ms|8.030ms|6.583ms|6.033ms|
Conditional v1 improves average versus row by12.8%/12.5%, versus fixed source by8.2%/8.4%, on these fixed distributions. Detector median family values roughly .006–.015ms; max .0151/.0463ms, detection and actual sort included in totals. Not individual frame guarantee. Some families/cases fluctuate, e.g. locally scattered layer-changing maps are sometimes slower with source, equal low-working-set mappings can cost more from dispatch noise. All outputs verified exactly. No GPU, cold cache, schedule mapping setup, real renderer or actual graphics speed claim.

Exploratory refinement v2 adds coordinate-only unique count and near-neighbor rate ignoring layer (distance ≤8); veto source when coordinate count≥2048 and ≥75% near, intended to reject local-scatter family6. Fresh 4 seeds across ten families (two new transpose and coherent alternating layer stress). Methods3/4 are v1/v2 both measured with extended feature computation; detector v2 median per-case max .0283ms. Across 40 independent case medians, row7.107, output Morton7.782, source5.821, v1 5.715, v2 5.850ms. Veto selected row for the local-scatter family but yielded no aggregate improvement over v1, and misses transpose's strong source locality opportunity. Therefore HOLD refinement/default; v1 is a promising cheap conditional baseline for real controlled workload testing, not universal detector. Actual runtime should use hardware/scene measurements and possibly amortized opt-in profiling or a conservative stable fallback. No claim branch detection improves every input or equals proof's tensor functional.
