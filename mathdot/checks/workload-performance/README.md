# Crowd neighbor lists (110) and timer wheels (112): workload disposition

**Defer both engine changes.** Both ideas can save time in some large synthetic workloads, but neither tested candidate preserves the current engine's behavior or wins consistently. No engine code, settings, or public API changes are included here.

These checks extend the original research by measuring real engine workloads, including the end-to-end RVO neighbor-plus-velocity calculation and difficult correctness cases. They are representative *synthetic* worlds, not measurements from an existing game or its actor/timer counts. This Linux cloud was shared with other work, not an isolated benchmarking machine; comparisons use medians across three randomized-order repetitions and emphasize large differences, not tiny timing differences or guaranteed budgets.

## Actual Godot 4.8 baseline

Official Godot 4.8.stable.official.6b1d9928d, headless, render loop disabled, fixed 60 simulated frames per second, no graphics rendering. Each process warms up 45 frames, then collects at least 120 measured frames and up to 1.8 seconds of wall time or 10,000 frames. Frame wall intervals include the complete engine and script loop. The navigation monitor is a recent maximum, not a per-frame median, and its samples are available in the raw results but are not used for the table below.

66 runs (22 scenarios × three repetitions), 165,929 measured frames. All 40,815,450 expected avoidance callbacks were observed; 289,187 timer expiry callbacks were observed.

### 112: SceneTreeTimer

Idle timers are created with a 600-second delay and do not fire during the measured interval. Churn timers have uniform random 0.2–8 second delays and recreate themselves on timeout. Both execute the actual SceneTreeTimer API, with its real signals, reference tracking, idle/physics frame overhead and creation order.

Median of each repetition's frame p50 and p95, milliseconds:

| Live timers | Idle p50 / p95 | Churn p50 / p95 |
| ---: | ---: | ---: |
| 0 | 0.363 / 0.539 | — |
| 100 | 0.300 / 0.666 | 0.343 / 0.628 |
| 1,000 | 0.394 / 0.553 | 0.446 / 0.526 |
| 10,000 | 0.770 / 1.091 | 1.323 / 2.672 |
| 100,000 | 6.569 / 10.880 | 22.634 / 42.653 |

A thousand waiting timers are close to the baseline noise floor. The 100,000 case demonstrates a real engine-level scaling problem, but it is not evidence that a game has that many timers. Churn includes real script callbacks and allocation/recreation; a better timer data structure cannot remove all of that work.

### 110: planar avoidance through NavigationServer3D

Agents are actual 3D navigation-server RIDs using planar (2D) avoidance, radius 0.4 m, 5 m neighbor distance, cap 10, max speed 1.5 m/s, density about 0.25 agents/m², no navigation meshes or obstacles. Moving positions are externally updated at 1.4 m/s with seeded directions; static means no external position updates (the existing internal RVO update can still move agents). Both use a real avoidance callback. The single-thread comparison explicitly sets the avoidance thread option before map creation. The threaded setting is the ordinary engine default.

Measured complete frame p50/p95, milliseconds:

| Agents | Moving single | Moving threaded | Static single | Static threaded |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0.302 / 0.457 | — | — | — |
| 50 | 0.300 / 0.605 | — | 0.393 / 0.527 | — |
| 100 | 0.336 / 0.513 | — | 0.380 / 0.623 | — |
| 1,000 | 1.738 / 4.014 | 1.142 / 1.958 | 1.568 / 1.968 | 1.006 / 2.350 |
| 10,000 | 21.003 / 26.971 | 9.609 / 14.707 | 16.507 / 23.234 | 4.297 / 7.008 |

Moving 10,000-agent scenarios include roughly 1.5 ms per physics frame in script position updates. The default threaded implementation already improves the large workload significantly. Small-agent timings are within noise; do not infer an application speedup from a single synthetic sample.

## Native candidate: cached RVO neighbor lists

The optimized standalone C++ program builds against Godot's exact vendored RVO2D library, then computes the real RVO neighbor and ORCA velocity solver on the same snapshots. Candidate lists contain every geometric neighbor inside radius plus margin; movement over half the margin rebuilds them using a uniform grid. It calls the existing `Agent2D::insertAgentNeighbor` for layer/mask, elevation, priority, exact distance and neighbor-cap rules, rather than approximating those rules. It also executes the obstacle-query path with an empty obstacle tree. The reference builds the existing KD tree when externally moving, and keeps it for static snapshots.

The program compares the identities and order of each agent's selected neighbors and resulting velocity on **every** frame. It alternates reference/candidate execution order and times neighbor construction/search and the existing whole velocity solve separately. No simulation updates are interleaved in these snapshots; actual Godot may update each agent inside its loop or dispatch work across worker threads. Thus this is a stronger component-level benchmark than neighbor search alone, not a tested integration or a full real engine speedup.

Three seeds, 120 snapshots per scenario; 42 trials and 23,832,000 agent comparisons. Median of per-trial p50, milliseconds; p95s also shown. Memory is peak allocated capacity of candidate position/neighbor/index/grid vectors, not RSS or exact net overhead relative to the existing tree.

| Scenario (0.5 m skin) | Baseline p50 / p95 | Cached p50 / p95 | Candidate capacity / rebuilds |
| --- | ---: | ---: | ---: |
| 100 moving | 0.044 / 0.099 | 0.035 / 0.085 | 10 KB / 11 |
| 1,000 moving | 1.109 / 2.086 | 0.686 / 1.084 | 152 KB / 11 |
| 1,000 dense | 1.308 / 1.586 | 2.426 / 4.890 | 1.07 MB / 11 |
| 1,000 fast movers | 1.086 / 1.379 | 1.033 / 1.311 | 153 KB / 120 |
| 1,000 equal-distance grid | 0.853 / 1.292 | 1.147 / 1.743 | 545 KB / 1 |
| 10,000 moving | 16.493 / 29.709 | 9.633 / 18.575 | 1.26 MB / 11 |
| 10,000 static | 13.939 / 17.240 | 8.487 / 9.789 | 1.26 MB / 1 |
| 10,000 dense | 17.448 / 23.769 | 34.591 / 68.921 | 8.59 MB / 11 |
| 10,000 fast movers | 16.301 / 22.620 | 14.392 / 18.726 | 1.26 MB / 120 |

Dense density is 2 agents/m²; fast case has 1% agents moving at 15 m/s; the filtered case mixes masks, elevations and priorities; the equal-distance grid has aligned positions and seed-dependent preferred velocities.

Uniform moving cases showed zero differing selected neighbors or velocities. The filtered case also matched. Dense 10,000 agents had two differing selected sets. In the equal-distance grid, the KD traversal's tie order matters: 260,640 of 360,000 agent checks selected a different set; 59,040 produced a different velocity beyond 1e-6 m/s, with a maximum 1.95636 m/s difference. Across all trials, 260,642 sets and 357,619 ordered lists differed; no non-finite velocity differences occurred.

**Disposition:** the gain on diffuse thousands is real for this component but not unconditional. Dense groups double median solve cost and almost triple its p95; a few fast movers trigger every rebuild. Equal-distance ties change actual behavior, even using the existing filters. An engine implementation would need an exact tie policy (or KD fallback), density and velocity-aware fallback, per-agent range and dynamic mask/height/priority changes, obstacles, both 2D/3D modes, sequential/threaded behavior, and real application workload evidence. A blanket replacement or default change is not justified. If a real scene with thousands of avoidance agents demonstrates a need, investigate a narrowly scoped opt-in/hybrid strategy and re-run exact neighbor identity and velocity checks plus full-engine profiling.

## Native candidate: absolute deadline timing wheel

The baseline stores double time-left values and subtracts each frame's delta, then emits the corresponding IDs in creation order (the existing SceneTreeTimer model). The candidate stores absolute deadlines, uses 1,024 buckets at 60 Hz, checks passed buckets and sorts the ready IDs in creation order. All timers added by the reference are also inserted into the candidate. Both operate on the same stable records; this is an optimized C++ data-structure comparison, not the full engine with reference-counted objects, multiple clocks, callbacks and rescheduling. For the comparison, even expired records are retained in a deque (memory use is not an estimate of a production wheel).

Three seeds, 48 trials, 50,400 frames and 7,815,920 reference expiry events. Median of each trial's p50 and p95, microseconds:

| Timers / workload | Countdown p50 / p95 | Wheel p50 / p95 |
| --- | ---: | ---: |
| 100 idle | 0.160 / 0.171 | 0.030 / 0.040 |
| 1,000 idle | 2.093 / 2.434 | 0.030 / 0.041 |
| 10,000 idle | 20.701 / 41.092 | 0.030 / 0.150 |
| 100,000 idle | 270.097 / 472.682 | 0.090 / 0.591 |
| 1,000 churn | 3.816 / 4.396 | 0.080 / 0.160 |
| 10,000 churn | 69.595 / 120.251 | 0.751 / 1.292 |
| 100,000 churn | 1,713.150 / 6,106.570 | 10.245 / 22.083 |

The isolated wheel avoids idle scans and performs very well for randomly distributed delays, even with uneven frame durations and 60-second deadlines. All non-edge comparisons (37,800 frames) had exactly matching ordered expiry events.

However, when timer durations are exact multiples of the fixed frame step, repeated double subtraction and absolute deadline accumulation round differently near zero. The simple wheel disagreed in **12,350 of 12,600** edge-case frames. At 1,000 timers it missed the reference firing frame in 56,610 events, and fired 56,557 on a frame where that event was not in the reference list (typically shifting the event by a frame). This whole test compares events frame by frame, not whether both eventually fire.

The official engine fixture also verifies a stronger scheduling contract: a first timer's callback makes another timer due immediately in the same frame, postpones a third timer that was originally due, and creates a new timer that must wait until the next eligible pass. Actual event order `first=0, accelerated=0, created_in_callback=1, postponed=3`. A timer that always processes fires during pause; a pause-sensitive timer waits. With time scale 0.5, unscaled timer fires at frame 21 and scaled at frame 25. The engine scans both idle and physics timers and exposes mutable `time_left`.

**Disposition:** the research demonstrates the data structure's advantage, not a behavior-compatible replacement. Redesigning existing SceneTreeTimer to preserve observable floating-point countdown boundaries, mutable deadlines, callback-time mutation/creation ordering, idle/physics passes and pause/scaled/unscaled clocks is not a small optimization. At ordinary timer counts, actual measured benefit is too small to justify that scope. A separate explicitly deadline-based scheduler could be useful for a future high-volume simulation with measured demand; it must have its own documented semantics. No existing timer semantics are changed here.

## Reproduction

From this directory (replace `godot` with the official 4.8 binary if needed):

```sh
python3 run_engine.py "$(command -v godot)" 3
godot --headless --disable-render-loop --fixed-fps 60 --path engine --script timer_semantics.gd
rvo="../../../thirdparty/rvo2/rvo2_2d"
g++ -O3 -DNDEBUG -std=c++17 -I"$rvo" crowd_bench.cpp "$rvo"/*.cpp -o crowd_bench
g++ -O3 -DNDEBUG -std=c++17 timer_bench.cpp -o timer_bench
python3 run_crowd.py
python3 run_timer.py
```

Native measurements use GCC 14.2.0, optimized single-threaded code. Run these sequentially, not concurrently. Actual engine baseline results and native comparison outputs are in `results/`. The raw engine JSONL contains one summary per process, not every individual frame. Scripts make no engine changes. The vendored RVO source and timer source are unchanged between the base and tested prior review.

## Primary references

- Loup Verlet, *Computer “Experiments” on Classical Fluids. I. Thermodynamical Properties of Lennard-Jones Molecules*, Physical Review 159, 98–103 (1967), [doi:10.1103/PhysRev.159.98](https://doi.org/10.1103/PhysRev.159.98). Neighbor-list margin idea; original engine comparison uses independently written candidate list management against vendored RVO.
- George Varghese and Tony Lauck, *Hashed and Hierarchical Timing Wheels: Data Structures for the Efficient Implementation of a Timer Facility*, SOSP 1987, [original paper](https://www.cs.columbia.edu/~nahum/w6998/papers/sosp87-timing-wheels.pdf), [doi:10.1145/41457.37504](https://doi.org/10.1145/41457.37504). Its deadline/circular-bucket scheduling model is distinct from Godot's exposed floating-point countdown behavior. No external code copied.
