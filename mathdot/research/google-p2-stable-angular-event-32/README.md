# Google P2: stable positive angular event inversion (round40)
32 distinct canonical members,29344 primary source lines selected, cumulative4313/11003 sorted ID+LF FNV1a64 28785866ff5b37d9. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.
Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2408.09246 RateProfile.lean a3d3ffef5fe3bb8c16813e305ea31fb6a52d95c1 L637–664
- 2404.18488 FrequencySync.lean b42bc101019a89fb86928f8169f7d70da1a44b34 L832–842
- 2308.04045 ProjectionReconstruction.lean 1f327b04afd37f1cedb723a511c27047c4f89be6 L1089–1098
- 2403.06029 VolterraKernels.lean 23fb926c6816c61972b6d29ec255fb7e5bf28357 L1308–1318
- 2507.19560 CriticalAndFinalBang.lean 97911e3bb343527b2a32fdc036c762df7e1dfae6 L564–574
- 2507.11700 DiscreteRK4.lean 5c08c5a15ac07ea7182f20efdc46e38f5e7fb7c1 L1040–1050
- 2512.11256 PolyhedralCLF.lean ac167e6a922ea195fd96eae80c492ada17617aa0 L800–808
- 2512.05727 UnperturbedEnergy.lean 7b90500291b69a296a3d4e21b0d5da0021993b91 L591–601
- 2306.09757 LinearStability.lean fc378f25967e4ab2934aee3e86033e8ef00ff365 L878–890
- 2305.18929 SingleNode.lean bcde4c0d58a91eaba937620b5895d23e78e6f1bb L576–586
- 2305.06658 Discretization.lean b7ecdbe350130329496e307e47fcc246fd446990 L981–985
- 2305.00838 Analysis.lean 82eb07597299f662cfa03ce9929ea39a916e3077 L775–789
- 2305.00306 ProjectionOperator.lean 802e38cd20874808489206abe870c22a068816eb L1082–1092
- 2304.09576 FastMinSensitivity.lean dfd81ce1cf793233ac0a37ac7e3f4500c6962a85 L784–794
- 2304.07834 LyapunovStability.lean 03d949df15b814f793517c6ae2ed33366c6a5057 L1092–1103
- 2304.01797 LocalFeasible.lean 762b4b75259cf74f3fd1f6f1c5469f635d11abc0 L581–591
- 2304.01688 ConcaveElimination.lean 6f21ee26831733b5ef5e8df4054ccc4b121e1fb1 L315–326
- 2304.00488 ArcLength.lean 63c203714657b4f430c370b361d5b6941c06bc78 L984–996
- 2303.10675 ErrorBounds.lean 623e1b89db485a8ab1103d95943735d7890bb49d L646–656
- 2310.00589 PatternSE.lean d406dbb70b716f071a0346e9c40491b0059d4580 L804–814
- 2307.09806 Saturation.lean b65b9dff45c428ffa7e95f982f49726a5f69c6a2 L579–590
- 2307.00365 EffectiveDynamics.lean 03b11bea2dee822dc779e8482b0e813f3cf2de45 L782–797
- 2306.17655 OrthogonalFrameNormalForm.lean 0aaa62238cc066e8cbe1a0694e5c18896fbe00eb L1038–1050
- 2404.07007 Contraction.lean 82198d1b360b570e228d81daef4b39145561ea4b L1462–1475
- 2404.02820 InterconnectionLMI.lean b297ab65822f622e25f7b2efe966087132ec32b4 L1225–1237
- 2403.15228 TimeVarying.lean 07b5b86b7dc405d43403e8cf6990c0452948dd90 L807–817
- 2406.11264 SpecialFns.lean 3158a4df5281fcefa7f17bf757a94d64b06bd1b2 L195–203,323–335,356–368
- 2406.00436 BlockInverse.lean 831fa67739270a7a82c30949991aea6cd0fe36d2 L819–830
- 2405.07752 EquidistContraction.lean 1fc520d24079580c807fba78201a2bd5c4813a3f L185–195
- 2404.19261 SecondMomentDynamics.lean efdaa63d9403fa3a28806ec285d8ba13fed548ca L1081–1092
- 2408.03833 SubmodularObservability.lean db0930aa909f27a4b1dfd19b2698e1649a36aca5 L931–938
- 2411.14240 Potential.lean ff56180ac71eeb45fe33b4c2d46502d3c37820c3 L943–954

2408.09246 RateProfile L637–664 exact forward α>0,Δθ≥0 angular inversion: subtractive τ=(sqrt(ω²+2αΔθ)−ω)/α versus ordinary rationalized τ=2Δθ/(sqrt(ω²+2αΔθ)+ω) for ω≥0. 8192 synthetic separate-rounded F32 inputs ω=10^(-2+6u),α=10^(-3+6u),Δθ=10^(-10+12u), seed15738 LCG1664525/1013904223. Double rationalized on exact F32 input reference. Naive zero3318, rel>1e−3 4904, max3.87139 RMS.669291; stable zero0, >1e−3 zero, max1.60372e−7 RMS3.74298e−8; reconstructed displacement max relative3.87139 vs3.19719e−7. HOLD only if real code uses unstable root, ordinary formula already known; α0 linear, Δθ0 immediate, negative rate/accel separate semantics, subtraction absolute angle not addressed. No game latency/GPU/timing/proof claim.
