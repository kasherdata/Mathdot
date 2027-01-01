# Google P2: dimension-specific light field bound (round 34)
32 new works, 28625 returned primary lines, selected anchors only; prior4089 fingerprint f104ddf8bf0714a2, cumulative4121/11003 fingerprint213611b3fc48179e sorted ID+LF FNV1a64. Google pins:
- 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413
- 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7
- 2024 386f845dce130a8604f86e8df99303918c544a9f
- 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7
- 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10
- 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc.

Paths arxiv/ID/Papers/arxiv_ID_underscore/module. ID, module, blob, anchors:
- 2211.08827 StateObserver.lean c44464c99ea5e74623945bbc46c2d97bed98880a L1274–1304
- 2208.10680 SeparationProjection.lean 23951728a9dfc641427c87f9c124c78e89f6b2d0 L712–737
- 2305.19940 SequentialDesign.lean b54a429c9bbb79ff52916764943b3ab2401dea16 L999–1011
- 2305.02912 BoundaryExtrema.lean ccc743641ccabed14262e22a1fc5df650be33763 L450–481
- 2303.16953 Kaczmarz.lean ea2791dc905c2af24ff9b1a1d060cf923264918c L613–625
- 2306.14555 MusicProjection.lean eba5f371ff752c4ce55376b8b544d1ac43a142aa L793–805
- 2403.08090 Landmark.lean 8a41c112e289e0f4a6a21974eadf95b3363619c4 L998–1010
- 2402.01489 Calibration.lean a6b42d3761914d9adfa173b10f7a8dd3b3649ad8 L946–958
- 2407.03485 ForwardBackward.lean 8b9b3313c7896fa838cbb38791d01f6e32164f11 L574–586
- 2409.10884 NoisySensitivity.lean 9a37df1d869928d3f96816fe72a04bbfd38f5a96 L776–807
- 2409.00498 TimeDiscretization.lean 63d3894947327f4c8b38d01ade9f0a51a821d356 L1138–1160
- 2408.13903 MetricsAndSensitivity.lean 9af7967f08a35d58ca4b0677b7fe5eb4bbe9bed5 L336–348
- 2412.05324 EuclideanResults.lean 7196db9bfa5684dad9e6e978b34b7c65f53eb1e9 L524–536
- 2411.00482 LoewnerCalculus.lean c5aab4f98341f46c0598cb8301e32e7096be99d6 L317–329
- 2509.25563 PolarUnicycle.lean fea27ae1455a0a10a824443742154121e9740362 L448–460
- 2601.12738 LocalQuasiNewton.lean 42c0ed92fded7b8fd441b2250ea097f8863813a2 L348–360
- 2604.00569 SubproblemDuality.lean 7676fe875e2c41fd6bab77fbd79c971310068e1e L757–769
- 2105.12389 PrimalSubproblem.lean 96d71cbcf80756728d45c032cfe747d7ff73e1e3 L475–487
- 2103.10431 AccuracyEstimate.lean 829c85b421ce3c3e188bba3fa03371c0af7317f5 L516–528
- 2107.07107 LOOCErrorBound.lean bce1769466bddfc909e7abf3d1cc753ccdc40952 L1244–1256
- 2107.06330 DiscretizationCloseness.lean 9ca140413d74e4bdb4a0239f5ab1ea8093d0f9f3 L767–779
- 2207.11141 SurfaceProjection.lean 290eee88135ba8b18ef98f424fc0815175217c0d L653–665
- 2204.10723 DoubleIntegrator.lean 46fa289dbd19a2877f005ae0a692f7d70798f43c L1062–1074
- 2301.12019 CholeskyGain.lean ea21ec925f131b5b98debfc228d33207d55beff2 L940–952
- 2301.04935 Update.lean 2d83fdf7346c6afb1fea1a057972751b819ee4c0 L817–829
- 2501.08779 TransformKalman.lean 923043309d4975f61744700e5f58fb88fa5a2279 L832–844
- 2501.08146 BDFQuadratic.lean 5f2a8e616f322b96a95fd1250a6c4dbc6f2ccb13 L1013–1025
- 2202.04680 Discretization.lean 3d801f45219c6c044f4e49de36210d304691888e L440–452
- 2406.14000 Stability.lean 8e32919f6ceb5f7d8dffa78ebd94f1b898cc7e3e L513–525,560–580
- 2403.02811 RiccatiPerturbation.lean b5b0b475563530713bbf6142dcbd118c920b15cf L890–916
- 2110.08442 EDMD.lean 996830e39b591828853acc1bd367762262fbf46f L475–487
- 2606.23645 InterfaceScattering.lean 14cda16074478930d7d98999999a75553406e343 L384–418

2305.02912: inverse-square field harmonic in 4D, not 3D; ∇²r^-2=2/r^4 in 3D. Four positive unit-radius tetrahedral sources yield center Hessian (8/3)I, strict minimum; calculated center4 vs .01 offset4.00013328444637. Ordinary conservative AABB distance bounds first; no native attenuation/occlusion assumption. 2606.23645 real-reactive sheet R²=F²/(1+F²), T² reciprocal, F1 .5/.5, F2 .8/.2; ordinary Fresnel/thin film baseline. Other standard projection, observability, PSD and stability techniques HOLD. No proof verification or visual/native/GPU claim.
