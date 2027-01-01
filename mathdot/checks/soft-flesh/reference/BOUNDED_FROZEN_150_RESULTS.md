# Bounded frozen Newton: neutral cylinder reference, frame 150 only

**Scope:** CPU numerical reference candidate, not engine, native integration, CCD, full trajectory, or GPU acceptance. No physical model, geometry, material, discretization, time step, original bound, or strict gate changes.

## Provenance and reproduction

Original repository branch review/dots-build-soft-body, verified Git blob hashes:
- frozen_active_set_newton.py: 4d645d494cb61c96b9298e3f49fb893bd2fca568
- neutral_dynamic_support_reference_strict_newton.py: 56dbea83dc06c0adf50c92773cd4e308b2913808
- strict_frame_gate.py: 58bffd74138da88f610f5b0939ede3874ec31eaf

Original driver captured using capture_frame150.py (copy existing newton-n2-60.json to prior.json before invocation, or provide identical file). Driver is hash-checked, compiled unchanged except one snapshot callback immediately before its original Newton attempt; runs exactly 2.5 seconds at 60 Hz, n=2, margin 1e-7. The first capture-only attempt had an imported-axis scope error after replaying all 149 accepted rows exactly. Corrected instrumentation reproduced all 150 original rows (149 accepted plus refusal) as exact parsed JSON values, no mismatches. It stopped at refusal; no full trajectory retry.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B capture_frame150.py
    OPENBLAS_NUM_THREADS=1 python -B test_frozen_bounded_active_set.py
    OPENBLAS_NUM_THREADS=1 python -B frozen_active_set_newton.py strict-frame150.npz
    OPENBLAS_NUM_THREADS=1 python -B frozen_bounded_active_set.py strict-frame150.npz
    OPENBLAS_NUM_THREADS=1 python -B frozen_bounded_active_set.py fallback-frame-121-pass-02.npz

Cloud CPU Python 3.12 / NumPy 2.3.5 / SciPy 1.17.0. Exact snapshot SHA256 ad743e7c3cbd1347b3d15832679e2d036d89070e57bbab74fdab7c0da072b441.

## Proposed optimizer

Separate bounded active-set solver. Fraction to actual original bounds, exact tied blockers only; no independent coordinate clipping. Provisional physically admissible points are internal solver iterations only, and the sole acceptable provisional refusal is KKT unresolved, which follows all existing physical checks. Re-linearize smooth contact, solve reduced KKT; release held bounds only for wrong dual sign beyond existing stationarity tolerance. Fixed 8 iterations, 4 backtracking trials per iteration, initial infinity norm trust radius 1e-3. Reject active-set cycles, rank deficiency, indefinite reduced Hessian, nonfinite or nonsmooth probes. Central-difference derivative evaluations may cross original coordinate bounds by design; those are not trial states. Both perturbed probes require finite objective/derivatives, positive deformation determinant, and unchanged smooth cylinder-side active contact. Final admission remains original strict_trial_gate; read-only previous state and dev history asserted unchanged and final gate re-evaluated independently.

## Results

Tiny analytic controls PASS: old alpha values fail exact box, fraction bound hit, simultaneous bound hit, zero-length blocker, infeasible input refused, naive independent clipping violates the exact linear constraint (sum .955 vs 1), ordinary two-blocker convex quadratic reaches exact equality and KKT residual 1.11e-16.

Frozen frame 121 regression: pass, objective delta −7.64566e−12, stationarity 4.56634e−13.

Frozen frame 150:
- Original refuses all four fixed line-search steps for actual bounds. Initial KKT residual .0003116066819345703.
- Bounded algorithm detects upper bound at DOF index 181 with limiting alpha 8.296715420657312e−5. Provisional exact hit reaches stationarity 1.2078095848466752e−6, which is above original threshold and is not admitted. Second iteration with 16 active bounds succeeds at full step; final gate recomputed.
- Final objective delta −4.758082816636033e−12, stationarity 5.815020347767028e−13, complementarity 9.664978036562254e−16; positive minimum multiplier 3.9783576372653986e−5.
- Minimum J .8669907819362918; volume ratio .9967980212219121.
- Physical sample gap 1.0000000000287557e−7R; buffered gap 2.875570976809943e−18R; numerical witness gap −5.489717736006927e−6R (existing numerical witness threshold −1e−5R); zero violations, uncertain tets or possible self contacts.
- Accepted only as a **frozen-frame candidate**. No time advancement. Passing one previously refused frame is not evidence that subsequent frames, the complete physical trajectory, higher-resolution/time-step refinements, or native engine match will pass.

Evidence: capture-summary-v2.json, capture-run.json, original-frozen150.json, strict-frame150.npz, bounded150.json, bounded121.json and bounded-controls.log. No remote repository, CI, or user PC was changed.
