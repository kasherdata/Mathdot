# Guarded reusable exact integer weighted sampler (research only)

## Source and scope
Google formal-papers-2025 pinned 2b76adaaed316373e74e4d8467083fc1f8d8b6c7, arXiv:2506.14062v2, MainGuarantee.lean blob 08823fabf3e8de63d5c44c5bde9e8bd38994c95e, lines 154 (exact categorical PMF), 382 (expected work), 644 and 688 (IEEE64 proof-step counterexamples). **This witness does not implement EBUS.** It evaluates simpler established exact integer prefix, Fenwick, and alias methods under a conservative binary32 input guard first; EBUS complexity is not warranted by this evidence.

Actual Mathdot source anchor 182a320b3433f33ebb73332e77e461e8d2dbab66/core/math/random_pcg.cpp:46–69, blob 51ce7b3a267ce2e46b2578e249ef654049febbfc: float sum followed by float subtractive scan and positive fallback. Do not modify existing RandomPCG::rand_weighted, RNG cursor/sequence, zero or invalid input behavior, or any game loot rules. A new explicit reusable sampler API could accept authored float32 weights only if exact common lattice and total fit in unsigned 64-bit. Scope not arbitrary binary64, not arbitrary exponent span. Source timing baseline `float_scan_shape` reproduces arithmetic shape only, using splitmix-generated upper 24-bit fraction, not actual Godot code/RNG or native benchmark.

## Exact arithmetic
Each valid IEEE binary32 weight is decoded into odd nonnegative integer mantissa m and exponent e such that w=m*2^e; zero canonicalized. Choose least positive exponent as common unit, scale each integer mantissa without rounding, require every scaled value and total <= UINT64_MAX using checked shift and checked sum. Finite nonnegative only; -0 treated zero; empty/negative/nonfinite refused. All-zero table returns no draw; fixed unit exponent zero, updates with finer grid refuse until explicit rebuild. Any update not exactly representable in existing unit or overflowing new total refuses atomically, not silent rounding. Full unrepresentable exponent range refuses, not automatic approximate fallback. Python Fraction oracle can compute arbitrary precision but is not production fallback.

Each admissible table gives exactly the intended dyadic category mass, because common power-of-two cancels. For uniform uint64 source, reject words less than (-T mod T), then r=x mod T. Exactly (2^64 - (2^64 mod T))/T accepted words per ticket; zero T refuses. Prefix/linear choose unique half-open ticket interval. Fenwick maintains exact nonnegative subtree sums no greater than checked total, and binary descent skips equal cumulative boundaries, preserving zero-weight exclusion. Exact alias construction computes n*w_i in unsigned __int128; each column threshold uses integer total and each outcome has exactly n*w_i cells among n*T. RNG state is explicit, same algorithm + same seed + same update schedule is reproducible; alias different draw mapping, not same output sequence as prefix/Fenwick or existing native RNG.

## Reproduce on an isolated cloud CPU
```
g++ -O3 -std=c++20 witness.cpp -o witness
./witness > result.csv
./witness --amort > amort.csv
python3 oracle.py ./witness
```
Cloud Linux GCC14.2; no Godot link, GPU, PC, production edits. `unsigned __int128` is GCC/Clang extension; Windows MSVC implementation would need a portable wide-integer path. Actual user weight workload/call profile not measured. No claim measured game FPS or actual RNG equivalence.

## Evidence
3,396,711 correctness checks: 344,049 exhaustive tiny integer tables (1..6 elements, values 0..3), every ticket and every alias cell; 3,052,640 wide integers/boundaries over 1,000 generated arrays and 30 updates, exact seed parity for Fenwick/prefix and repeat alias; 22 malformed/zero/subnormal/finer-scale/overflow guards. Independent Python rational conversion oracle: 4,000 raw float32-bit sets across eight families, 2,128 accepted and 1,872 refused; zero disagreements. Integer near UINT64_MAX and alias overflow-resistant product exercised. Timed exact scan/prefix/Fenwick digests identical for 225 schedule/rep groups.

500 timed dynamic rows: n16,64,256,4096,65536, 0/every1/every16/every256 draw updates, five alternating method orders. Already encoded inputs, all structures include construction, Fenwick update includes float decoding, other exact baseline updates integer. 625 additional amortization rows (1/4/16/64/256 draws per fresh instance) include full float encoding + construction for all exact methods and direct no-copy float arithmetic scan baseline. All synthetic random positive/zero integer weights; setup and RNG included, no actual game profiling. Median timings vary with host utilization, use as directional evidence.

### Selected median timings, dynamic schedule (ms including construction and indicated updates)
|n / update every / draws|float scan shape|exact scan|prefix|Fenwick|alias|
|---|---:|---:|---:|---:|---:|
|16 / 1 / 32768|1.817|1.003|1.639|1.499|11.851|
|256 / 1 / 32768|20.266|2.661|6.004|2.484|136.302|
|4096 / 1 / 8192|71.570|8.768|18.202|0.771|517.350|
|4096 / 0 / 8192|96.665|10.062|0.474|0.593|0.151|
|65536 / 1 / 256|38.385|3.962|10.365|0.162|580.503|
|65536 / 0 / 4096|589.582|63.425|0.642|0.592|3.915|

Short build+draw results: n=16, one draw, 512 instances float scan 0.0167ms vs Fenwick 0.2642ms; n=256 one draw 512 instances 0.1839ms vs Fenwick0.8699; n=4096 4 draws 64 instances 2.2591ms vs prefix1.2466, Fenwick1.5249; n=65536 one draw 8 instances float shape0.7937 vs Fenwick6.3326; n=65536 sixteen draws 8 instances float16.4698 vs Fenwick3.2688. Largest table small static one-shot burden particularly important.

## Decision
HOLD engine default and full EBUS implementation. Established methods each win a different regime: exact scan for tiny frequently changed distributions, alias for sufficiently reused static moderate tables, Fenwick for large dynamically changed weights, prefix for cold/short runs or cheap static setup. Explicit exact Fenwick utility plausible if actual large repeated mutable weights measured; no claim universally optimal. A one-shot call should remain existing API if behavior and sequence required. Existing actual native random sequences untouched. A future broader exact binary64 implementation would need more representation/overflow effort and independent RNG/portability testing; do not silently repair existing game randomness by rerolling.
