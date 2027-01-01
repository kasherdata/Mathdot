# Neutral strict mesh-refinement check, n3/60Hz: REFUSAL

One independently requested higher-resolution trajectory on cloud CPU, no changes to the final n2/60 strict driver, models, material, contact geometry, original bounds or thresholds. No engine/native/CCD claim. Stopped at first refusal; no retries or new solver repairs. Final n2/60 source and 300-frame evidence in STRICT_SEPARATED_60_RESULTS.md.

    mkdir -p n3-strict
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B neutral_dynamic_support_reference_strict_separated.py --n 3 --rate 60 --duration 5 --shape cylinder --sample-margin 1e-7 --capture-dir n3-strict > n3-strict/separated-n3-60.json 2> n3-strict/separated-n3-60-progress.jsonl

## Measured result

41/300 accepted; first strict refusal frame42, t=.7 s, sample_primal. Accepted path volume error6.66134e-16, min J .9999999999999986, max stationarity1.51046e-15, complementarity0, minimum physical sample gap .0077616113R. No optimizer non-success states, no retained material catalog (before loading). Last accepted numerical boundary check 238 nonadjacent candidate pairs, zero possible self contacts.

At first rejected trial, ordinary optimizer hit150 iterations, refinement3, 23 working rows, 6 retained material samples. Minimum physical gap +5.22796752555621e-8R but minimum buffered gap −4.77203247444379e-8R, below original −1e-8R threshold. Physical and numerical margin must not be confused: this is a buffered sample primal refusal despite positive physical sample gap, not a penetration claim. Numerical tet witness gap0, zero violating/uncertain/self contacts, Jmin .9891244089221728, volume ratio .9997393957966779. New KKT fallbacks are inapplicable to a primal failure and were not invoked.

Exact snapshot audit: all 196 nodes remain separated (min .00807698354810682R); 3 working material samples and 3 retained catalog samples (the same points by membership) violate buffered sample threshold, min at weighted sample index21 in working and4 in catalog. Weighted point [0.30843278,-0.87628065,0.31007819] dimensionless. This indicates insufficient residual convergence at first contact, but not evidence of root-cause solver improvement or loaded-state mesh convergence.

## Comparison, matching accepted frames only

First41 frame times shared, n3 hasn't contacted/loaded during these while coarse n2 already experienced contact. Max absolute centroid component difference 7.998727767700192e-5 m (0.0799873 mm); max world speed difference .061594704272283717 m/s. n2 minimum J .993358586299931, n3 .9999999999999986. n2 max volume ratio difference .000266359033391228 relative to n3. Gap differs up to .016501779332978084R from different mesh surfaces. Do not infer loaded-state convergence from these mostly unloaded overlaps; refined trajectory is refused, no valid frame42 n3 comparison.

Raw evidence separated-n3-60.json, separated-n3-60-progress.jsonl, separated-driver-refused-042.npz, n3-overlap-diagnosis.json. No PC, repository or CI changes.
