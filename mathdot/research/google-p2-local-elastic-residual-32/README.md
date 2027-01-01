# Google P2: residual-certified local scalar elastic update (round44)
32 distinct canonical identities,32622 primary selected lines; cumulative4441/11003 sorted ID+LF FNV1a64 9554b89226d8711a. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2410.01741 CompactForm.lean 7e70185af3e548c0b29dfa45cc35db1efb4e3344 L1272–1281
- 2409.14108 TwoDimJordan.lean 0268a75c86c2fd27e42d09a3411e3fe3266826bf L875–884
- 2409.09334 ConcentrationAndExpectation.lean b622500b25ea8c0b2411985f0710c7458b7f7baa L682–691
- 2409.08403 BoundsAndTrees.lean 0a9da32e658335feb48a15c195ef15ac23bdd8e5 L1028–1037
- 2409.02969 SetMetrics.lean dc8363662a6e42a7413832850a5ed6fd3f3f17fd L654–656
- 2408.17387 GaussianConditioning.lean fde3f80ca2b2988d5e934b4e13e1d54223ed24a4 L923–932
- 2408.14759 MovingHorizon.lean 75ac2617b1c27b2af16bc31a006a1b925295c882 L920–929
- 2408.10338 TreePolyFormulaCore.lean 33cbdb19648c486663d06958af4bebaf1ff8811d L1345–1349
- 2408.09634 PartialRegression.lean fd18559628c60afb0228d5fb109a01015bc29c92 L540–549
- 2408.04779 RightInverse.lean f7ade424e1214042e26240201d30ecabba002587 L898–907
- 2407.20128 SpectralNorm.lean df0be9e1a2e807aea70c82fd5ef301814cdc2041 L973–975
- 2407.20023 PrimeSquareBounds.lean f82b8f3ad9b10b06eb80a67648d8c937dc649090 L1050–1059
- 2407.12225 LtiComparison.lean 7bc4f982238f91c3da5ba2c40cbddde2e6f7c3bc L968–977
- 2407.08392 EulerLinear.lean f7cf282050c14c2455d254fcdc792675b1fc6119 L764–768
- 2501.00726 Subproblems.lean f62904ce15891e98ad8192fcd131a9b5b2b5319a L688–697
- 2412.19557 SecondOrderCalculus.lean 114b8af3d8c53d69cbb1ea0e31801c0b4b9420c8 L481–490
- 2412.17230 DiscountedDARE.lean 038a947e652f46587681ccaa8b0c8a025fe9149d L1019–1028
- 2412.16163 TimeInvariant.lean bd248497b2974d71172c9dd101063da81df637ca L1043–1052
- 2412.06037 Errata.lean 081e8ce73fea66285f45a59915f7e6dca026c2db L959–968
- 2412.04155 StabilitySensitivity.lean e8a22083e11d627fa0a633926ad11a59879ce288 L1013–1022
- 2412.00659 LinearSystems.lean d0e459d273bb56abb2230a779f00a3bdfe0f250b L1116–1121
- 2412.00587 CycleBlockCovariance.lean c4b8775d84f63fa90e98e627f21f94d469412d6b L783–792
- 2411.19605 SwarmalatorModel.lean 80efc57c065867f3e8cd6e96e679c0fb80f992ac L317–324
- 2411.18219 Dissipativity.lean 5413391c07a4cbc83e9ea18611d3abb73e21c0d5 L719–728
- 2411.16947 Benchmarks.lean 748c3b6b1d67d56289f4f0f996b14ac0501f3ecc L271–280
- 2411.15889 MultipleShooting.lean a8e0382873abd82dfe6438811529b892a9f0c2d5 L684–693
- 2411.14603 LocalStability.lean 148170e857a6d0afa93499fef35a0d423434a0ac L1399–1408
- 2411.13767 Sumsets.lean 8f687324c638a351affb1a68b87aa5c3fdaa2163 L1355–1364
- 2411.08355 LpcSpatialDecay.lean 033882cdee99088ae0897d851a77d6f3e129aae0 L661–684
- 2411.07538 SoftmaxLipschitz.lean ce5a64a7b9daf652a5bd691012159926555a4a0f L746–755
- 2411.03828 ConvexDispersiveOrders.lean 0a7c2cec88905e644498fb79515756da2873e5e7 L1184–1193
- 2509.21378 Dispersion.lean 0b35a1d2b5473d77b30d75e7afe74ee9e0c438d1 L1404–1413

2411.08355 localized strongly convex graph perturbation. Scalar anchored chain A=I+weighted Laplacian SPD M-matrix, maximum principle ||error||∞≤||b−Ax||∞/μ, μ1. 512 chains N1024,128 each β=10^(−2+1.75g+1.75U),g0..3, edgeβ(.5+U), LCG731434, impulse node256..767. Ordinary full Thomas vs adaptive local Dirichlet radius2,4,...256 with zero outside, local+2 boundary residual≤1e−4 or full fallback. Local accepted128/128,128/128,104/128,0/128, max errors8.9974e−5,4.4387e−5,7.1372e−6, none. Average processed nodes incl failures/fallback14.74,142.10,917.34,2052 vs1024 (1.44%,13.88%,89.58%,200.39%); max err/residual .9831/.5863/.09545. HOLD weak scalar anchored local disturbance only, preflight stiffness/global/overlap decline, budget+full fallback. Full factor precompute and optimized sparse solve may win, counts not timing. No general nonlinear/vector/cloth/contact bound, no actual native/visual/GPU or proof claim.
