# CPU timing follow-up: generally slower (HOLD)

Standalone C++17 `timing.cpp`, source-like old mip-scan loops vs strict-visit mixed+center probe. Original source-independent implementation matching just the stored-depth query mathematics (not matched native Godot engine). g++ Debian14.2.0-19, `-std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wno-misleading-indentation`; cloud CPU, one 227×127 precomputed max pyramid per workload, 6,000 deterministic queries, 40 repeats (240,000 query calls per timing), 8 alternating-order A/B pairs, report sorted index4 (upper median). HZ construction excluded in both; submitted rendering work excluded. No dedicated CPU isolation or timing confidence interval; measurements illustrative, not actual frame costs.

| workload | base oracle | old culls | mixed culls | wrong relative base | lost old | old ms | mixed ms | mixed/old |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all near/occluded | 6000 | 6000 | 6000 |0|0|9.9205|15.0604|1.5181|
| all far/visible |0|0|0|0|0|20.6523|2.1966|0.1064|
| rectangle wall |2235|1685|2230|0|0|35.9695|67.6356|1.8804|
| wall with holes |165|127|165|0|0|26.7305|75.1997|2.8133|
| dense noise |8|8|8|0|0|23.3939|89.0458|3.8064|

The pointer-load reduction in the JS fixture is **not** a CPU speedup: additional coordinate and traversal overhead outweigh it except the all-visible case. The center probe may be interesting in an independently validated specialist mostly-visible scene path. Since the candidate culls additional stored-depth-positive objects (545 and 38 in wall tests), true benefit could still arise by reducing expensive render submissions, but **do not replace native query** without measured total CPU/GPU frame gain and no new actual false hides vs uncullled image reference. Consider a specialist fallback only for high estimated rendering cost or large bound after baseline cap; incorporate guard and additional work cost, measure exact source native baseline. No production change, no native scene test or PC.

Reproduce: `g++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wno-misleading-indentation timing.cpp -o timing && ./timing`. Five rows are workload index, true/old/mixed culls, incorrect/lost, upper-median old/mixed milliseconds, ratio.
