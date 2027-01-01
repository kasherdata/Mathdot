# Google P2: guarded Gaussian footprint moments (round35)
32 distinct canonical members,28962 primary source lines, selected anchors not proof verification. Cumulative4153/11003 sorted ID+LF FNV1a64 9818fc7fe041a6b2. Pins:
- 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413
- 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7
- 2024 386f845dce130a8604f86e8df99303918c544a9f
- 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7
- 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10
- 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.

Paths arxiv/ID/Papers/arxiv_ID_underscore/module. ID module blob anchors:
- 2101.12146 CircularUnfolding.lean 77c9df2484be5e1c65fbcad25136b13e43684c5b L396–400
- 2210.15630 CountingError.lean 1059c13cd9f78598db596fc036b397806475636c L1202–1211
- 2305.07873 PlanarGeometry.lean 8bc8788bd5b350a9b68126bb459839704b1c4e09 L586–607
- 2305.05953 TwoDimFFT.lean b4ed461b22234a97ad6a1119c5ee441e67e89247 L545–555
- 2304.13177 CharacteristicScheme.lean 6becf393acc88240b213e901332c93754e8970e9 L388–398
- 2304.07225 GaussianWhitening.lean db69e28d0c5997d8a132ca71ad682c4aeb08fceb L401–411
- 2404.00935 FourierEstimators.lean dc3ed11b8e7c706adbe3590f45507d442d1b2921 L778–788
- 2401.12626 PseudospectraDecay.lean 3a19094ae1d10851f9534d136ffd5f73a8ad1e98 L449–459
- 2407.00245 RationalStreams.lean bca38eb6767f0638e68e60bdd399e06b13c887e4 L676–686
- 2407.19503 DiscreteSpectrum.lean 8723da78b2df8b8325c4f1ac64c4ef103486b8f3 L226–236
- 2410.18592 TensorMatrixBridge.lean 5d56a46b6315d01f486502138576b974761334ae L1419–1429
- 2602.19121 SubspaceConvergence.lean b454a1f9598b5c490181cfa82424f02dc26dc8cc L1091–1101
- 2601.20399 HaarQuadratic.lean 3aad6aa5ae1993a7a94acd89387ebb5f2ad6995c L666–676
- 2605.10288 ProbeCorrection.lean c259d6d011541fb3d1d8c7bc9575ec57e74acb59 L1208–1218
- 2603.28065 TensorNetwork.lean 7cd2b210108f4c621a149406e442f2b422448dca L935–945
- 2608.09218 GaussianExamples.lean f600ed55b06797239af0ec34f1e5b21dfa205d6d L600–610
- 2301.11743 LinearizationDiscriminant.lean e05782817dbbb624ad2637ac99ec40e156ea294e L970–980
- 2212.01390 KoopmanGalerkin.lean 1af94271eaf18c63849bb20d36bf6bc98da14959 L960–970
- 2211.16665 TimeDomainChainRule.lean 03e73b45dcbe9f17828246b5596247673469d729 L680–690
- 2503.11323 TimeGating.lean ce9c1eab06187d7233cd74bd4e0008f3cb4b68dc L470–481
- 2506.07743 DirichletPoisson.lean f0a76bad3aa0eba59749e4819ebb783775be1eb6 L750–760
- 2112.12270 FresnelGeometry.lean 076f6f022350f02d15755d09669f93ec4fb85c0e L322–332
- 2509.18998 ErrorAndPosteriorStats.lean 5db464d0df9a5c418426383d05766057c1309e53 L837–847
- 2511.15855 GraphPaths.lean 8479f013e861e791beae537ad0ef04075517bdd5 L1021–1031
- 2607.12864 HeatEstimates.lean b1d4666ad48b02640ba5e1588e93d76f9ecef18b L558–568
- 2210.03485 MultilevelEstimators.lean ff66d8b873106723511390072f3868bf741b254a L651–661
- 2208.11542 BallCubeMoments.lean fa65b88981f9b853e6116afd98e7a006f0cea714 L220–291
- 2306.07658 ContinuumBounds.lean 2f78742dcd70417891447e4140c36e12747663bd L796–806
- 2305.01055 LinearExtension.lean b64862706e8533c335ce286c57e0d953e6286db3 L685–694
- 2404.00713 ProxH1.lean 4c055fde5fa585ea160bb7194ff2655574ff702d L1423–1433
- 2403.18131 LinearizationDiscretization.lean 79683d8659599c3540604fb562b134a33f6a33b7 L1202–1212
- 2405.11562 SecondFundamentalForm.lean 1473041fcd6b41a03be4cb4603ea9bb6ebd11d9d L630–696

2208.11542 corrected central moments of uniform cell squared offset, center c width d: mean c²+d²/12, v=d²/3(c²+d²/60), m3=d⁴/15(c²+d²/252), m4=d⁴c⁴/5+11d⁶c²/630+d⁸/15120. For exp(−βS), S=x²+y², sum independent axis μ,v,m3 and m4 cross6vxvy. Estimate exp(−βμ)(1+β²v/2−β³m3/6); Taylor remainder exp(−βS_min)β⁴m4/24. 5184 calculated footprints dx/dy=.125,.25,.5,1,2,4; cx/cy=0,.125,.25,.5,1,2; β=.5,1,2,4. Bound<.002 admits2185,0 violations; unguarded577 out-of-range, fallback required. RMS midpoint .0700329, Gauss2 .00576860, G3 .000433163, G4 .0000267364, candidate .000244072 max .00108228. Beats G2 1228/2185, G3 554; G4 stronger. Independent root exact separable erf CDF repeated 2185/0, RMS .0002440720041200007, max .0010822795220862824, 577 out-of-range. CDF or cached texture strongest ordinary production baseline; no GPU, timing or visible claim. HOLD narrow authored axis-aligned Gaussian.
