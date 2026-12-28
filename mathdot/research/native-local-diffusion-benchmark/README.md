# Native guarded local diffusion benchmark (offline research)

Scope: reusable local scalar smoothing correction with strictly positive masses and symmetric finite positive conductances, not an existing Godot smoothing solver, not nonlinear cloth, not general rigging accuracy, and not a GPU or runtime physics result. Previous [guarded-local-diffusion](../guarded-local-diffusion) derived max pointwise error <= max normalized residual for exact real arithmetic. This test implements native C++17 diagonal-preconditioned CG vs guarded coordinate residual push, with the same full residual audit, plus bounded fallback. A native API candidate is under separate review; do not replace any existing engine solver automatically.

## Inputs and reproducibility

Windows Ryzen 5 7600X, 6 cores/12 logical threads; single-threaded MSVC 14.5 with `/std:c++17 /O2 /EHsc /fp:precise`. Bench SHA256 0d9415481cb410b1521e0bb8de101205e58cd72de54d4eb76cacb3a9916fd0d9; stricter variant SHA256 41655d3de238fbbda407e8af63bbec1a33612c74121d9491c559cb56b9bfceaa. Timings are native elapsed microseconds; allocations, dense input support scan, locality check, queue, fresh audit, rejected work and fallback included. Graph/system setup separately measured, no factorization reuse comparison. Reference tighter PCG uses fresh double residual, not exact floating-point interval solver; accepted error bound is checked against this reference.

```sh
mkdir local_graphs
python extract_graphs.py local_graphs
cl /std:c++17 /O2 /EHsc /fp:precise bench.cpp
bench local_graphs/grid_64.csr 12 4
cl /std:c++17 /O2 /EHsc /fp:precise bench-guard.cpp
bench-guard local_graphs/grid_64.csr 16 6 10000
```

Python optional positional user-provided self-contained GLB paths produce raw and exact-position merged largest connected components. Parsing supports simple indexed/unindexed triangle primitives with internal position/index accessors; no asset changes. Coincident vertex grouping is only a topology stress fixture; it can join distinct pieces and is not a recommended skin/geometry weld. Triangular area lumped mass normalized by median, positive inverse-edge-length conductance normalized by median, both clamped [.1,10]. These are synthetic graph weights, not reconstructed native physics material coefficients, no negative cotangents. Tau calibrated per family to target max coupling .45/.8/.9/.8/.995 (point/cluster/distributed/dense/stiff). Synthetic RHS and tau on actual topology. Raw index seams split the real props into many tiny connected components; 12 real-game component graphs from four environmental and two non-human creature assets (raw and exact-position grouped), sizes 196–6451 vertices, three random-weight 64²,128²,256² grids up to 65,536. Private game geometry and derived graph bytes are **not** distributed, no private path or asset digest in public evidence. `graph_shapes.json` contains anonymized counts and synthetic graph digest only.

Each initial case: 12 seeds, four alternating ordered timed solver pairs, five workload families; 15 graphs = 3,600 pairs. All actual error comparisons pass. Original guard support<=N/8, max coupling<=.98, BFS radius12, work cap8E. On actual small high-connectivity graph two distributed groups erroneously classified as local with respect to *speed*, even though error bound was met. 16 distributed accepts, median speed ratio 0.93×, worst graph 0.78× p50 and .33× p95. This is a real negative performance witness, not a numerical safety violation.

## More conservative held-out local-edit gate

After observing initial failures, restrict support to min(8,N/8), radius6, cap4E, retain global audit and PCG fallback. New disjoint seeds offset10000, 16 seeds, six alternating pairs, seven workload families (including local cluster12 and spread sparse8). 15 graphs = 10,080 timed solver pairs. Tested point/cluster 240 each, all accepted; other five groups 240 each, all refused appropriately. All 13,680 paired comparisons across both phases pass the independent tighter reference error check. Worst accepted point error .00009383, cluster .00009138 vs required .0001. Exact-reals max-principle bound and FP limitations still documented in prior research.

| Fresh held-out family | accepted / tested | speed ratio p50 per graph min/median/max |
|---|---:|---:|
| point | 240/240 | 3.07 / 4.11 / 6.67 |
| cluster | 240/240 | 2.13 / 3.61 / 6.61 |
| distributed | 0/240 | .96 / .99 / 1.04 |
| dense | 0/240 | .97 / .99 / 1.03 |
| stiff | 0/240 | .99 / 1.00 / 1.06 |
| cluster12 | 0/240 | .88 / .99 / 1.02 |
| sparse8 | 0/240 | .83 / .96 / .99 |

Median recorded p95 speedup point 4.07×, cluster 3.22×. Sparse8 rejected but still has worst small-graph overhead ~20% p50 vs baseline, due locality scan; not a universal speed win. Normal dense gate refused all. Forced dense control (gate bypassed) accepted 8/15 and refused 7/15 within eight sweeps in each phase, yet its measured elapsed time was 1.32–3.48× the baseline across these short controls; a deliberately wrong solution always rejects the audit. No production default recommendation. Consider opt-in explicitly local editing API with known sparse changes; return fallback status and verify fresh residual. Repeated-factorization alternatives and genuine end-to-end asset workflow timings not tested. Bench standalone source, all full results and negative controls included.
