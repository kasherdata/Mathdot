# Strict bounded fallback trajectory, n=2, 60 Hz

**Scope:** numerical sampled-time neutral fixture only; not complete physical validation, exact CCD, native engine, or GPU acceptance. One purposeful 300-frame attempt; stopped at first strict refusal. No geometry/material, time step, model, bounds, or gate changed.

The separate driver uses original ordinary SLSQP/refinement/retry and one-step Newton first. Only when original Newton returns no candidate and the existing gate says KKT unresolved does it invoke the already tested bounded active-set fallback. It calls unchanged strict_trial_gate on any returned full trial, then derives finite BDF2 state and advances history only on admission. Frozen150 source pin and solver evidence are in BOUNDED_FROZEN_150_RESULTS.md. Original strict driver Git blob SHA 56dbea83dc06c0adf50c92773cd4e308b2913808; frozen_active_set_newton.py blob 4d645d494cb61c96b9298e3f49fb893bd2fca568; gate 58bffd74138da88f610f5b0939ede3874ec31eaf. Prior bounded solver and its frozen evidence are separate additive files, required for reproduction.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B neutral_dynamic_support_reference_strict_bounded.py --n 2 --rate 60 --duration 5 --shape cylinder --sample-margin 1e-7 --capture-dir . > bounded-n2-60.json 2> bounded-n2-60-progress.jsonl

Results:
- 239/300 frames admitted; new strict refusal at frame240 (t=4s). Previous strict Newton-only trajectory admitted149. First149 accepted rows exactly match prior JSON. Captured driver frame150 matches independent frozen150 snapshot element for element (including NaNs in absent bounds); full frame150 bounded solver audit and recomputed gate exactly match independent frozen150 output.
- Existing Newton admitted83 frames; bounded solver admitted frames150,162,166 (2,1,2 iterations respectively). No further bounded admission before refusal.
- Accepted maximum absolute volume deviation .003506702331734113 (0.350670%). Min J .8505245138220852. Max stationarity 9.96336911640583e-7. Max complementarity 3.4694176405086594e-9. Min physical sample gap 9.359666924835253e-8R. Min buffered gap -6.403330751647469e-9R. Worst numerical witness -9.73707270046642e-6R. Zero violating tets, uncertain tets or possible self contacts on all accepted frames. 70 optimizer non-success statuses admitted only because original independent gate passed, not because status was relaxed.
- Numerical self-contact end check on last accepted state: 61 AABB nonadjacent candidate pairs; zero possible contacts (not exact injectivity certificate).

## New refusal and next useful question

At frame240, support is separating: no near contacts and no active bounds. Physical sample gap +.00047601124889506963R, buffered +.0004759112488950696R, numerical witness 0. Jmin .9992040521197109, volume ratio 1.000014001407626, zero violating/uncertain/self contacts. Complementarity 0, stationarity 1.4548406401415664e-6, exceeding original 1e-6 stationarity gate. Old and bounded solvers refuse empty active contact set (invalid_active_set, invalid_contact_set). Thus physical separation passed but equilibrium did not. Snapshot bounded-driver-refused-240.npz preserves the refused trial and prior accepted BDF2 state, exact bounds, catalog and multipliers. No more trajectory retries or threshold changes. A separate ordinary unconstrained/box-only Newton diagnostic on this exact snapshot could investigate that distinct case if authorized, but is not demonstrated here.

Raw evidence: bounded-n2-60.json, bounded-n2-60-progress.jsonl, bounded-driver-frame150.npz, bounded-driver-refused-240.npz, bounded-trajectory-compare.json. Only cloud CPU used; no repository, PC, or CI modifications.
