# Neutral strict time-refinement check, n2/120Hz: REFUSAL

One independently requested time-step refinement on cloud CPU; unchanged final strict driver SHA256 a3ddfcd4eb2126df17a517b17afba35b894edf53fcfa15eec627f9625126ca26, strict gate SHA256 56d99ca1dcd2ddff3589313e97345ec205c61c6c34adf6c57eeaf373d903d257. No changes to model, geometry, material, bounds, thresholds or solver paths. Stopped at first refusal; no retries, additional tuning or repair. Numerical sampled-time neutral fixture only; not native/CCD/game-wide claim.

    mkdir -p n2-120-strict
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B neutral_dynamic_support_reference_strict_separated.py --n 2 --rate 120 --duration 5 --shape cylinder --sample-margin 1e-7 --capture-dir n2-120-strict > n2-120-strict/separated-n2-120.json 2> n2-120-strict/separated-n2-120-progress.jsonl

## Measured result

79/600 accepted; first strict refusal frame80 at t=.6666666666666666 s, sample_primal. Accepted maximum volume deviation2.220446049250313e-16, minJ .9999999999999991, max stationarity1.731517084923792e-15, comp0, min physical gap .003033418546026345R, buffered gap .0030333185460263454R. Zero optimizer non-success states, no material catalog. Last accepted numerical boundary check126 nonadjacent candidate pairs, zero possible contacts.

First refused SLSQP trial reached150 iterations, refinement1, six working rows, no retained material catalog. Original gate min actual physical gap +8.679267382571965e-8R, buffered gap −1.320732617428035e-8R below unchanged −1e-8R tolerance. Positive physical clearance does not excuse inadequate original buffered margin. Numerical witness gap0, zero violating/uncertain/self contacts, Jmin .9980010979087098, volume ratio .9999219704185144. One original mesh node46 (matching working row1) violates buffered gap. No KKT or Newton fallback invoked: primal refusal is outside their declared scope.

## Matching accepted times only

39 common sample times (every even 120Hz frame through78 compared with original 60Hz frames1–39), ending .65 s. Every common frame is accepted in both. They are effectively unloaded, so not evidence for loaded-state convergence:
- Max difference in centroid components, local speed, volume ratio, minJ, physical gap and buffered gap: exactly 0 (parsed float values).
- Maximum world-speed difference1.2246721177733447e-15m/s; max stationarity difference2.41905885143067e-17; complementarity zero in both.
- Final admitted finer frame79 at t=.6583333333333333s is not a common sample time and remains effectively at rest (world speed1.2246721177733447e-15m/s). It is before meaningful loading, not settling after support removal.
- No comparison is made between refused fine frame80 and the accepted coarse frame40. Loaded-state/time-refinement and post-unloading settling cannot be established from this truncated run. Both spatial and temporal refinement checks therefore remain unresolved despite the completed coarse n2/60 candidate.

Raw evidence separated-n2-120.json, separated-n2-120-progress.jsonl, separated-driver-refused-080.npz, n2-120-overlap-diagnosis.json. No PC, repository or CI changes.
