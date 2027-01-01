# Google P2 round28 — thin-film flow and ripple dynamics
32 distinct new works, 26412 retrieved LF-split primary-module lines. Proposed3929/11003; sorted ID+LF FNV1a64 6e7ad8cf04a15412. Source screening, not proof verification.

2506.16987 ThinFilmPDEs L80–128,488–549: falling liquid film (Benney) flux q=h³(2−2h_x cotθ+h_xxx/Ca)/3+Re(8h⁶h_x/15−2h⁴f/3), h_t=−q_x+f. Linearized at constant H, f=0: λ(k)=−2iH²k + Ak²−Bk⁴; A=8Re H⁶/15−2H³cotθ/3, B=H³/(3Ca). Dimensionless vertical H=1 Re=.5 Ca=1: A=.266667, B=.333333, kmax=.6324555 cutoff.8944272, max growth .0533333, amplitude ×1.7046 at t=10 vs pure advection ×1; k2 damped to2.95e−19. Ordinary lubrication theory, restricted asymptotic long wave/small Re source regime; illustrative constants are not real-life calibration, no arbitrary physics, contact lines, splash or 3D fluid claim. Explicit centered fourth derivative Δx=.1 capillary-only dt≤3.75e−5, ~444× smaller than 1/60; ordinary semi-implicit Fourier or IMEX FV better. Conventional wetness shaders and advected masks must be compared first at visual scale. HOLD; not requested to implement.

Secondary: 2509.07537 two-component fBm variance |t|^(2H), ordinary correlated spectral noise. 2403.17322 coordinate-increment discrete gradient telescopes energy, symmetry shown only under separable potential hypothesis; no universal collision stability. 2406.12493 integrated stochastic rate for event timing, known. 2110.07054 finite-volume CFL positivity witness not arbitrary solver bound. No renderer/hardware/performance measurement.

google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/ID/Papers/arxiv_ID_underscore/module.
```
2401.02511 ConvolutionCalculus.lean 584–655 9e893ac9be94a82b2ee9f9902b57f64a5936ee8e
2109.04937 ConformalGeometry.lean 68–93 723b8acaf6414ef3da8473ea7e1e06e21c49dff2
2410.20093 OscillatoryGaussian.lean 904–945 bc4fd0b1b5bf0eb8df66ad00a474bc1ac2c84ba0
2601.18355 GeometryPotential.lean 418–449 d6d027d2a7b299ce5e7ff236149b511a06a7e229
2109.12402 ActionAngle.lean 152–180 0a660467fa0d1899d4e23431644ce0bd0a09e20d
2108.11741 EnergyCounterexample.lean 400–435 452dbabbd33485d741c9d1e143fbfa80c1651c07
2103.08156 WeightedScales.lean 64–89 5be862828935107cb64cfd1deb77fc2e844fce8b
2211.09709 MatchingBeating.lean 336–388 5b1575a06dbba6e8e9aef0d73dfcf96c96305caf
2403.17322 CIDGScheme.lean 655–714 ccc4fba59255e24486bec3f263520436b6549d01
2506.16987 ThinFilmPDEs.lean 80–128,488–549 5818d299d1f1c48d25ecd823d12ce8f5c7d2f8de
2110.12021 CoupledOscillator.lean 114–145 ebcfd344d14e29ae21622875af392a126b4754ab
2104.09464 ErrataCounterexamples.lean 98–132 497c423d8c2c5dac59424e8dd991056c4be12bbf
2212.11013 CoordCalculus.lean 268–320 0f7b3b28e084ab368261f2390c0eb4308c075fac
2212.09634 Laplacian.lean 109–156 df48440e074f92ff20db1b39bc059648bdafba8a
2305.11136 DividedDifferences.lean 579–607 fa836926e22ec412a5ee8404a0cdddbeeea5d0a3
2407.06919 CharacteristicFields.lean 105–159 3adde07a66a933ce1918cfc3dfd7f45b43c3e065
2404.18457 ViscoelasticBarAndViscoplastic.lean 418–462 846b317d7b3e38032afd649f889e00bc944d8c0a
2509.07537 MatrixFactorization.lean 62–142 68519bbdc9d8e9a3540f3e40d9975d71ae707e6c
2110.07054 FiniteVolumeUpwind.lean 1266–1320 29adc12158f99de0d9d46af014da14eb5371d195
2108.07423 DiscreteMaps.lean 859–895 463a3beb050fd046f157eaed234c42bc3d4ca66d
2301.02269 OscillatorPhase.lean 484–520 ebd3fc4c98f1482a82433fd7890e3e6139ad24c9
2208.09995 OscillatorExamples.lean 221–269 dfda3c40dbd3bed1c903d2d593e3d937b94bc3ce
2309.11660 Examples.lean 550–580 66dcf4006a1806f37bfa69c4d22718f34a5328da
2207.05625 RarefactionSplitting.lean 730–775 f266f04bdf8a899f60dfe611ad38ffbc5ee69042
2406.12493 TimeRescaling.lean 72–136 0695ae36223043970ff0c9558be7e5e40289b6a6
2404.11251 FastLimit.lean 115–150 7ed5fb3f287a4174a6c656ff2a8e208eacfc8ad6
2109.04296 CubicSpectrum.lean 165–206 eb93ab37a414685d91ebda9ef59c8e730d41165f
2106.07388 Hierarchy.lean 111–150 11d53d1b61c8cedb63387d11e2e8df100cd8fb70
2102.10943 MonotoneProjection.lean 64–95 a29f98fa3c531e8e24ae96bd8437341ef160cea2
2501.17054 PDE.lean 234–280 5d345685592a5a0983142d2078629362368f7a0e
2303.10061 NladSemigroup.lean 123–171 0c3ab015b5d95c1a16130e9feb1344fda633814e
2402.00246 StochasticTransform.lean 120–164 cb8e12f8c67b541a0399a403148c37def6502cf7
```
