
# Exact rounded-square-root navigation threshold cutoff (review only)

Actual source `scene/3d/navigation/navigation_agent_3d.cpp` blob54e4f18bc3d84502c6993c5aee2f18e91573df35: L833 path deviation distance >= path_max_distance, L923 waypoint distance < path_desired_distance, L927 target distance < target_desired_distance. Defaults1,1,5 real_t in header; setters L596–610,L698–704 early-return on approximate equality. `core/math/vector3.h` L335–341 distance_to uses (other-this).length, distance_squared_to uses same difference length_squared. Existing Math::sqrt(float) in math_funcs.h L153–155. This is only those strict/inverse comparison directions, not general arbitrary distance values, <=/> comparisons or choosing nearest of two distances. Actual candidate no engine edit.

Mathematical basis: [IEEE 754-2019](https://standards.ieee.org/ieee/754/6210/) correctly rounded basic arithmetic/square root under round-to-nearest ties-even, finite binary32 represented inputs. For threshold T positive finite F32 and source-computed nonnegative squared length S (or NaN), let predecessor P=next lower f32, midpoint M=(T+P)/2. sqrtf(S)<T iff sqrt_exact(S)<M or equal and P has even low bit (T bit odd). Since M≥0, compare S to Q=M² with same strict/equal rule. M has ≤25 significant binary bits, Q≤50 and exponents fit F64, so exact double midpoint/square (including T minimum subnormal). Find largest F32 cutoff C accepted: if Q>FLT_MAX, C=FLT_MAX; otherwise round Q to F32, decrement one positive bit if rounded>Q or equality disallowed. Hot path source distance_squared_to <= C, and for >= use > C. Important both comparisons false on NaN S; **do not implement >= as negation of <**. This preserves original source squared rounding and even overflow-to-inf, not mathematical real distance correction. Same length_squared expression and codegen required, no FTZ/DAZ/fast-math assumption. No arbitrary negative S API. F64 build unchanged; midpoint square may require wider precision there.
Sentinels remove runtime validity branch while preserving predicates on source S≥0 (including signed zero,+inf) or NaN: T<=0 (incl -0,-inf) C=-1; T=+inf C=max finite; T=NaN C=NaN. Both comparisons exactly legacy under stated domain and IEEE comparisons. Existing invalid threshold values remain behaviorally identical; no new acceptance policy. Do not discard NaN checks in fast-math. Source caller-specific cache max three floats, update on **actual stored** threshold change after approximate-equality setter no-op, initialize defaults, no stale requested-but-rejected value. No concurrent mutation guarantee. Could store C alongside T, compute once at existing setter/constructor; no implementation here. No FLT theorem claim, ordinary numerical arithmetic proof.

## Reproduction
```sh
python3 generate.py
g++ -std=c++20 -O3 -ffp-contract=off -fno-fast-math probe.cpp -o probe
./probe
g++ -std=c++20 -O3 -march=native -fno-math-errno -ffp-contract=fast -fno-fast-math probe.cpp -o probe_fma
./probe_fma
godot --headless --path . -s run.gd
```
Independent exact Python Fraction midpoint square and binary-search accepted F32 bit cutoff. 50,032 represented Vector3 pair cases ordinary fixed thresholds(.01..100 incl agent defaults), near-threshold, tied rounded length, wide exponents, invalid T/NaN vectors and explicit ±0,±inf,NaN and overflow source lengths. Official Godot4.8 6b1d9928daae3867beddb1110a99468b4b09cf34 and existing Mathdot edf98d6e890c844dd0e39c70e69ca526d1ce80a8 actual native Vector3.distance_to and distance_squared_to zero mismatch for both directions using independent exact cutoff + sentinels; setter witness1→request1+1e−6 remains1→2. Not actual full NavigationAgent path traversal fixture. C++ cutoff matches exact Python all positive finite cases, both ordinary no-FMA and strong optimized FMA modes; 5,871,165 extra scalar stencils ±3 float steps at computed cutoff over1M random threshold bit patterns, zero old sqrt/comparator mismatches. Naive squared radius differs475,643 scalar,2,659 valid vector near/tied under no-FMA (2,390 FMA), plus invalid controls. Strong plain square comparator is faster sometimes but changes decisions, not exact semantics. Explicit sentinel controls32 zero mismatches; all invalid classes zero. Case SHA256a506bcaed95c7d607e005c36025e3b4a17e8f11e633c72dd753b82cb71375ea8.
 
## Cost
6M ordinary/near-threshold vector queries per repeat, 7 alternating cloud GCC14.2.0 runs. Final medians ms no-FMA / strong optimized FMA:
- source rounded sqrt11.82/12.24
- naive rounded square10.86/15.09
- guarded cached exact10.79/9.91
- recompute exact cutoff every query97.70/72.93
- branchless cached compare12.25/10.95.
Earlier timing rounds varied (branchless ~9–12ms, sqrt~12–15ms), shared CPU scheduling/branch variance substantial. No consistent performance advantage over strong compiler source; precompute mandatory if use exact approach. No runtime profile or whole-game FPS claim. 
**Decision:** mathematically safe conditional specialization for F32 cached fixed navigation thresholds; HOLD implementation pending actual navigation workload profiling/matched compiler native patch review. Exact behavior, including legacy overflow, intentionally retained. No PC, production patch, or defaults.
