# Google P2 round32 — contractivity versus stiff decay
32 distinct public works,29520 LF-split source lines, proposed4057/11003, sorted ID+LF FNV1a64 ec2a609472d67195. Source screening, not proof verification. 2204.13033 CayleyTransform L234–244,397–432: Cayley of semidissipative matrix norm semicontractive; not positivity or stiff decay. Scalar damping z=hk, midpoint R=(1−z/2)/(1+z/2). Calculated z=.1 R .904762 vs exact .904837; z10 R−.666667 vs exp4.54e−5 and BE .090909; z100 R−.960784 vs exp3.72e−44 and BE .00990099, magnitude .670284 after10 steps with alternating sign. Ordinary L-stable/positivity-preserving integrators or exponential scalar damping preferred where appropriate; not blanket switch. 2405.02154 C1 t|t| near0 fails C2 second-order guarantee, ordinary branchwise derivative/exact decay. 2110.11119 standard 1D Cole-Hopf positive transform with viscosity scaling, discretization not unconditional positivity. HOLD established QA; no actual fog, body physics, hardware or renderer benefit measured.
google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/ID/Papers/arxiv_ID_underscore/module.
```
2211.06186 Linearization.lean 102–128 874e9442127c2dfca8029e3c51006ae1bb92420e
2210.08144 DynamicalApplications.lean 134–160 27524bed44881b3e1c83c29f85f93e2a949ca8dd
2309.01702 MomentDeriv.lean 65–97 0140ee1293182021a0694fb30882e06936766d74
2307.07178 BurgersDiscretization.lean 134–164 f728cee2a747f87c57f59ea13ce847931669fcb8
2207.13615 PendulumExample.lean 100–119 2ed88c20e245a8e3488f600acbaf86989ed19a77
2505.02336 OverlapBounds.lean 929–957 f1b7c18d316a96bc645ac07c4fb6a67454f6ed6d
2410.17953 FluxAndDIP.lean 126–145 aa56e42f91d590e2a936a9ff25f4685fbdfe5c46
2107.06658 MultiscaleODE.lean 83–107 af648ab8782f59e2d3cf0de610969fb308fec328
2502.13978 Evolution.lean 89–116 e4a30dca589dbaba7f48e35920b828fb1fd0a0bd
2303.03884 PlanarStability.lean 66–87 7bbf41cd5a6328359a205a8d5ab47682847af2fd
2301.04090 SpecialCases.lean 63–95 2a55d95c6141fc31b5c0d1c19d0d05c64af1d717
2212.05259 RobustEDMD.lean 165–190 0323560b5e9df29eff2ad07d2ae6167124b29c2f
2310.01915 AdaptedFrame2D.lean 704–754 ce1914bd4e5f5c9c45570343a5e5150bce24c881
2206.05792 MainTheorem.lean 99–139 765eb813754e06e1b99dea790308beeee3c1ae50
2204.13033 CayleyTransform.lean 234–244,397–432 a392ef209b047640488bc313a4278632ad602f73
2204.08350 LaplacianConjugacy.lean 710–733 a867f915ab1dfd83ddd8ca7c47f189367c9d6756
2201.02355 ScalarJacobian.lean 738–769 20c7e4f232f333d9bd4c75dc455456546643b77e
2406.19345 LyapunovEnergy.lean 108–122 4ab5fc1877e74c4be81042bad0f9dd973ea5c28e
2405.08736 Convergence.lean 123–136 75144750f9741362c4366ee5dbdb7fb71d4b0df1
2405.02154 TaylorJVP.lean 743–803 e90159c09479a4c2086b40ba66c13c468d6bbc96
2401.10764 ExponentialEstimates.lean 1304–1340 11ffeb86d49fad50ccb38cad80440c09ca1f5a67
2411.06215 EquivariantFourier.lean 1411–1447 1d0386391a52fdc35033efd3f6154bc292ea1975
2410.13697 DichotomyExamples.lean 66–106 bfb78c8887ac4e2f66f02cca1e74c63c8b663043
2410.13053 RotationDynamics.lean 74–107 b16e7ef5fe4d1883370dc99cde17e07b82a515ac
2510.20240 ZadehMetrics.lean 103–172 1b62292278a5cd5afe43730e7718e4b5b4466aaf
2509.01519 DissipativeStability.lean 381–411 cc705302b379a546c1ab0505d27fcbadfc61108c
2508.01104 TwoDimExample.lean 975–1000 8a84b2272ac32d2bfb0fef1d7cd405f9e6d9ca3b
2604.05194 NormalForm.lean 691–740 5011cec3bba853b42953c1def396cb36c7c9d5ca
2110.11119 ColeHopf.lean 131–154,400–414,512–544 dbcc28044076a87d64f8766355576e5a275b01d1
2106.01957 ContinuousShadowing.lean 1045–1093 67c52138dc6af49f32a03febccbb1df753c839ac
2105.02729 CoarseDynamicalSystem.lean 117–139 1eb10403380b924e99f3bf1ab048a624e60509f9
2103.16114 VariationalFunctional.lean 1339–1397 edd40b9ad3531d8fc4b4d698411fa1d947962ee2
```
