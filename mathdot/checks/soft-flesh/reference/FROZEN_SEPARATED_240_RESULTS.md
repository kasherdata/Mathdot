# Frozen separated neutral reference, frame 240

Only the exact frame240 frozen state from STRICT_BOUNDED_60_RESULTS.md was diagnosed; no new full trajectory, no native/graphics/CCD validation. Snapshot bounded-driver-refused-240.npz has SHA256 f84014a6fe9a173235ad29d3e6d82cea5e02555252ef6495ee4c86938636c350. Existing strict gate blob SHA 58bffd74138da88f610f5b0939ede3874ec31eaf. Existing frozen active-set fallback and derivative helper remain unchanged.

Ordinary free-coordinate Newton is applied only to a physically admissible KKT refusal with zero near contacts and zero active nonfixed box bounds. Fixed coordinates are removed. Both derivative-only central difference probes require finite objective/gradient and finite deformation with positive determinant; probes are mathematical evaluations, not admissible trial states. Symmetrized Hessian must be positive definite. Exact original bounds are applied with fraction-to-boundary, initial trust-radius 1e-3, and at most four fixed backtracking trials. Full unchanged strict_trial_gate is the sole admission criterion; final gate independently recomputed, old state and dev history asserted unchanged.

    OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B frozen_separated_newton.py bounded-driver-refused-240.npz
    OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B frozen_separated_newton.py strict-frame150.npz

Frame240: PASS on first full alpha=1 Newton step. 200 free/25 fixed coordinates; Hessian eigenvalues min .6671568475256338, max184.26076691628865, condition276.1880772110473; linear residual2.541098841762901e-21; no box blocker. Original stationarity1.4548406401415664e-6 →1.992180580250762e-12; complementarity0; objective delta−2.5118362251275173e-12; max dimensionless shift6.625056113707117e-7.

Final gate physical sample gap +.00047596762796991987R, buffered +.00047586762796991987R; numerical witness0; min J .9992041951590183, volume ratio1.0000139958890015; zero near contacts, active bounds, violating tets, uncertain tets or possible self contacts. All original thresholds preserved. No state advance.

Negative control: exact frame150 contact-bearing frozen snapshot correctly refuses this specialized separated-only path, reason not_separated_inactive_box. This avoids weakening the previous active-contact handling. Frozen240 passes, but no subsequent trajectory outcome is implied. Raw evidence separated240.json and separated150-refusal.json.
