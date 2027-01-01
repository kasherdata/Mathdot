# Google P2: fractional relaxation (round 33)

32 distinct, 29223 retrieved primary module lines, source screened (selected passages, not proof checked). Cumulative4089/11003 sorted ID+LF FNV1a64 f104ddf8bf0714a2. Public google-deepmind/formal-papers-YYYY pins:
- 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413
- 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7
- 2024 386f845dce130a8604f86e8df99303918c544a9f
- 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7
- 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10
- 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.
Paths arxiv/ID/Papers/arxiv_ID_underscore/module, exact receipts ID/module/lines/blob:

- 2610.23591 FrequencyShells.lean 60–78 6171630d3c855f0292109e633e7e6aa100ce58d0
- 2305.09902 SmoothingLimits.lean 907–932 da464a6a894c6bf76d1242e42271605e96a9707e
- 2304.04001 RealDynamics.lean 88–102 d9003872edc3b2b0ad7258d04240198cb4d91068
- 2304.01540 NormalizedOperator.lean 94–106 d7a624bc8e2dec4b0053cc98b130d28f76a6a72a
- 2308.06135 ClassicalLogistic.lean 104–132 eb21734603955325eade27eef399d35a6fbeb200
- 2207.12707 NumericalEfficiency.lean 87–142 18f2685aad47526aafe49fda3868bead0d83369a
- 2206.10002 KernelMatrix.lean 102–128 2c9c14e8aca7c632a2f710cfd10bc97c40a2276c
- 2206.05673 TzitzeicaSurfaces.lean 280–322 890fe579fa81d313fc67845d6c2e5ea1c84fa171
- 2408.10378 MixedLaplacian.lean 1335–1379 91acaba29e036f2ce839d167c7debcf82895125a
- 2511.00036 CantorSupport.lean 57–71 14ccf4d455c9e9f3943f953ec97fceaa4c74f4f9
- 2510.09843 JacobiStability.lean 882–906 cadbe24e048af2fac866765b876e7bfd0fcbf0a6
- 2509.11069 AveragingMollifier.lean 1283–1293 a811e7f400706a812c8ec7b47e734cf9ee9288b9
- 2610.07598 FourierModes.lean 569–602 488cb95cf0b0b6322e63fe477d11764e58d26341
- 2111.11842 SolutionSet.lean 148–163 d3f48207a50452bfcb22b2adc5e49078057ce8bc
- 2110.13147 MittagLefflerAsymptotics.lean 878–995 022635b438540a842ed14657ae3c52b4d20d791d
- 2110.12515 SineBasisHeat.lean 642–675 366584d611e10ea92b80630e312e70943b42a225
- 2110.05082 TwoEqDispersion.lean 109–121 a01d735fd71ca6434c3ea8cb24a48980a3f58aba
- 2103.14893 ErrataCounterexamples.lean 68–100 a72c936e5839d9c2f0f7856f8689502cc7787fd1
- 2301.04736 BernoulliMap.lean 84–103 8abbe00094c9aab8fdfd8e1675bf4633293289fc
- 2306.11929 PeriodicAndInvariants.lean 78–118 65d8ae056a00aa09e311e45a3a02df8574975796
- 2303.09543 Stability.lean 83–92 d08d68dd9b4249fa406015c57ab94e126623899a
- 2209.06667 QssaTimescale.lean 101–117 d6e6fa413ff216a7364c3fec77fd42ca1d7e554b
- 2206.02226 IterationBounds.lean 490–527 135ed4ca8cba965a782997be6f87c3d952e249e9
- 2311.06608 DelayIndependent.lean 141–161 b5f787c0a4f4c71da3d9ad01e4916b47a80b22ed
- 2203.10140 RadialFlow.lean 952–991 8412005dfd50a3ae4d8cd88700fd93c6370d33a6
- 2407.04358 GeneralizedGaussNewton.lean 70–93 ed02550b1bc38438e49789c8eab2804892c6eee9
- 2308.12359 MovingAnchorEAGV.lean 79–93 afea1dd754732e322db391fd414e85b3c587a74b
- 2605.26547 ProjectionSums.lean 68–98 e7b9cecffc9a37ec6e48a2ed38424b56abd602ca
- 2501.18092 Norms.lean 544–582 e5c3031633db1638b79220077595aea5eb23fe5f
- 2306.12534 EncodingLowerBound.lean 55–80 152f2737415d0d10c95d235c90141afc7ecf75ce
- 2306.07614 SparseNMF.lean 81–100 8d55a02616ccb49cd1b5e6938342d245b46810dc
- 2305.13134 QuadraticInner.lean 158–195 fc90e8f4d885fd906d7b1da066183916f47e7f43

2110.13147: corrected asymptotic Eα(λ t^α) ~ −λ^-1 t^-α /Γ(1−α) + O(t^-2α), λ<0; printed −λ false except −1. α=.5 λ−2 erfcx(2√t), calculated positive integral Simpson20000 t1/10/100 .25539568/.08813054/.02817435. Single exponential matched t1 then t10 1.18069e−6, t100 5.26446e−60; correct asymptotic .08920621/.02820948 vs false4×. Ordinary Prony/generalized Maxwell O(K) preferable to naive history; no real material calibration. HOLD; no visible or hardware claim.
