# Shared-width RGB diffusion-profile fitting (variable projection)
Research-only offline synthetic test; no renderer change.

## Source
[Bärligea, Hochstaffl, Schreier, A Generalized Variable Projection Algorithm for Least Squares Problems in Atmospheric Remote Sensing](https://arxiv.org/abs/2401.02301), 2023 journal DOI [10.3390/math11132839](https://doi.org/10.3390/math11132839).
Read the pinned Google formalization `formal-papers-2024@386f845dce130a8604f86e8df99303918c544a9f/arxiv/2401.02301/Papers/arxiv_2401_02301/`:
- [MultipleRHS.lean:376](https://github.com/google-deepmind/formal-papers-2024/blob/386f845dce130a8604f86e8df99303918c544a9f/arxiv/2401.02301/Papers/arxiv_2401_02301/MultipleRHS.lean#L376) global minimizer equivalence for varying RHS/model matrices; :480 derivative column.
- [Errata.lean:106,148](https://github.com/google-deepmind/formal-papers-2024/blob/386f845dce130a8604f86e8df99303918c544a9f/arxiv/2401.02301/Papers/arxiv_2401_02301/Errata.lean#L106) QR complement projector identity and derivative counterexample. Correct right-hand side includes derivative in complementary subspace, see ProjectorDerivative.lean:543. README reports zero sorry and standard axioms, not independently built here; do not copy original erroneous equations.
- Mathdot renderer anchor: [subsurface_scattering.glsl:10–88](https://github.com/kasherdata/Mathdot/blob/a2bf73a1748e63e42417772f4653f2845a4bf5da/servers/rendering/renderer_rd/shaders/effects/subsurface_scattering.glsl#L10) hardcoded RGB skin kernel, sampling at :110–125. Existing engine uses fixed kernel constants, not this fit. This is a separate offline material-authoring experiment; not direct replacement or physically validated real skin model.

## What transfers
Classical separable nonlinear least squares: share two spatial Gaussian widths across RGB while fitting individual positive channel amplitudes; channel measurement grids may differ. For fixed widths each channel is exact two-variable NNLS in ideal arithmetic (check two boundary rays, origin and feasible unconstrained normal equation solution). Then search only two shared nonlinear variables instead of six independent widths. This constrained extension is a small original application, not a consequence of the formal unconstrained theorem. No borrowed Lean implementation. Grid+four local refinements not certified global nonlinear minimizer. Collinear/near-identical Gaussian columns make widths unidentifiable even when predicted profile is accurate. Normal equations applied only if determinant >1e-12 AA*BB; exact global coefficients not certified for near-collinear interior, where a QR NNLS or one-lobe candidate should be tested.

Profile uses nonnegative 1D radial-distance cross sections exp(-x²/(2s²))/s; common normalization constant omitted. Not a 2D radial BSSRDF, not an energy-normalized BRDF; no angular Fresnel, multiple-scattering, geometry/thickness, or actual material measurements. Positivity does not imply energy conservation. Real adoption needs calibrated measurement, physically normalized kernels, tail and integrated-energy checks, color fidelity, GPU implementation and visual tests.

## Experiment
`node experiment.js > results.json`; 300 seeded synthetic RGB profiles, three independently sized sampled grids (span differs), 28 samples/channel (9 for sparse-noisy), three comparisons: fixed widths .7/3, independent two-width fit per channel with the identical search grid/refinement, shared joint variable-projection fit. Calibration 16 independent noisy samples/channel across [0,8]; test 100 separately drawn noise-free samples/channel. These measure prediction NRMSE, not actual photorealism. Refuse shared unless calibration NRMSE <=3.5% and within +1.2 percentage points of independent; admit independent only if its calibration <=3.5%; otherwise abstain. Retain full measured profile / richer material fit, never silently use inaccurate shared approximation.

| Family (60 each) | Fixed mean | Independent mean | Shared mean | Shared admitted | Independent admitted | Abstain |
|---|---:|---:|---:|---:|---:|---:|
| True shared widths | 18.87% | 1.044% | .626% |59|0|1|
| Varying widths |31.56%|1.460%|12.932%|0|48|12|
| Third lobe |60.94%|6.103%|16.025%|0|0|60|
| Sparse noisy |24.43%|19.046%|12.100%|0|0|60|
| Near-coincident widths |23.87%|.329%|.299%|60|0|0|

Worst heldout error among 167 admitted profiles 3.170%; 133 refused. No shared admission exceeded 5% NRMSE or independent+2 points in this finite suite. However threshold is empirical, NOT a bound against adversarial/unsampled tails or domain shift. True shared cases have 1 refusal despite useful model; near coincidence admits predicted profiles, NOT physical width estimates. Using independent fit as unconditional fallback would fail third-lobe and sparse tests. Fixed pair here illustrative, emphatically not numeric comparison against native Godot skin kernel.

Cost: ~1,150–1,200 per-channel NNLS solves per independent or shared fit; joint+independent validation ~2,310–2,400, versus 3 fixed fit. No faster CPU claim. Accepted shared model stores 2 widths +6 amplitudes (8 scalars vs 12 for independent), and if used in discrete separable filtering, potential sharing of Gaussian sample locations across channels; GPU shader equivalence, convolution energy and visual gains not demonstrated. Distinct from prior rank-two reflection and skin dipole studies; this is a fitting procedure with varying RHS, not a scattering law.

**Hold:** pursue only where actual measured RGB diffusion profiles are available and positively match normalized 2D kernels, compare fitted profile to native material reference and per-channel models. No PC/main/default change.
