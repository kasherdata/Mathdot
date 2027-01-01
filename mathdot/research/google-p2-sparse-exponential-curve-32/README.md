# Google P2: sparse exponential curve filtering (round45)
32 distinct new canonical members,29105 selected source lines, cumulative4473/11003 sorted ID+LF FNV1a64 482d5ba28e9bf143. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2509.19629 TradeoffTheory.lean 1077a92f7083d9cad5d5b79358b821df6aad0739 L651–660
- 2509.17519 InvariantRegion.lean a5575205d717a107c6d7609590fe7769c1ec27b1 L921–930
- 2509.14639 GreenPotentials.lean 7e178475dae351f8cbc20d57f1ca1bc1d1c314ac L159–180,397–425
- 2509.11024 WeightFunctionLemma.lean 26489cc691658d3b5ed49e955ead25b949a00509 L1091–1100
- 2509.09835 SturmLiouville.lean ce078605e39b8df9af322b9846b4ca451c3e5a16 L1337–1341
- 2509.06578 SwitchingBound.lean 75e839144a751c8810275e13f81f8079183a8b95 L765–773
- 2509.03147 ChebyshevSubsequences.lean 0d1ed0c29698608f94786aed1ea2c527e2118ae5 L934–938
- 2509.01172 WindowContraction.lean 1e0f3c531b1e801854cf4ddedf5b799bc64c81a9 L430–439
- 2508.21431 Contraction.lean 4a131a218bbbd4fa8a50dfd8366739d71092de4b L1454–1463
- 2508.16766 KoopmanEDMD.lean 61633650ca191a0a89a821c16767dec9587a2c5a L1323–1332
- 2508.08157 WassersteinStability.lean 1dfaf865a580ada9988680b1110536903f5e8817 L795–804
- 2508.07268 NondimDynamics.lean 6ace18f60e6b615a1cab5a2bf2b218922568af16 L737–746
- 2508.01065 SpectralAndErrorBounds.lean e2a8fb4fad7103db252882889ada67dbbb0f568c L635–644
- 2508.00349 StableMatchingDual.lean 549a2f2d83188d4afe3949df64f74796ecc48bd0 L1060–1069
- 2507.22528 HookFactorization.lean b777d506967fac89f74b10754fcf7c58789b9727 L91–95
- 2507.22335 VarianceDerivative.lean 16da29667e7165e7a70ebe6ce35b967c1fb0e358 L297–306
- 2507.15471 SpectralBounds.lean f802ebe65c29663364eabf9547ac8cdd0274f23f L577–586
- 2507.13012 TensorAlgebra.lean 99367ebd359ba096f88c4ca8fefe835d71abf186 L677–686
- 2507.06883 RiemannianCircle.lean bfc1ecdfcd342c70fd6fbb2dce86a3bf46f70d64 L1354–1358
- 2507.04960 FlagMapTriangulate.lean d359e2b40cfb531dbaf00906a0005146407aec7e L1434–1443
- 2512.08823 VarianceRatio.lean 07c7d717b6c82cc7803f7c5a56a5579f521b2e70 L751–760
- 2512.08660 ClosedFormRational.lean a60510391229501374732b3ebdf57aa5137c456e L649–658
- 2512.03547 ExtremePointSeparation.lean 3631d4baf7a0bf682dbc3646e0b5737dc901b45c L799–808
- 2512.02579 LegendreProjection.lean 8fb3340766830aa416c32abdf774413f37f90842 L777–786
- 2511.21379 MappingCone.lean 1d265e2737f8a5f3e155740dad1dd0e19d04d11e L1176–1180
- 2511.11246 IntegralRegularity.lean f62de4891e811599c02feca7ea8d087612c382b6 L539–548
- 2511.09196 Hypoexponential.lean 3d8a60196644e4ef27ce2d315aaaa80537f7bf2d L1107–1116
- 2511.08494 EdSoundTheorems.lean fbf529c28c91e88f78615d8f6cd69f7010ab6261 L606–615
- 2510.27645 Dissipativity.lean 1c094fdff3bfd597c4eb6b7bf09ffd67f09a7ac7 L1157–1166
- 2510.19122 UniformOrderStats.lean a56da5d624fc9e59cbb48ff60b8b43e36d691ef8 L635–644
- 2510.16208 RademacherMoments.lean eacd9ac08441fd4eefd6409d4d9da72b2a1938eb L622–631
- 2510.15435 RepresentationGap.lean 312753443c5a9d193d9cc2e4fae23990ba76a3a6 L557–566

2509.14639 GreenPotentials split exponential kernel and tails. Authored 1D S(x)=Σw_j exp(−2|x−xj|), positive weights. Standard anchored segment tree L=Σw exp(−2(x−left)), R=Σw exp(−2(right−x)), join via nonpositive local exponents, update O(logN), two ranges. Strong ordinary exact two scans and radius truncation. 1024 sites x=1e6+cumulative(.005+2U), w=.1+2U, seed558076 LCG,16 frames per update/query count. Tree visits / full recurrence node ops / radius-truncated terms:1/1 19.75/2048/20.06;4/16 198.81/2066/330.13;16/64 798.63/2126/1348.31;64/256 3201.13/2366/5326;128/1024 11505.31/3198/21495.69. Exact tree and two scan max4.44e−15 over21776 queries, naive global prefix nonfinite all; ordinary truncation radius ln(totalWeight/1e−6)/2 guarantees tail≤1e−6, observed max5.02e−9. Dense scans win, sparse direct often simpler; HOLD sparse edits/queries exact long tails, visit/term count not timing, not 3D GI/physics/visual/proof.
