# Small-exemplar stochastic tiling with analytic contrast normalization

Research only, original CPU model, no real assets, engine changes or GPU claim. Background: Brent Burley, *On Histogram-Preserving Blending for Randomized Texture Tiling*, JCGT 2019, https://jcgt.org/published/0008/04/02/. This is a narrower elementary mean/variance calculation, not a replication of that paper's histogram transformation or a novelty claim.

## Model

A periodic 32x32 scalar exemplar supplies four independently hashed integer offsets at adjacent nodes of a square blending grid. Smoothstep tensor weights w are nonnegative and sum to one. Methods: (0) plain repeating bilinear texture; (1) ordinary smooth 4-tap patch blend; (2) mean-centered variance-normalized blend, mu + sum(w_i*(X_i-mu))/sqrt(sum(w_i^2)). If samples are drawn independently from an identically distributed stationary population of variance sigma², the normalized blend preserves mean and variance in expectation; finite exemplars, correlated offsets, and non-Gaussian tails need not satisfy these assumptions. No histogram, hue or joint channel preservation guaranteed. Unclamped sample range is deliberately reported. Each normalized and ordinary query reads exactly four bilinear exemplar samples, with extra scalar math in normalized. Plain repeat reads one.

## Reproduce

```
node benchmark.js 48 > results.json
node benchmark.js 16 > results-grid16.json
node benchmark.js 16 heldout > results-grid16-heldout.json
```

Each invocation evaluates 4 independent seed exemplars per each of five families (synthetic sand, directional grain, moss, brick, intentional L-shaped mark), three methods; 192x192 output positions per method, 600 near-seam and interior pairs, 160 moving oriented pixel footprints (20 paths x 8 frames). Total 6,635,520 output positions across 180 output images; 28,800 moving footprint samples; 108,000 seam and 108,000 interior pair comparisons. Comparison is 1,024 stored scalar values and one mean versus 36,864 output scalar values at the same lattice sampling scale (36x output area, same texel resolution; not optical super-resolution and not recovery of new original detail). Integer hash parameters constant. The exemplar samples are floating values; no actual compression, byte packing, shader ALU/bandwidth or render timing measured. The two grid experiments use the same discovery seeds; select 16-unit grid to reduce repetition and hold it for independent 4-seed follow-up.

## Held-out results (average of 4 seeds per family, 16-grid)

| Family | Source SD | Ordinary SD | Normalized SD | Normalized autocorrelation x/y at +32 |
|---|---:|---:|---:|---:|
| Sand | .071600 | .053154 | .071555 | .00018 / .00515 |
| Grain | .075845 | .056095 | .075396 | -.00863 / .05258 |
| Moss | .058701 | .043616 | .058693 | -.00022 / .00728 |
| Brick | .151574 | .112307 | .151123 | .02040 / -.00039 |
| Mark | .196799 | .145914 | .196246 | -.01199 / .00533 |

Plain repeat autocorrelation exactly 1 at the 32-unit exemplar period. At 48-unit blending grid, stochastic normalized autocorrelation still ~.48-.55; changing grid frequency matters. Held-out stochastic normalized mean deviation at most .00004 and aggregate SD relative difference <.60%; ordinary SD drops ~26%. Other correlation lags, larger domains and subjective repetitive features not exhaustively evaluated. Boundary continuity follows analytically from smoothstep patch weights, evaluated finite differences across three vertical grid boundaries. Stochastic normalized near-seam RMS .00009-.000122 for x±.001 vs sampled interior .000133-.000204. This is not a proof that all gradient artifacts are absent.

For each method compare its own unfiltered point to its own independently denser 24x24 midpoint integral over moving rotated rectangular footprint (length 1-8 and aspect about 3:1), plus 16x16 convergence diagnostic. The 4x4 midpoint footprint uses 16 evaluations, each of 4 exemplar samples for both blend rules, not equal work to point evaluation. In sand/grain/moss normalized, point temporal residual RMS .02446/.01680/.01492; 4x4 grid .00357/.00226/.00188. Ordinary at same filtered budget has lower numerical residual (.00264/.00165/.00140), but also loses ~26% contrast. Reference convergence in stochastic normalized at most the per-seed maxima in output (mean per-family maxima .000604/.000311/.000416); more analysis of large footprints and native image mip filtering needed. This measures numerical temporal filtering error against same synthesized field, not perceptual reconstruction vs an unavailable true high-res texture.

## Deliberate failures

Same scalar variance is not sufficient to preserve identity: original brick dark pixel fraction .02557 vs normalized .04313, intended mortar mask intersection over union only .01076; original L mark dark fraction .09546 vs normalized .07907, intended L mask IoU only .03322, and .005737 unclamped samples outside [0,1]. Ordinary IoU even lower (.00688/.00528 respectively). Intentional marks cannot be inferred from exemplar statistics. Keep seams/cracks/letters/brick arrangement in authored structured layer; synthesis only for explicitly designated stochastic residual material. No RGB/PBR coupling, automatic classification, anisotropic hardware filtering, mip chain, actual subjective or GPU acceptance. Candidate for material-specific research, not global/default change.
