# Exact layered-DAG LOD selector — research-only HOLD

Succession to the isolated greedy selector in this directory. Same integer-lattice, exact rational UV, static single planar chart scope and all author attestation caveats apply. No engine change. Native GPU weighted LOD proposal remains HOLD: actual matched UV/UV2 sweep yielded 67 improvements in both metrics, 20 ties, nine worse both, ten mixed, and six unmatched counts excluded. No single weight was proven universal.

Parent's actual greedy selector test on native dump: diagonal weight1 selected all four; high-frequency, localized weight1 and smooth weight4 refused entire mixed sequence due transition guards. These are parent-reported prior results, not results of this DP.

## Layered graph

For each original LOD level, construct nodes for the baseline (always) and all unique candidates with equal triangle count, exact common source and tiling, per-active-channel non-worse full-mesh maximum/RMS displacement, and practical Pareto margin. Directed edges only between adjacent levels, if exact per-channel transition max/RMS is no worse than the corresponding original transition. Source is full mesh and original baseline path always exists. Dynamic programming over layers computes the greatest number of replacements reachable to each node and stores a path. Global count-maximization, deterministic lexicographic tie prefers baseline earlier (then input candidate order). It does not optimize total magnitude of error reduction; two slight improvements may outrank one large improvement. More generally, any additive per-node objective could use the same DAG.

By induction, each state is an optimal reachable path ending at its node: all feasible paths have exactly one previous node and one edge; recurrence visits every reachable predecessor. Since only edges passing exact transition tests are considered, selected paths remain feasible. All original distances and counts are preserved and actual selected transitions recomputed before returning. If any work/time/bit/layer/node resource cap fires, return whole original baseline rather than a partial search claim. 16 levels, 16 sources, max 16 LODs per source, 32 nodes per layer, same 100M pair/120s/16384-bit caps. Test-only limits may lower pair/time budgets. No universal color/temporal quality or performance claim; validate actual material.

## Counterexample and checks

A deterministic 3×3 chart with 8 base triangles and original LODs 4/2 triangles has first candidate individually improving and a second candidate individually improving, but neither fallback nor candidate at second level is transition-compatible with the greedy first replacement. Old greedy refuses entire baseline. DP correctly retains original first level and chooses second candidate. At second level full-base max 257.620→193.659, RMS 121.513→83.235 texels; transition max122.115→108.812 and RMS51.346→32.249. Exact squared fractions included in results. It is a synthetic deliberately strong UV warp, not a typical asset.

13 checks passed with DP in V8 (ten prior negative/positive cases, greedy counterexample, cap preserving original, deterministic duplicate). Old greedy independently verified to refuse the exact planted input, included as 14th fixture. Native 33² dump evaluation remains pending.

```sh
node test_dp.mjs
node select_dp.mjs /disposable/native-weighted-dump.json localized 1.0
node select_dp.mjs /disposable/native-weighted-dump.json high_freq
```

Use exact suffix as present in dump, or omit weight to consider all. Object-input schema unchanged from README.md. All output data are research artifacts only.
