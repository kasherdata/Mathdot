# Extreme represented point-to-segment projection — evidence only

**HOLD production.** No engine changes. This is an actual native baseline reproduction plus standalone numerical research for IEEE binary32 input coordinates. No device GPU, private assets or game modifications. Ordinary coordinates and deliberate tiny-segment behavior are intentionally untouched; this does not claim to repair lost coordinate precision, double-real engine builds, or all downstream distance/physics errors.

## Actual source and native baseline

Cloud executable Mathdot 4.8 stable custom build edf98d6e8 (2026-12-28 04:48:16 UTC). Exact relevant blob parity with then-current mathdot-4.8: core/math/geometry_3d.h edeb9db24c5903d8da931b2e91a4cf6370910484, core/core_bind.cpp b4223bbd522f23ad960725441910065c6db72ecd, core/math/vector3.h 7d8562651f0fde9b7053cc3fb07835e73fe973db, core/math/a_star.cpp 4c424fd76e89db338f097d3733c0d5e2444b7b42. Not a fresh matched entire engine build. Geometry3D APIs in geometry_3d.h lines 341–358 and 366–377 form n=b−a, p=q−a, l2=dot(n,n); if l2<1e−20f return a. Capped d=dot(n,p)/l2 returns a if <=0, b if >=1, otherwise a+n*d. Uncapped returns a+n*d. Preserve the actual float cutoff, not a new geometric rule. Public wrappers core_bind.cpp 1217–1222.

Native log: capped and uncapped segment x=0→1e20, point x=3e19,y=2e19 return all NaN. Same segment and x=1e10,y=2e19 return origin instead of exact projection x=1e10. Uncapped x=1e38 projected onto length 2e−10 segment returns inf/nan despite a representable output (parameter overflow). Endpoints ±3e38 cause difference overflow; large opposite coordinates and two large cancelling dot terms also fail. Ordinary before/inside/after and threshold-below/above controls preserve capped versus uncapped semantics. Vector3 display rounds tiny ordinates; raw Variant bytes remove this ambiguity.

A live downstream caller independently reproduces silent wrong finite output: AStar3D connected positions (0,0,0)→(100,0,0), q=(50,3,0) returns (50,0,0); changing only endpoint to (1e20,0,0) returns (0,0,0) rather than (50,0,0). This caller is core/math/a_star.cpp:316–320 and still separately compares squared distance in real_t. Other source callers: navigation_agent_3d.cpp:832; nav_mesh_queries_3d.cpp:297,365,882,1490; godot_shape_3d.cpp:219,458,614,766,1060; godot_collision_solver_3d_sat.cpp:107,175 uncapped and :892 capped. Caller-level fixes are not implied; only the AStar example was exercised.

## Mathematics and guarded proposal

Let represented a,b,q in R³; n=b−a, L=n·n, t=n·(q−a)/L. For nondegenerate line projection p=a+n*t. Using the vector triple product,
p = [n(n·q)+n×(a×b)]/L.
The identity follows from n×(a×b)=a(n·b)−b(n·a)=a L−n(n·a). The line moment is computed from original endpoints; products of finite F32 coordinates fit exactly in F64. It avoids catastrophic affine cancellation when endpoints nearly oppose with query near origin. It is not a universal replacement: capped endpoints depend on t, and arbitrary line-moment summation still rounds.

Research-only gate: retain old result and original small-length branch for ordinary finite legacy intermediates, including normalized parameter and output. Only finite represented inputs with nonfinite legacy intermediates/output engage a prospective range recovery. If exactly one coordinate differs between endpoints, the line is axis-aligned: return fixed coordinates from a and query's moving coordinate (clamped between endpoints when capped). Otherwise calculate binary64 outward nextafter intervals for affine parameter, affine reconstruction, alternate centered affine reconstruction, and line-moment projection where uncapped or where the entire certified capped parameter interval lies inside [0,1]. For fully outside certified t return corresponding original endpoint. For uncertain capped t clip interval to [0,1] and do NOT use unrestricted line-moment expression. Intersect independent enclosing intervals and accept only finite bounds whose F32 rounding gives same numeric coordinate, else explicitly refuse. No candidate automatically used on refusal. Products of original F32 coordinates exact in F64; equal products give exact zero moment component. Interval operation rounds outward one neighboring F64 for each basic arithmetic result. This relies on binary64 normal IEEE arithmetic without fast-math reassociation or FTZ; signed-zero bit or FP exception equivalence is not claimed. Stored binary32 coordinates only, not prequantization reality.

## Reproducible controlled witness

witness.py, Python/Numpy fixed seed 49190, 26,000 geometries × capped/uncapped =52,000 queries, group counts ordinary 10,000, same extreme scale 6,000, mixed exponents 6,000, axis 3,000, opposing endpoints 1,000. Old arithmetic is source-like F32 operations in explicit left association (not patched native). Legacy threshold preserved; 26,108 nonrisk routes left unchanged by construction, incl all 20,000 ordinary. 25,892 range-risk finite reference queries. Independent Fraction oracle computes exact projection of represented values, deliberate native degeneracy respected, and picks nearest F32 via adjacent representable candidates with tie-even. Overflow rounding boundary not claimed; no unrepresentable reference in this experiment. Comparisons are numeric component equality, not signed-zero bit identity.

* Ordinary widened F64 affine baseline 5,474 wrong rounded outputs on the risk set.
* Enhanced F64 line-moment baseline 349 wrong, mostly capped t/endpoint ambiguity.
* Guarded axis + endpoint + interval + line moment admits 25,260 /25,892 (97.56%), zero wrong accepted numeric outputs; 632 uncertain capped mixed-scale refusals.
* Opposing-endpoint cases 2,000/2,000 accepted exactly rounded; ordinary F64 affine wrong in all 2,000, centered line moment exact in all.
* This is a range/quality comparison, not throughput. Interval Python overhead is not engine timing. Native calls above are OLD engine only; no proposed C++ or real caller patch and no automatic fallback contract for currently invalid outputs.

Reproduce:
```
godot --headless --path . --script probe.gd
python witness.py
```
native.log and results.txt are exact recorded output. Next: independent source/invariants review, explicit supported engine precision and refusal contract, compiler behavior, timing against strong simple widened baseline on ordinary/extreme distributions, and matched native tests for any proposed scope. A narrow axis-only or explicitly offline QA utility may be preferable to modifying global helpers used by physics/navigation.
