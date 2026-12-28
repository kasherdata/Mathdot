# Actual C++ synthetic tile-local pixel gather and ordering

Independent practical CPU follow-up to proof-inspired shared input geometry and finite-cache models; ordinary Morton and source sorting are established ordering tools, not new tensor theorem applications. No actual renderer or GPU execution. Compile from this directory:

```
g++ -O3 -std=c++17 -Wall -Wextra -Werror benchmark.cpp -o /tmp/mathdot-tile-workload
/tmp/mathdot-tile-workload > results.csv
/tmp/mathdot-tile-workload > repeat.csv
```

1024² destination, 3 source layers, 16×16 uniquely written output tiles. Fixed five-tap integer filter, clamped within source tile (not a general image filter). Each mapping determines which input tile/layer is read. Five synthetic mappings: identity, translated, affine-like modular multi-layer, pseudo-random permutation-like source selection (may repeat), many repeated source blocks. Four distinct deterministic seeds each case. Schedule kinds: 0 output row, 1 output Morton, 2 source-layer Morton, 3 sort source within consecutive 64 output-Morton tiles, 4 within 256. Same immutable mapping and logical reads/writes, exact full output compared at every repetition; hash checked. Seven rounds rotated order, discard first two, measure setup sort and warmed second execution; output equality validation not in timing. 100 case/method rows per run; each executes 7 verified repeat outputs (734,003,200 compared pixels per process); repeat has equal deterministic output hashes. No claim of cold cache performance or parallel GPU costs. Root exact implementation from conceptual worker spec, independently timed.

Median of four per-seed median total milliseconds (setup + warm kernel):
| Mapping | Row | Output Morton | Source Morton | Hybrid64 | Hybrid256 |
|---|---:|---:|---:|---:|---:|
| Identity first/repeat |5.080/2.506|5.936/4.165|6.245/4.349|6.035/4.111|5.808/3.395|
| Translation |5.069/2.337|5.716/3.665|5.798/3.934|5.728/3.894|5.792/4.206|
| Multi-layer affine-like |11.771/15.326|8.560/8.647|7.595/7.508|8.554/9.830|8.529/7.881|
| Shuffled |11.600/14.797|11.442/14.165|9.576/13.844|11.564/16.630|11.794/17.890|
| Repeated |2.739/2.551|2.932/3.119|3.216/3.851|3.108/3.083|3.067/2.946|

Source-aware order gives 11.3% and 13.2% improvement over output Morton for the synthetic multi-layer case in two runs, but less clear in shuffled (16.3%,2.3%) and consistently worse than row on other families. Large absolute timings vary across runs and concurrent work; no CPU portability or GPU claim. No setup mapping cost, no actual texture cache instrumentation or scheduling/compute shader occupancy. HOLD global switch. Test representative native shader workload including output geometry and dynamic setup before adopting a conditional policy.
