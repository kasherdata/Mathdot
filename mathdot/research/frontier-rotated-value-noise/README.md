# Rotated anisotropic quadrature and continuous node morph

Run `node benchmark.js`. Original synthetic quintic lattice value noise, not a GPU renderer. Each footprint is an arbitrarily rotated rectangle. Compare 4×4 Gauss-Legendre to 8×2 and 16×1 (all 16 noise evaluations) choosing long-axis concentration. First 400 training +800 held-out samples in four aspect-ratio families, rotations over the full circle; 96² versus 64² reference disagreement at most 1.36e-5 heldout. Held-out RMS baseline→hard specialist (square and moderate unchanged): elongated .041700→.006683; needle .051603→.001099.

Adversarial temporal checks 480 pairs around ratio thresholds 5 and 18, with ±.0001 change only: hard switch jump as much as .14048/.04229, temporal residual RMS .037808/.009037 instead of baseline 8.07e-7/3.75e-8. Reject hard dynamic switches despite spatial gains.

Continuous variant pairs the 16 quadrature nodes in index order, smoothly interpolates coordinates and positive weights across ratio bands 3–6 and 12–20, preserving endpoint rules and total weight. On 960 disjoint cases, RMS:
- ratios 3–6: .034353→.025467
- ratios 6–12: .039102→.007150
- ratios 12–20: .044809→.005055
- ratios 20–60: .044011→.001524

For ratio perturbation .001 across transition bands, temporal residual modestly increases vs 4×4 (.00000589→.00002092 and .000000220→.000001575). Continuous does NOT mean zero error or reduced flicker under all motion, arbitrary angle/axis exchange or general noise. At same 16 point evaluations, interpolation overhead is additional; no GPU timing. A separate 720-case study compares 32-point fixed rules (8×4, 4×8, 16×2, 32×1) vs crossfading two 16-point rules only in transition bands. The crossfade is inferior to appropriate static 32-point rules spatially even inside transition bands: 3–6 RMS .01653 vs 8×4 .00650, 12–20 .00454 vs 16×2 .00115. Maximum reference disagreement 4.85e-5. Keep continuous node morph as research; hard switching HOLD; 32-point crossfade HOLD. Applicable only to this known procedural noise and rectangular box footprint model. No subjective images, native shader, or novelty claim. Background: Paul Heckbert, Fundamentals of Texture Mapping and Image Warping, https://www2.eecs.berkeley.edu/Pubs/TechRpts/1989/5504.html .
