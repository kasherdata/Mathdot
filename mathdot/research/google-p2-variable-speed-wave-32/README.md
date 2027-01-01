# Google P2: exact variable-speed wave kernel (round 24)
32 additional distinct works, zero overlap; 32,323 primary-module lines. Proposed 3801/11003 from3769. Canonical newline-terminated sorted ID FNV1a64 e04bab65ce1483b8. Technique screening, not proof verification.

For the specific one-dimensional equation u_tt=t^α u_xx, α≥0, zero initial displacement and prescribed velocity, source 2509.11753 gives expanding radius ξ=t^(1+α/2)/(1+α/2) and normalized density proportional to (1-r²)^(-γ), γ=α/[2(α+2)]. Source corrects missing normalization factor 2; α=0 reduces d'Alembert propagation. Calculated normalized second moment 1/(3−2γ), .4 at α=2 vs 1/3 uniform. Possible exact benchmark for deliberately variable-speed 1D effects; no general water or 3D acoustic solution. Ordinary Gauss–Jacobi quadrature/native wave solver comparator. HOLD. Clairaut angle conservation alone not correct parameter speed; ordinary constant speed check. Surface normal complement acceleration and Euclidean distance-matrix consistency established methods; weighted 1D TV ordinary denoising. Calculated only, no engine/GPU/visible claim.

google-deepmind/formal-papers-YYYY pins: 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/<ID>/Papers/arxiv_<ID with underscore>/<module>.lean.
```
2507.02999 CoveringNumbers 471–487 4250d11139310e2b2801542f6b6b665d5be7b534
2509.17886 Geometry 400–411 3f2513eb9bd7a80d4db7d1c31ac12ee0e31880d2
2509.11753 DeterministicTricomi 55–78,113–145,210–230,276–312,1440–1455 afffa9245a3e3576e64ae725546c6ae758cdee23
2509.09122 BurstApproximation 439–455 0ec6ebf88287fd7f419156e67c62a9b009dd7170
2508.02882 ExactOrthogonality 1218–1234 072bc52b0ed449e32c4581c41c4d310dd3c02ada
2507.04358 EuclideanDistanceMatrix 1268–1284 eefe75f1fe8fd31b6a0628165d7304196e2a7281
2501.06406 PerturbationReductions 1249–1265 7a10a8f73d4597dd271d330e2587177f6fcd380a
2501.05804 IntrinsicHopfLax 1301–1317 fa680fe3c6c5190456bdf7d9e7568557428f4ac5
2402.18371 AxisDiagonalLines 955–971 dfd9c8c752ea79000ad678d88c9e5b3ba65abb99
2408.16172 TravelingWaveODE 1399–1415 4c591bc348157fca8ed721dc0696e0797d331867
2602.00112 ConformalDeformation 365–381 2fe055e21f3c2ce25196d56d68b610c955b4d3f6
2606.15803 ClassicalModel 1179–1195 7c2657cecb172011c7dbadb683ffe67dd3b880d1
2406.16126 SequentialExistence 646–662 d6b675c9470356f81f76760ea95ba87cea22e9cb
2406.06630 Characteristics 652–668 b14c9dbc44232686df4a3e47e181a055c7291e66
2405.20424 UpperBounds 913–921 69b403031f62569639af73c06f3425b006e2ca32
2405.18501 VolumeEstimate 1465–1478 db5aa2dad96ef2c53d01e032233f4e9056c3a1ec
2405.11314 OdeMultiIndex 1101–1117 23e1e6d774d192de684e4b3076ecec3eecbc09c6
2303.13677 SurfaceTheory 622–638 e17fa35da8540ad13f24d4dc67129d4899671f63
2203.11150 Dispersion 855–871 8d42d923768e670765447594d8a28e18c326ff89
2203.04030 BorsukDistance 972–988 dfb098a13e3d6984c90f9b6df3644d39e7bbc8b4
2203.02904 MetricCones 1144–1160 1c755aff87970f2d3ee393711895ba04e2777c65
2203.00643 ElderMap 917–933 651af35e23aa703791c3fcd67de59fb090b92431
2201.10100 CornerCutting 544–560 0700c4d2f66fe60c6217870fd689451fa6e25682
2201.07743 DiagonalRatioAlgorithm 594–610 2f0ef9166e4498fdbbde059f446cde7d6270d338
2206.08734 FullColoring 566–582 44a8edf9705fc19242152b6750dceca4fb2a7031
2204.06649 PinchedCircleExample 687–703 ee9204ff789e93315b193a5284790792c22f5ebc
2104.14499 Boussinesq 1354–1370 4ca9cdd5ec66e7178a9f35abc7c191723b4c5bf5
2104.11126 Constitutive 826–834 36f6dd2103564a717a1890ed31872330885b066a
2104.10417 Subdifferentials 748–764 5de53f684c7e45405f22af3f1d31472dc4a7bcdb
2211.03519 LayerThickness 756–772 a2b83f2deb6459c34043b3af3a02e324c00ca21c
2110.06849 SimilarityReduction 1081–1097 dde4a2269db9669ed37d770a4a4ab36b8b9713a2
2108.00224 ClassicalClairaut 1343–1359 a6a7aacc4416783b2062de151326c77c8b1bf7ac
```
