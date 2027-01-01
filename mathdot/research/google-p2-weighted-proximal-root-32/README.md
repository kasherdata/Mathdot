# Google P2: weighted proximal root (round36)
32 distinct membership verified,26448 primary module lines, selected anchors only; cumulative4185/11003 fingerprint4e56c99f656ada84 sorted ID+LF FNV1a64. Pins:
- 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413
- 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7
- 2024 386f845dce130a8604f86e8df99303918c544a9f
- 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7
- 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10
- 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.

Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2102.12824 Algorithm.lean b5d9a253b5bdd93365c895909f737d7e1b7ff777 L581–584
- 2102.08351 MultiChoiceValueBounds.lean 58f019e82757fbd2d85d9c0e673386881bdc9495 L151–164
- 2102.03869 WeightedProxL2.lean 28854ac4db9980d7b354a000ba3e26b05c18ab9a L911–944,1042–1052,1075–1089,1291–1350
- 2102.03802 DimensionReduction.lean 6a9d0ad22965d5abba789baef7bdcf3906881dd5 L142–154
- 2101.07055 GradientFlowQR.lean 9445eef473d0718a7d1f246da0116fe8bcd3bd98 L766–776
- 2101.03821 GradientEstimator.lean ef5688ac3d4eba264153b45002c5ad83d5585b23 L326–339
- 2211.14853 SafetyEnvelope.lean 412988136ac3f580d7a5e47b147f2729bc40d6f5 L155–169
- 2211.13006 GaussianPropagation.lean 5e6cde7d9e3293cd2845b975ca3305bfed905abd L541–554
- 2211.12246 TopologicalDerivative.lean 57f11836aefa4772e83f732da5e323e45db3f490 L1208–1221
- 2211.06619 AlternatingProjection.lean d2c094b16918980a8b3774be4318a0b59a96a6ad L800–813
- 2211.02012 BinarySymmetric.lean e1012915b6cd41ca9897f16c1315a9a4ef6957e5 L592–604
- 2210.12547 ConnectedComponentsLipschitz.lean 041352e442b0763a38b75ebb2c6f39916994d13c L816–829
- 2210.09626 AlgorithmMoments.lean f75c1bae1a4e8a578bcd88517736fdd2ef1c3dbe L440–453
- 2210.05824 DirectSearch.lean 8415e2c65a39dd30619ca7e93963a499dff416d9 L948–959
- 2210.03266 StructuredCovariance.lean dc0855d21b9ccb2f773bc4a1d5373c7b6b366923 L924–935
- 2209.15145 Concentration.lean 3d2d056c3dcd6526ea90381d90bcb886660f9bac L678–688
- 2209.07104 SeparateIdentifiability.lean d50c465301cfa961e5b11e6e9c7c3888aab1d66a L755–768
- 2209.00042 WalkDecomposition.lean b1e1eeede03d606b59a2c6eb9a6b023cd493143e L424–437
- 2208.07488 ErrataClearance.lean b178db7fa380117a0103a1fc9f2e5e7351108705 L1101–1114
- 2306.10835 Greedy.lean 882b523080e6d9ed7a4479ef5f4c8d14e5b08635 L765–778
- 2306.10287 MonotonicSorting.lean 56d9d5699da8d938ff56a7bbb85fd1e919801e00 L373–386
- 2306.09199 VarianceDecomposition.lean ce78c2672519210679f743c77aab5ed69da0b274 L208–221
- 2306.04016 PolytopeAndAssignment.lean 3dc5b918a1bea62a76fff5f13483ccf91b8e46db L927–941
- 2306.03626 SkGD.lean 57cb6fb91f1fe19ff6b535ac6964e2426b8e0e94 L611–624
- 2306.02132 Contraction.lean 7ab8c049cdbc819899689b1725d72a176d84e09e L689–702
- 2306.03261 PoissonOperator.lean e81743bcdc7a5889dfa5620e258037c418fd786f L306–319
- 2305.17598 Greedy.lean 887b92cf6a073c0eb9b7cc82677fb927559f94fb L686–693
- 2305.15659 TaylorCalculus.lean e067afe83c926e0881d4d1b0f469a6016823088b L114–127
- 2103.01499 WhitenedEquivalence.lean ddb6602dba8177e18e07155036e86f237a3e617a L258–271
- 2103.02506 WithoutReplacementVector.lean 8f77b4df4053605f00cc3038efe40916b67c71e8 L344–357
- 2101.11517 NeumannSeries.lean 81aaa273e358fcb2f50882f0e163ce01678bdf79 L152–165
- 2405.16954 ErrorEstimate.lean 2c73af0c51ea696aa015161b983f4796451360a5 L918–931

2102.03869 weighted group sparsification root for active a=αλ<||Dx||: G(θ)=Σ(dᵢxᵢ/(dᵢθ+a))²−1; zᵢ=dᵢθxᵢ/(dᵢθ+a); bracket (||Dx||−a)/dmax≤θ≤(...)/dmin. Ordinary monotone Newton lower bracket. Calculated 3840 deterministic groups n4/16/64×weight spread1/2/10/100/10000×256, x uniform[-1,1), d=exp(rand log spread), a=||Dx||(.001+.998rand), LCG seed11236 multiplier1664525 inc1013904223. Tolerance1e−5||x||, reference bisect1e−13 max(1,||x||). Lower Newton stop G(lo)/(-G'(hi))≤tol or width≤2tol. Evaluations bisect55710, midpoint safeguarded31089, new hybrid22223, ordinary lower17629; uniform768 direct exact. Ordinary lower max normalized error .964403<1, max11 evals, zero fails, hybrid zero fails but loses aggregate every group. REJECT hybrid; standard monotone Newton only if weighted prox needed, no measured timings or compression result. Other ordinary QR/SVD/Bezier/erf/interval methods HOLD. No proof/native/visible claims.
