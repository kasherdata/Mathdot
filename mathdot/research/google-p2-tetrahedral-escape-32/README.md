# Google P2 round31 — uniform tetrahedral escape
32 distinct works,30837 retrieved primary lines, proposed4025/11003, sorted ID+LF FNV1a64 d0338c16a5e9445b. Source screen not proof verification. Source 2404.00314 SpatialElements3D L401–486,782–850,1094–1131 gives exact translated uniform tetra cell overlap. Reference δ=M⁻¹ displacement, P=sum max(δ_i,0), N=sum max(−δ_i,0). Stay fraction max(0,1−max(P,N))³; escape=1−stay. Source unconditional closed volume L429–438; printed eight-branch version L466–486 only valid off coordinate/sum-zero hyperplanes (a.e. continuous displacement), but snapped or axis-aligned game movement often on them. Calculated exact dyadic grid −1..1 step1/8,4913 cases: piecewise disagrees450 all boundary,3928 nonboundary all exact. δ=(.125,−.125,0) escape.330078125 vs piecewise1; δ=(0,−1,1) exact1 vs invalid2. Analytic translated same-simplex overlap is ordinary exact, aggregate uniform expected particle residence only, no individual trajectory, arbitrary density, collision/acceleration or actual smoke rendering claim. Conventional particle tracking/ordinary intersection strong. HOLD. Other source foam moment correction needs explicit hypotheses; no visual foam realism. 
google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/ID/Papers/arxiv_ID_underscore/module.
```
2101.00966 KineticEquations.lean 1326–1354 4a767278ca6d5deeeb84e99102293fe67b235ce7
2610.33115 OperatorCovariance.lean 1295–1340 62609bf5651ffc64f2a6c156180239f633064933
2208.03446 TruncationBounds.lean 782–836 c22badcf606de5fb845ca8007a3bfce5a2557fbe
2608.12011 ConwayMaxwellPoissonMoments.lean 83–106 c011182c9e81696d331e92c09de7d9abb38aee0e
2503.23340 MarkovProjection.lean 956–983 ca6ab208290cac03c079521c7bbbc2bfe1306c33
2205.10740 WitnessesAndErrata.lean 926–958 0d744812193f743c54842d513622b72cd6d0030a
2111.15426 GroupLasso.lean 143–174 e72edb3704f12db5badae09d5685d0ed534639b5
2107.11875 PicardEstimates.lean 608–641 09c937a7bb40cd694aa3adc2f098521de087d2a8
2210.01743 Stochastic.lean 1106–1140 3de98f392fb8ab84a01a73e85b3663e520db4aa3
2410.03931 UniformAndDirichlet.lean 1350–1371 12c2813e4e0f1a0a8c13adffa653a8b5b588d2b0
2404.06136 MatrixSpectrum.lean 125–163 961ec22c641558d20208f43f0aa969c2dc6cc7ed
2311.12413 QuadraticProgramming.lean 59–80 569937ac885857bfcbb45b85b1331c45e07e7435
2407.16352 Approximation.lean 80–107 a80737bde08e9dfc1f9bba118b8f6b17b87a84dc
2406.02413 KeyEstimate.lean 798–836 d7bc3cbcd7eb0651c0cc448328eaa561f5956569
2404.14758 MatrixBernstein.lean 44–104 d15e29065722cd56131a1727fa3034c92fc0f66d
2404.00314 SpatialElements3D.lean 401–486,782–850,1094–1131 95ea56957f7d4c62153aa66eb6aba869b17f42b5
2511.10967 CovarianceFormula.lean 79–110 3887407fb052e7e030fd1baf7f0a63ca2002a457
2604.05303 Benchmarks.lean 84–100 c5efa6d81921b869b9ce9ae7f3ee622344bc4445
2103.09751 WidthIntegrals.lean 83–116 279abc8572c1d9159a62fcfc67be2e90555d681c
2103.07145 ConstrainedRecovery.lean 347–375 8e12f7950c41fae0e4b4757f332384ec647138ff
2301.01514 Convolution.lean 112–128 47d28a7954d7129a5071bea91e8b521c9dc09cc2
2212.11200 NonRepresentability.lean 172–194 1edebce37bb21a3233da29c3f8d9ac74aad82c07
2304.01384 HarmonicTimeGrid.lean 70–96 0e6a1449f84f86f751a5bd4a9c44655a104a3f80
2207.08271 RejectionChain.lean 366–415 4a19ef385ea9797786f3035c9e41424bdff16952
2204.00784 CouplingConvergence.lean 1196–1251 0ca54768c60fdee7f85a899b10ee7b40a69c2cc0
2112.04905 CompressibleBounds.lean 115–142 8896fe940669d27877d73dd497e96260a64d7d30
2407.11228 APrioriEstimates.lean 91–113 d231c90994f65eeebd246a9f20f6a13c5be1b868
2505.08518 VarianceFramework.lean 151–187 01576ccd317f39ba6009e6e4e706c5d7cd29a86e
2411.06508 AdditiveModel.lean 81–91 5e7f9e5befe6783ac819b40bb319e236233c849a
2507.10329 IntersectionPoly.lean 95–120 08584f7da8603636c02a0072fe5871f3c0368939
2502.03073 VisitFormula.lean 632–667 563148df9a5b21009fb38532d8df8a325c5265b1
2106.11970 ThresholdSchedule.lean 67–102 c7a003017edd362d7f5b85709a2ecd0dfb69f63d
```
