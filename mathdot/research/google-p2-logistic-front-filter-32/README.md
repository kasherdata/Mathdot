# Google P2: logistic-front box filtering (round43)
32 distinct canonical members,32344 selected module lines, cumulative4409/11003 sorted ID+LF FNV1a64 26c666814aad9278. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2307.06539 ErrataWitnesses.lean 7e56702178b150699b2296d38980827a0fa5ec84 L955–964
- 2306.13666 EquilibriaAndJacobian.lean de402f8c8d40c1d0dfaef516c9dc75462d2db5ef L469–478
- 2404.04454 AmortizedBound.lean 5ff962de7d32b7cf9cc1d6862e2f5d5c726ec2c5 L738–747
- 2404.00683 PrimalDual.lean 90b07016afd08027f59705e099501418547edb4c L843–852
- 2403.19959 TravelingWaves.lean 1cfd8b124bca58e061489a8f84ebaf991fa29226 L1131–1147
- 2403.19909 CartanHamilton.lean 5eafccd589ae1caa00dccaab0f320551d4152f2d L675–684
- 2403.18528 GridInterpolation.lean 57129293121fefde9acb6f3acd9e4b2212f1f3f8 L770–779
- 2403.16243 SumToOne.lean 29dc57679d5c73ae9862eb9562652d9435586b19 L819–828
- 2403.11248 StandardLagrangeDuality.lean cff34ef2d9b76e0fa3ce44bb4d6190484b83c766 L448–457
- 2403.11175 PosteriorVariance.lean 6ce67f9cadb0282f7f5747d6ed6bb2646edae7d0 L898–907
- 2403.09473 SynchronizedBehavior.lean aac29f386143a7fb7cdd95d022e9ea13640f1c31 L1433–1442
- 2403.05254 FourRegularTight.lean 256e42da4a44dc9ffe9d409e7d5f80b3d2fcbf07 L638–647
- 2403.05044 SingleTrait.lean 1b2819c9f4a3498d61b6e389afc71baeb8380c5f L1217–1222
- 2402.15976 RadialShellWave.lean 45d743f64d86edcf1d7a3b2bfff4b96ca50ed50e L1040–1043
- 2402.08850 Conditions.lean 87fbad64bb223060b2b1c30f9ebac70bc0a25bf1 L856–865
- 2402.08813 BellmanContraction.lean 93684ae3c357240045aba665225005285494e713 L1123–1132
- 2402.06068 Characterization.lean 8c44dab7520953009535c37bc1ff3d3510f42767 L1230–1238
- 2401.17102 Wavepackets.lean 0c8610a3b24cbd85695e66d585401fc5c5ba3c2a L1209–1218
- 2401.13831 CobbDouglasSol.lean 95a9d6c70ea005b4e232a77429780f756429d359 L199–204
- 2401.12984 MatchingSpectral.lean 5b33f4db47ab6e8bc0ca047e6a01691313af5286 L631–640
- 2401.12764 OneStepBounds.lean ad85fae8b6442c37f3d159b21633ab09925f47b6 L825–834
- 2407.06712 Geometry.lean f18150c7fad0d98925a92771c0f3e8327bc2c0b0 L1018–1023
- 2407.04436 PerformanceMetrics.lean 5667b3230e435b3c2f270816925e5c69f554b0fc L934–943
- 2407.01969 FixedPoints.lean 7a1e2dff0689130ad88a6e7fdcef836e5176acd2 L857–860
- 2407.00593 MinkowskiReference.lean 20d33eed5c7b9b9ed8e650da9e6f20ac86d6d9f3 L941–950
- 2407.00354 WellPosedness.lean 60e24c8eeed28e34d53eb5d9f60826ed4c2b6a85 L1052–1061
- 2406.17089 Closure.lean f1e341c3963de9e602487f7e3967032fae31e705 L771–780
- 2406.16887 StrongOperatorDifferentiation.lean a2501bd59fb09860c7db7af41eed545713810ecd L994–999
- 2406.12856 Numerical.lean facf9c57489d784859e54c8b5f085a78ca554c41 L1386–1395
- 2406.04558 OscillatorFlow.lean 6f69d8797146a51dfe735f9aa49eb89d67adf913 L554–563
- 2405.18577 MoreauBounds.lean 237245f05984ed49391286fd885e76663b35d749 L796–805
- 2405.18222 ClassicalAlgorithms.lean 4b87791a4bce098356a0a959861eedaa854c54cd L1437–1446

2403.19959 TravelingWaves L1131–1147 exact logistic Burgers traveling wave motivates ordinary authored one-dimensional mask box filter, not fluid solver. 8192 calculated F32 inputs LCG3204931, c±16,h=10^(-3+5U), exact F64 mean[softplus(c+h)−softplus(c−h)]/(2h). Reflect c≤0, softplus=max(z,0)+log1p(exp(−|z|)), h<.01 midpoint1710. RMS midpoint/4tap/8tap/hard-box/stable F32: h<.25(4001) .00007449/.00000464/.00000116/.106217/.0000001614; .25–4(1906) .019197/.000845/.000208/.074656/.00000001526; h≥4(2285) .282499/.037072/.013505/.009487/.00000001882; stable max1.49e−6. Ordinary LUT c±16 log10h−3..2,256×64 F32 64KiB RMS .00004705/.00017161/.00077021 max.005999;512×128 256KiB RMS.00001177/.00004287/.00019591 max.001707. Ordinary LUT likely sufficient, log1p shader availability/timing unknown. HOLD authored logistic wetness/foam/ripple only, no arbitrary 2D or texture recovery, actual visible/GPU/native/proof claim.
