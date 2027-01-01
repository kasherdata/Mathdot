# Google P2 eight further graphics-adjacent sources — screened diffusion multipoles (HOLD)
Eight actual source-screened identities, disjoint from reconciled 3,193; metadata verified. Proposed 3,201/11,003, sorted IDs + LF FNV1a64 1983e28983159ddf. 8,196 module lines retrieved and selected statement/body passages examined, not full manuscripts or proof verification. Prior exact canonical receipt: [previous reconciliation](../google-p2-reconciled-delay-estimator/README.md). No P1 overlap claim.

## Source receipts
Repositories google-deepmind/formal-papers-YYYY; paths arxiv/{id}/Papers/arxiv_{id with period replaced by underscore}/{module}. Pins: 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413.
- 2106.04487 ExponentialCompression.lean blob1e784fb1416917cc110fa6001560e5979d9f8ed0 L1120–1149,1363–1394: Helmholtz annihilation/finite radial rank, homogeneous screened diffusion radial rank one in 3D. Applied candidate below.
- 2108.10411 KernelPyramid.lean blob7f94d3a94269f9bd4f7810ba1e44366c16fa4f4c L117–135,256–275: Gaussian scales halve, positive regularization SPD; ordinary multiscale RBF/ridge.
- 2204.09769 PolygonBijectivity.lean blob3b575497e84da091ad8081fd2634491bca321188 L74–114: positive Jacobian, smooth inverse continuous harmonic generalized barycentric map from positively oriented simple source to convex target; not arbitrary discretized UV cages/concave target.
- 2311.04065 UpperEnvelope.lean blob5087a06d27401ebad1b4955ed7272428b2fb5883 L354–403: residue sign and comparison-principle upper envelope specific 1D heat/radiation boundary problem, not general simulation.
- 2407.09834 GeometricMedia.lean blobd2e53a46881cdee177abd9587b0afe4b76720b18 L168–191,590–625: radial/tangent material tensor diagonalization, uniform ellipticity after positive eigenvalue floor. Ordinary anisotropic basis.
- 2509.02342 Diffusion.lean blob62b60c2ef813b97a9f48befc25ef9271cdf8b6b6 L462–489,629–648: Perona–Malik exponential diffusivity, exponent range for decreasing positive diffusivity; ordinary edge-aware bilateral first.
- 2509.15512 PartialProjection.lean blob15be37e7568c5808d1f8a5ddf1829ea49956eff1 L493–529: SVD projection fixed clutter directions, covariance-weighted Frobenius tail exact; removes desired signal too.
- 2606.30230 RegularizationBounds.lean bloba3b701c1c0acc592b2ba2e225b1cef86d5699d00 L312–342,663–703: reconstruction risk envelope (sqrt R+sqrt(ε(1+L_G²)))² with global Lipschitz/finite moments, not visual super-resolution proof.

## Calculated mathematical analogue
Homogeneous kernel exp(−κr)/r, degree2 angular approximation versus ordinary weighted-centroid monopole and quadratic Cartesian Taylor. 3,200 synthetic 64-source smooth/lopsided clusters, radius/distance .05/.15/.3/.5/.8, dimensionless κR .1/1/3/6. Direct per-source angular sums in study.mjs are mathematical analogue not an FKT or aggregated implementation timing test. Run node study.mjs. Coordinator independent replay matched rounded results, all pass counts.
| Relative result | Monopole | Ordinary Taylor | Angular |
|---|---:|---:|---:|
| overall RMS | .18350 | .07534 | .08033 |
| ≤1%, of 3200 | 1609 | 2475 | 2456 |
| worst relative error | .9496 | .8172 | 1.7109 |
| rel radius≤.15 RMS | .018565 | .001022 | .000873 |
| rel radius≤.15, ≤1% | 1056/1280 | 1280/1280 | 1280/1280 |

At rel=.3,κR=6, Taylor RMS .02768→angular .02029 but 1% passes79→90/160. At rel=.8,κR=6, .29968→.33578, passes12→3. Overall angular wins1436/3200. Actual aggregation would store 9 real angular coefficients vs 6 symmetric second moments + known normalized monopole1 (un-normalized 7). Angular coefficient precomputation depends on κ. No general benefit, HOLD offline homogeneous diffusion only; not arbitrary skin/tissue/cloud transport, native/GPU or visual/performance claim.
