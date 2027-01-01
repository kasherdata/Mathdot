# Google P2 eight further source screens — HDR highlight declipping (REJECT)
3,209/11,003 selected-source identities proposed after 3,201; all eight new IDs verified in metadata, zero overlap. Sorted ID plus final LF FNV1a64 4a7e513dba9fd130. 10,590 retrieved module lines, selected statements and bodies, not complete proofs.
Repositories google-deepmind/formal-papers-YYYY, paths arxiv/{id}/Papers/arxiv_{id with period replaced by underscore}/{module}. Pins: 2024 386f845dce130a8604f86e8df99303918c544a9f; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413.
- 2402.03237 SaturatedFrameAlgorithm.lean blob0429ed150b997dfdd8ff6cfcd407766047b4cd9a L541–584,656–679,816–845,1331–1365: saturated measurement recovery; modeled comparison below.
- 2512.21656 GeneralRegularity.lean blob5a7777d4bcafce5a285c0f8a0489515c06a19663 L153–185: Coons volume sufficient Jacobian bound whole domain F,M,τ and F³+3MF²+3FM²<τ. Related cage QA already done.
- 2501.17590 ExtrapolationOperators.lean blobeeb6710ddee96e52bc7daad24b74a90bb7270a03 L1194–1207,1323–1347: smoothness blend least squares extrapolation/closest node. Ordinary limited extrapolation; zero indicator/discontinuity.
- 2607.29525 PointwiseRecovery.lean blobc186cd1c3c0c88fcd466009d01ff3fddd512f4a4 L530–558,823–858: plug-and-play recovery conditional restricted injectivity, compact prior/noise covariance/contraction. No unknown detail guarantee.
- 2411.10808 Denoisers.lean blob262a5746ffb7b2de7b5d02ae44711d691b8d205f L161–195,275–294: symmetric normalization of PSD kernel with positive degrees, similar row-normalized NLM. No unconditional improvement.
- 2502.13038 CommutatorApproximations.lean blob2fc11a5fd7d593b893ae7234425a78ee3585be27 L1048–1082: small-angle orientation estimate via matrix commutator needs distinct spectra/axis/normalization; ordinary quaternion/eigenframe.
- 2604.02925 BarrelGeometry.lean blob53b71b5792805e56b1e9719a647548d0a093cc72 L571–587,620–644: exact integral squared affine radial profile; standard frustum volume.
- 2607.16003 SpectralAndWeights.lean blob6a149aecc1a471bc95a801a9b33e04cf35f32bab L358–384: stable rank/coupled weighted iteration; diagonal preconditioning/QR baseline.
## Numerical witness
2,880 synthetic known-angular-lobe cases, 24 directional samples, 128 independent directions evaluate normalized radiance RMS; Gaussian angular widths .16/.45 rad, amplitudes 1.2–2,3–5,8–12; clipping at1, noise ±.005, width mismatch ±20%. Source-inspired iteration uses optimal frame bound α=β=2/(A+B) with unsaturated rows as equations and clipped rows one-sided. Compare naive clip LS, ordinary unsat LS, source64 and512, exact constrained LS, extra physical exposure bracket (1/16). All finite. No full source algorithm/convergence refutation, model specialization.

| 960 cases each | unsat LS | source64 | source512 | constrained LS | exposure bracket |
|--|--:|--:|--:|--:|--:|
| noiseless | 5.29e-16 | .55940 | .36787 | 5.29e-16 | 3.42e-16 |
| noise | .02288 | .56110 | .36894 | .02065 | .005353 |
| wrong width | 1.43757 | .56472 | .40016 | 1.43414 | .21883 |

Noisy within1% passes793,9,276,793,913/960. Width mismatch source iteration can outperform extrapolating unsat LS but still bad, bracket strongest and itself uses extra measurements (39/960 within1% when wrong width), no claim unknown detail repaired. REJECT renderer approach; retain ordinary calibrated exposures and justified direct constrained fit. Run node study.mjs; coordinator replay reproduced all aggregates and pass counts. No native/GPU/visual/timing or proof verification claim.
