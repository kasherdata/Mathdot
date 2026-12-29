# Conservative strict-interior filter for 2D hull, isolated C++ witness

Source [Carrasco et al., arXiv:2303.10581](https://arxiv.org/abs/2303.10581), pinned formalized study P2 batch5 `OctagonGeometry.lean:896`: removing strict interior points of inscribed support polygon preserves convex hull. This is conventional Akl–Toussaint prefiltering. Actual Mathdot `core/math/geometry_2d.h:429–463` blob e4e1e6b1637e2d9891c3da307d63910efd9888b3 sorts all points and performs lower/upper monotone chain, pops collinear points and returns closed hull. `core/math/vector2.h:171` blob 86479a6799de9e7475c2b8522db7150d0a105a10, operator< uses exact x equality then y tie, not approximate comparison. We adapted same coordinate comparator, float cross and closed chain to isolated standard C++ vectors/std::sort. Godot allocator/sort implementation and real_t build not executed, timing **not native engine**.

## Safety and semantics
Strict inside every edge only; support vertices, boundary, ties/duplicates preserved in filter; degenerate support polygon falls back. Require all input coords finite integral binary32 within [-1024,1024]. Then coordinate difference <=2048, cross products <=2²², subtraction <=2²³, all integers exactly representable binary32; direct native formula exact over eligible input. Unproved arbitrary float32/float64 sign consistency is explicitly **not** accepted: even robust geometric filter preserving mathematical hull may alter a numerical monotone chain's output due approximate near-collinear orientation. Other coordinates refuse and call ordinary chain. This limits usefulness; no quantization of supplied geometry. Signed-zero bit-level identity not asserted (coordinate equality uses float==; exact equal duplicate sort order not specified). No malformed/NaN native behavior promises beyond no filter, no application topology metadata.
 
Modes 0 ordinary sort+chain; 1 verified-presorted fast path otherwise same sort+chain; 4/8 exact axis/axis+diag support extremes, small sorted support hull and strict halfplane test; 9 sorted fast path, else 8-extrema then deterministic 96 evenly-indexed pilot and only filter if >=65% strict inside (pilot is performance decision only, not correctness). Guard and all setup, selection, copies, sort and chain included in timings; input generation and independent correctness oracle outside. Filter reserves n capacity and moves candidate vector into chain. Working memory in results is estimated peak main vector capacities (2n output+input copy for baseline, n reserved candidates+2m output and support poly for filter; excludes original input, small support array and allocator overhead; not measured process RSS).

## Verification
Isolated cloud x86_64 C++ compiled g++ 14.2.0 `-std=c++20 -O3 -ffp-contract=off -fno-fast-math`; no user PC or GPU. 1,600 generated small cases plus eight explicit degenerate/tie/extrema controls; 1,288 lattice eligible comparisons against independently computed integral int64 cross in same closed-chain order, zero mismatches. All five modes compared coordinate sequence exactly against float32 reference = 8,040 small comparisons, zero mismatches. 1,524 mode refusals in generated small cases (includes unsupported coords and degenerate support geometry). All timing-trial output sequences also compared; zero mismatches. 
10 shape families ×3 sizes (2k,20k,200k) ×7 independent seeds with rotated method order ×5 modes =1,050 full setup-to-output measurements. Main arrays capacity estimates included. No GPU or actual asset trace; cloud wall time may vary across jobs and comparator sort isn't Godot actual sorter.

At 200k points, median ms (7):
| workload | ordinary | verified presorted path | 4-extrema | 8-extrema | 8+pilot |
|---|---:|---:|---:|---:|---:|
| disk shuffled |25.65|25.46|12.99|8.01|7.91|
| square shuffled |25.55|25.10|16.67|5.86|5.84|
| small integral cluster |24.21|23.68|15.78|5.50|5.54|
| already sorted disk |10.69|2.96|5.12|6.91|5.00|
| circumference-like rounded |21.58|20.61|25.68|27.66|23.30|
| square boundary |19.74|20.20|24.07|23.48|22.19|
| line |17.97|17.78|19.46|19.64|19.79|
| repeated diamond vertices |16.37|10.02|21.67|19.52|19.35|

8-extrema retains ~19,966/200k disk, 726/200k square, 412/200k small cluster, almost all circumference/boundary. Main capacity estimate 4.8MB baseline vs 1.92/1.61/1.61MB for 3 favorable families. At 20k, 8+pilot vs verified presort baseline speedups 4.01x disk,3.44x square,3.85x cluster; at 2k,1.82/1.75/1.51. Pilot rescues some wasted tests but not two support passes or full lattice guard; no advantage for presorted, near-boundary/all-hull or repeated extrema. For nonintegral/near-collinear, falls back. The 200k circle is rounded, not exact all extreme sphere; paper's exact-circle worst case has no filtering at all. No arbitrary float admission.

**Disposition conditional offline candidate / HOLD engine.** Good isolated large unsorted interior-heavy exactly integral planar point cloud speed, weak applicability unless actual asset importer has such geometry, no real-game or native speed claims. Strong verified-presorted baseline wins decisively on ordered data and is simpler. Need actual workload/profile, true Godot comparator/output and allocator parity, no default modification. 
Reproduce `g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math witness.cpp -o witness && ./witness > results.csv`; cloud timings illustrative, correctness counts deterministic.
