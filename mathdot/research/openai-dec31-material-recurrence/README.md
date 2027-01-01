# Dec31 finite-translation recurrence and animated material atlas (REJECT general recurrence)
## Source receipt and transfer
Pinned [arithmetic tensor XXII](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/The-arithmetic-tensor-curve-December-30-2026/XXII/paper.tex#L19045-L19155), blob60ba707021b2937e8145aa1649dfd83f602c4799, L19045–19155. Finite translation coefficient span via Cayley–Hamilton recurrences and exponential Jordan expansions. A polynomial envelope degree k needs root multiplicity≥k+1. The separate engineering analogy is ordinary known off-grid shared harmonic basis plus linear envelope for a scalar animated material atlas, not paper graphics work.

### Calculated atlas comparison
24×24 texels, 48 training times and 47 heldout midpoint times, 9 scalar coefficients per texel, four original families. Exact QR basis for two off-grid prescribed harmonics times linear envelopes, ordinary DCT9, DFT9, rank9 PCA with midpoint basis interpolation (cubic interior, linear edges). Format is [train RMS, heldout RMS, heldout max] in results.json. No quantization/texture lookup/basis metadata/runtime cost measured.
| held-out RMS | prescribed analytic basis | DCT9 | DFT9 | PCA9 |
|--|--:|--:|--:|--:|
| known shared off-grid harmonics+linear envelopes |2.19e−16 |.010642 |.023903|.0003545|
| spatially varying frequencies |.022046|.020380|.018636|.013514|
| translating two Gaussian puffs |.006815|.005564|.012532|.003152|
| ordinary four on-grid harmonics |.018348|.017538|2.136e−16|.0003342|
Known analytic authoring exact; ordinary exact FFT for on-grid and PCA for varied controls. 9/48 ideal scalar temporal coefficients ≈81.25% reduction only, no benefit inferred from that figure.

### FP32 counterexample
q(z)=(z−1)∏_{w∈{1.3,3.25 cycles/s}} (z²−2cos(w·dt)z+1)²; use angular w·dt in radians. Degree9 recurrence seeded with nine exact initial samples rounded to binary32. Separate-rounded FP32 recurrence for a known scalar over2s: max absolute errors .00609/15.8127/1.596e18 at 24/48/120Hz; first >.01 at sample16/15 for latter two. Ordinary shared 2D oscillator rotations max errors2.08e−7/2.60e−7/1.22e−6. Oscillator state uses separate FP32 rounded steps, final scalar combination double; recurrence fully separately rounded; no GPU or FMA claim. Direct analytic evaluation exact reference is strongest ordinary baseline. This is practical warning against high-order recurrence despite exact mathematical identity, not theorem refutation.
Run node study.mjs; coordinator independently reproduced numerical values. HOLD specialist ordinary authoring only, REJECT high-order recurrence/general compression, no real material rendering, memory/time or proof verification.

## Further selected source windows (no count increment)
Exact pin a2bbc6fd79ca59f967fa6599169d1e688ca75185, path prefix preprints/The-arithmetic-tensor-curve-December-30-2026/.
- XXII/paper.tex blob60ba707021b2937e8145aa1649dfd83f602c4799: L6500–6620 regular-chain/phase discriminant; 11000–11120 triangular inversion; 19000–19225 finite-translate matrix coefficients/recurrence; 25000–25120 rank/submodular slots; 31000–31120 positive pencils/disk phase interval; 35000–35120 Haar smoothing; 40000–40120 shell locality.
- XXVI/paper.tex bloba544e1d297458ecdd759c8e02bd750e41f5c199c: L18000–18120 threshold pivot scaled orders and 25000–25120 calibrated insertion/marks. No direct transfer justified from these other windows.
