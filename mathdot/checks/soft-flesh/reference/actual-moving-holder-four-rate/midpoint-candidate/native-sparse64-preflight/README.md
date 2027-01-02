# Isolated midpoint sparse solver preflight (actual C++ tests)

**PASS standalone candidate; HOLD native/production performance.**
Exact original dense midpoint oracle from native-standalone-preflight remains
unchanged. New fixed ordinary deterministic restarted GMRES(64), max512
inner iterations, left genuine ILU(0) sorted CSR fixed pattern, no shift,
drop, fill, pivot repair, fallback, symmetrization or retune. Two-pass MGS
and original unpreconditioned residual checked every iteration. Existing
strict dense action, merit descent, represented Armijo, final residual,
work, endpoint/midpoint geometry and physical parameters unchanged.
No new library linked into engine.

## Actual diagnostics
120 exact original dense tangents evaluated at frozen actual accepted
linked release states, initial trial x. 1134 DOF, 38,954 structural entries
3.029% density, binary64 dense matrix10,287,648B vs ideal CSR471,988B (calculated
21.8x matrix storage, not total peak). All1,285,956 dense locations per step
checked, offpattern exact +0, every original represented endpoint byte-exact.
Initial tangent is mathematically symmetric here because F1=F0, max observed
skew about1.705e-13; do NOT infer PCG suitability. Additional 5 actual nonzero
accepted-endpoint trial tangents at1/30/60/90/120 exhibit asymmetry
.052999/.041634/.027585/.014408/.003133 N/m; 10 RHS (true residual + fixed
deterministic probe). Exact independent native full FD at first actual endpoint
1,285,956 entries, max scaled error1.2481e-8 vs existing 1e-6 gate.

Ordinary SciPy1.17.0 SuperLU, COLAMD threshold1, offline, 120 frozen solves
passed original dense action/work/geometry, max linear relative2.705e-14,
max coordinate endpoint diff1.39e-17m, 10 nonsym original checks max8.33e-15.
GMRES 120 frozen directions all pass actual dense checks, max linear9.3583e-9,
max coordinate q/v difference4.696e-12m/5.635e-10m/s;
10 nonsym tests max9.945e-9 within strict1e-8. Synthetic43 core controls
including nonfinite/duplicate/missing/zero pivots, deterministic replay, UBSan,
6400 DOF restart case68 iterations and incompatible singular exact512 cap
refusal preserving output. No claim ordinary SciPy is engine timing.

## Independently evolved candidate
No reference trajectory used as solver input: both fresh runs begin exact same
initial seed and each advances its own q/v, rebuilding dense original tangent
at every actual Newton iterate, extracting exact CSR for each linear solve.
Both complete120/120 one Newton/no backtracks, byte-identical siblings.
Independent external reference and accepted dense linked trace comparisons:
max q/v/mid error4.4911e-10m/3.0559e-9m/s/4.4879e-10m,
max independent represented linear residual9.3584e-9 relative,
nonlinear residual1.316054e-6N, work closure9.49765e-20J;
241 sampled exact geometry controls, 370,176 positive tetrahedra, 14 controls.
Passed existing predeclared tolerance, not a guarantee for other contact
scenes, continuous swept geometry, or production.

## Measured paired frozen full CPU steps
9 repeats x12 actual frozen states, alternating order, same compiled C++17
-O2 -ffp-contract=off, single process; initial warmup, original full dense
assembly and physical checks included in both, sparse path extra CSR extraction,
numeric ILU and solve/true residual included. No numeric factor reuse.
Shared cloud and short unrelated background analysis; not a clean hardware
benchmark. Dense median476.99ms, p95821.53, max1129.04; candidate median29.30ms,
p9552.56,max127.81; median individual paired ratio15.96x. This is a meaningful
standalone solver improvement, **still not real-time** for one neutral fixture;
do not extrapolate to FPS. Offline SuperLU factor median14.10ms and solve.473ms
not comparable to full solver. Sparse direct assembly and linked host timings
remain untested. Native rendering/physics elsewhere unchanged.

## Reproduce
Use exact published original dense source+fixture, authenticated seed/bounds,
previous actual linked primary packet for frozen controls only, and independent
Python comparator solely after evolution. C++17 compile flags as above.
Run export_exact_tangents, superlu_reference.py, test_actual_gmres, check_frozen_directions;
export_nonsymmetric_controls, superlu_nonsym_reference.py, test_actual_gmres,
check_nonsymmetric_directions; then evolve_gmres twice with seed/bounds only
and audit_evolved_candidate.py. paired_full_step.cpp uses an exact detached
prefix of evolve_gmres.cpp before main, in evolve_gmres_defs.inc.
Inputs and result SHA receipts in sparse-preflight-summary.json; large raw
diagnostic matrices and independent audited trajectory preserved separately.
No production source changes, new dependency or workflow.
