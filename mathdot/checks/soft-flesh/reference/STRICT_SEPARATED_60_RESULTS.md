# Strict neutral separated fallback trajectory, n=2, 60 Hz: 300/300 admitted

Scope: numerical sampled-time cylinder fixture, coarse n2/60Hz reference candidate only. Not a proof of native behavior, visual quality, continuous collision detection, convergence under refinement, or game-wide stability. No model, material, dimensions, time step, original bounds or admission gate changed. One final purposeful full replay after separate frozen240 validation; no subsequent trajectories.

The new driver is additive: preserve the earlier bounded driver exactly, including original SLSQP/refinement, retry, one-step Newton, and then bounded active-set. Only after the prior solver declines and a *fresh* unchanged strict gate returns KKT unresolved with zero near contacts and zero active nonfixed bounds is the separated Newton called. Every returned candidate receives the original strict gate again before deriving finite BDF2 history, and only an admitted frame advances state. Previous history equality assertion unchanged.

Source pin: predecessor neutral_dynamic_support_reference_strict_bounded.py SHA256 e8e48c07c0cfd14507d4a2887c5a20813b2d5c333ae5963ad4fb474ff914344f; old strict_frame_gate.py Git blob 58bffd74138da88f610f5b0939ede3874ec31eaf. Earlier sources and pinned evidence: BOUNDED_FROZEN_150_RESULTS.md, STRICT_BOUNDED_60_RESULTS.md, FROZEN_SEPARATED_240_RESULTS.md.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B neutral_dynamic_support_reference_strict_separated.py --n 2 --rate 60 --duration 5 --shape cylinder --sample-margin 1e-7 --capture-dir . > separated-n2-60.json 2> separated-n2-60-progress.jsonl

## Measured cloud CPU result

- 300 of 300 sampled frames passed strict physical/KKT gates, status TRANSIENT_CANDIDATE. Prior bounded path stopped at239; original one-step Newton path stopped at149. Every original accepted row through frame239 exactly matches prior bounded JSON (which independently matched the previous first149 rows). Frame240 captured input arrays exactly equal frozen refusal snapshot (including NaNs in absent bounds). Frame240 full separated solver audit and recomputed gate exactly match independent frozen240 pass.
- Original Newton admitted83, bounded active-set admitted3 (150,162,166), separated Newton admitted60. No additional refusal snapshots.
- Max absolute volume deviation .003506702331734113 (0.350670%; original gate limit3%). Min J .8505245138220852 (> original .05).
- Max stationarity 9.968755537801676e-7 (< original1e-6), max complementarity3.4694176405086594e-9 (< original1e-8).
- Min physical sample gap +9.359666924835253e-8R; min buffered gap −6.403330751647469e-9R, within original −1e-8R. Worst numerical witness gap −9.73707270046642e-6R within original −1e-5R. Zero violating tets, uncertain tets or possible self contacts across all300.
- 70 optimizer non-success statuses admitted via original independent gate as in prior trajectories; no acceptance via optimizer status. End numerical boundary check: 59 pairs, zero possible contacts (not exact injectivity proof).
- At t=5 s, final stationarity2.80022158127049e-12, volume ratio .9999951789482079, min J .9986057174178454. Physical gap .03936209699291465R, no near contact or active bounds. Final centroid delta [−.0098420899, −.0085739616, .0000200406] m and max world speed .0388967707m/s: the moving specimen has not necessarily settled to original pose, so don't infer settled equilibrium.
- Max world speed over trajectory .17835360234578201m/s.

Raw source/evidence: neutral_dynamic_support_reference_strict_separated.py, separated-n2-60.json, separated-n2-60-progress.jsonl, separated-driver-frame150.npz, separated-driver-frame240.npz, separated-trajectory-compare.json, SEPARATED_TRAJECTORY_SHA256SUMS. No repository, CI or user PC modifications.
