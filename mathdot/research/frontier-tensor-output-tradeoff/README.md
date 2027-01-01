# Output-locality tradeoffs in dependency-aware tile scheduling

**Synthetic CPU cache model / research only.** Run `node benchmark.js > results.json`. This follow-up to Mathdot's frontier-tensor-tile-geometry experiment asks whether the earlier input-locality gains survive when output writes also have a cost. It does not use the actual tensor functional from the recent mathematics paper, claim theoretical novelty, execute a renderer, or estimate real GPU speed.

## Model and invariants

Five stipulated workloads: ordinary blur; smoothly time-varying warp; two views sharing a shifted source; two independent source layers; deliberately randomized source mapping (stress case, not representative). 32×32 output tiles per view, six consecutive synthetic frames per seed. 3×3 clamped source tiles with deduplicated identical per-task source labels; unique auxiliary view labels for both two-view workloads. Input is a fully associative equal-label LRU cache of capacity 32 or 96. For output, every four horizontally adjacent tiles share one output line; a separate byte-masked write-combining cache holds 2, 8 or 32 lines. Complete lines flush immediately; incomplete evictions and end-of-frame flushes each cost one full modeled transaction. No read-for-ownership or write-buffer occupancy/time. Caches start empty per frame. Output cost is set by user-selected weights .25, 1 or 4 relative to each input read miss, i.e. not fitted or measured hardware constants. Output line changes and partial flushes are also counted but not charged in this primary metric. Distinct output orderings are exact permutations of fixed tasks and immutable read-label lists; every evaluation checks equal read-operation counts and order-independent logical output checksum against row order.

Seven orderings: row-major output, output Morton, source-layer Morton, source sorting only within consecutive 16/64/256-task output Morton windows, and reusing the previous frame's source order by stable output task ID. First frame reuse uses current source order. Two discovery seeds select a fixed winning method per declared workload family + known cache capacities and assigned write weight; four held-out seeds test this table without changing it. This is an oracle for KNOWN family and modeled cache/weight, not a practical workload classifier or runtime optimizer. 30 six-frame sequences total; each is compared at all 6 cache settings and 3 cost weights. No persistent cache across frames. Integer counters and deterministic read-label outputs make results reproducible.

## Held-out selected examples

Means over 24 frames per family. At input32/output2:

| family | input misses output/source | write transactions output/source | total at write weight4 output/source |
|---|---:|---:|---:|
| blur |1746 / 1746|256 / 256|2770 / 2770|
| warped |2178 / 1445|256 / 804|3202 / 4662|
| shared |6021 / 4042|512 / 1139|8069 / 8599|
| disjoint |5612 / 5576|512 / 1034|7661 / 9714|
| scrambled |8603 / 1621|256 / 1018|9627 / 5692|

Source ordering can lose despite read gains: warped at weight4 is 45.6% more total cost than output Morton, and disjoint view 26.8% worse. At input32/output8 and weight4, bounded output window64 improves warped total cost to 2995 vs output3202/source3425 (-6.5% vs output); shared still favors source6327 vs output8069. At input96/output8 and weight1, row blur1280 beats output Morton1532 as before. Reusing stale source order incurs additional read misses in moving maps: at input32/output2, warped current1445 vs stale1635, shared4042 vs stale4587, stress scrambled1621 vs stale7454. Reuse may save scheduling work, not quantified here.

Across all 90 family/capacity/weight held-out aggregate score combinations, discovery-selected policies improve 69 relative to output Morton, tie 21, none regress. This only demonstrates that conditional choice matters on this explicitly known toy workload family distribution; no robustness beyond it. Actual GPU caches differ in size, set associativity, read/write policies and sharing; occupancy, parallel execution, scheduling overhead, dependencies and output compression may dominate. Cost ratio and write grouping are deliberately parametric illustrations, not hardware predictions. Recommend keep ordinary order by default and test bounded hybrid scheduling on controlled real renderer work; do not replace scheduling solely on read-miss or shared-information surrogate.
