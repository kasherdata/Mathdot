# Standalone native C++ cloud validation, not linked Mathdot

Executed **only on OpenAI-managed Dot cloud computer** (Linux x86_64, AMD EPYC 9V74, GCC 14.2.0), not user PC. Standalone templated f32/f64 C++17 matrix kernel; source order/gates/Gram–Schmidt/actual angular-velocity reconstruction adapted from Mathdot pinned body source, not actual compiled Basis or engine integration. No engine/main/default modifications. Reproduce:
```
g++ -std=c++17 -O3 -Wall -Wextra -Wpedantic -ffp-contract=off symmetric_top.cpp -o symmetric_top
./symmetric_top > results_initial.csv
g++ -std=c++17 -O3 -Wall -Wextra -Wpedantic -ffp-contract=off symmetric_top_guarded.cpp -o symmetric_top_guarded
./symmetric_top_guarded > results_guarded.csv
g++ -std=c++17 -O3 -Wall -Wextra -Wpedantic -ffp-contract=off fallback_cost.cpp -o fallback_cost
./fallback_cost > fallback_cost.csv
```
Initial compile warned only two unused variables; fallback-cost compile warns renamed unused fixture_main lacks explicit return. All processes exited 0. Initial and guarded tests use same actual-source five-axis split order, approximate sphere threshold, rigid/enable/locks gates, positive inertia, biased momentum path, orientation orthonormalization, and update angular velocity from conserved actual momentum. Candidate refuses nonzero bias and non-exact equal moments. Independent double RK4 matrix ODE with max .001 rad step, same represented inputs, short and 120-step reference. Source-only actual engine-body test still needed.

## Initial exploratory result (seed 0x4816)
1,260 per precision, 878 accepted/382 fallback; F64 near exact, F32 all substantial asymmetric families improve, but **do not suppress adverse results**: principal-axis spin long-step F32 max error .000761→.000858 rad, weak-axisym energy drift .000045652→.000046031. Numerical accumulated orientation/orthonormalization changes matter even physically exact flow. Initial paired timing median f64 eligible2.16x/mixed1.49x, f32 eligible2.02x/mixed1.42x. Not merge candidate as initially written.

## Predeclared narrower guard and fresh held-out seed 0x9a62
Before running new seed, narrow to relative unique-vs-pair anisotropy >.001 and perpendicular-to-unique-axis local momentum² >1e−6 of total momentum² (also finite positive total, exactly equal pair, source gates, zero bias). Rationale: very weak anisotropy and principal spin already near exact with split, leave those cases bitwise original. Thresholds not tuned on heldout. Cases 180 each seven families (moderate, rapid stress, weak axisym, strong axisym, principal spin, near-but-unequal, sphere). 540 eligible and 720 fallback per precision; source-gate flags and exact bitwise output equality on all initially refused states asserted; long candidate may fallback if gate changes. Predeclared acceptance thresholds: one-step error ≤1e−5 f32 /1e−10 f64; 120-step reference error ≤.02 f32 /1e−8 f64; relative energy max≤.001 f32 /1e−10 f64; family maximum orientation/energy error not worse than baseline max by >1e−7. All PASS. These are family-max checks, not every individual case no-regression proof.

| F32 heldout family | 120-step maximum source split error rad | candidate maximum rad | source energy drift | candidate energy drift |
|---|---:|---:|---:|---:|
| moderate | .00174855 | .0000898786 | .000199932 | .0000461443 |
| rapid (stress) | 3.11879 | .00470676 | 1.69180 | .0000478972 |
| strong symmetry | .195469 | .00131472 | .0139814 | .0000468514 |

Heldout F64 120-step candidate maximum1.57e−11 rad, maximum relative energy9.24e−14. F32 momentum maximum relative3.04e−5, compared to planted L (including represented initialization). Existing rapid stress case near π error and >100% energy error is synthetic extreme, not claim of ordinary game bug. Near-unequal, approximate sphere, weak-axisym and principal-spin all refused, source fallback outputs exact. Read CSV for per-precision data. 

## Native CPU timing
Steady-clock wall microseconds over repeated dispatch of standalone pure matrix kernels; 7 alternating trials, both warmup, volatile checksum. Median paired baseline/candidate ratios: f64 eligible1.614x, mixed1.167x; f32 eligible1.674x, mixed1.271x. One F32 mixed trial slightly regressed (ratio0.994), cloud timing noise and host contention possible. Additional fallback-only suite 720 cases each precision (near-unequal, weak, bias, principal), 9 alternating trials, all source outputs bit-equal. Median ratio f64 .990, f32 .967 (~1.0% and 3.4% overhead); **cannot claim strict no-regression performance**. Candidate existing guard duplicate and dynamic classification overhead could be reduced by reusing/caching inertia class, but changing that requires new test. Full engine may differ due Basis special axis constructor, math precision, compiler flags, cache/branch behavior, real body distributions, force/constraint stages.

Disposition: promising optional native source review, not default integration. Prior initial and heldout logs archived; preserve source exact fallback, no approximation of merely near-symmetric inertia. Further gate: actual Mathdot scoped body fixture with known exact axisymmetric inertia and source-path flags, native engine both configurations, bias and contact regressions, assert realistic tumbling remains opt-in. No user PC use without fresh permission.
