# Google P2: Gaussian highlight cubature comparison (round42)
32 distinct canonical members,27964 selected primary module lines, cumulative4377/11003 sorted ID+LF FNV1a64 ad4853f5d167ea49. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2503.08631 CircleGeometry.lean 32a13693acd05bad9e8c357034fd6847611f9310 L1125–1134
- 2503.04315 KLDuality.lean bb27fcff1654fa88bbe72221e539b77910d5f5fd L720–727
- 2503.03625 Benchmarks.lean 69008417426e94d48ad2715576bd8047200bf4e3 L1076–1085
- 2503.01563 CramerVertex.lean 1b3810ff789aab2d48fcfc4e5978ac839bf45128 L184–193
- 2502.12912 NumericalStability.lean a7e20e7d030c5f6735c893966012ac7f058612f3 L230–239
- 2502.12506 ApproxKKT.lean 8308baef81e0f65b7dc2ebdd8cc40647b4420b64 L715–724
- 2502.09127 BrownianExitMoments.lean 34882635a5105d4d5e1ff4ad1d6f3537a9fcc5ad L739–745
- 2502.00841 DPDecomp.lean 501b693a54b928c4adcbb962ab2149c992fb0e55 L1222–1231
- 2501.15192 SCCDensity.lean 78b611dac43cdbdf17024170416cac48ff093351 L423–426
- 2501.15957 EpigraphLP.lean 79df0cab9610dcc7fa34a8bc5f8567175ed47ac4 L602–609
- 2501.18965 Schedules.lean f4fbe68d64718d1baf39c2159b03c18f8d217afd L523–532
- 2506.22855 LaplacianAndSchur.lean 4f90f7a5c3a042667689fdf4815fcf3d8cd9ac9e L491–500
- 2506.11468 GraphonOperators.lean 4660cd3ee6af6cef32e41bbc47edc7a76dd1acba L861–870
- 2506.10758 CirculantPaths.lean 57ca7fbee6efcc94e32ba8965f9cd295f6e3705c L640–649
- 2506.08448 Discretization.lean 6a204c06f7bda281d1814aab6415fc1bd9188826 L387–396
- 2506.04554 FiniteTime.lean 8f6b46f57a0157eff5fe5c8daba960bb0df00b43 L975–984
- 2505.21433 TreeBounds.lean 3c111afd47dace5871d0fa897d70e95dde2d873b L629–638
- 2505.20927 PolytopeHausdorff.lean f8d0af74f1e49b47b3c535ad23184aad595bea40 L1269–1278
- 2505.17150 LinearPriorOU.lean 35f15e151d2d04b92a89edfe62bcc9c6c01c79b3 L1418–1427
- 2505.14713 QuantileFitAndSpatialKernels.lean 1dfad60e659d9df93555a5c7487ba28f824e4592 L642–651
- 2505.13552 ExactAnalysis.lean 292344f54c6050ea56490f7d44cd8b0a1aa99e04 L810–819
- 2505.11844 MatrixRLS.lean 9531c88c9386c07b4b686d543052269546f4f34d L1465–1472
- 2505.08559 FiniteHorizon.lean 2c984b7554e5a5e744014aa7e5220cc1ae154aa9 L1467–1476
- 2505.04546 ShapleyOperator.lean 3d92b98c87049bdb9b95970192e5b8b209828450 L1128–1137
- 2505.04366 GeneralRecurrence.lean 9ccad988085630e561695ad3b1e3bed4302766e7 L653–662
- 2504.19428 FellerSemigroup.lean d3129dd350b4f8bc505dc886b0ca5732275b966e L691–700
- 2504.16477 QuantizedConsensus.lean 3c125c90a8261a4f1f093641751340de8c416b2a L629–638
- 2504.14296 GaussianMoments.lean 8d0bfbbcf1ea6c78d19e510a77e9406044385449 L333–342
- 2504.10904 HermitePolynomials.lean ee6a2c14a8fc453c1bb83d57fa84fbf0e5599403 L1101–1110
- 2203.11382 GaussianEUBO.lean cb90b9fc59d08b5e5c02d01728b07750c0e755c4 L232–241
- 2202.12277 SimplexProjection.lean e8abe57c66e4226f36dbecb5a52ddfcdcf306964 L887–896
- 2202.12158 UnscentedTransform.lean cf583549e11e6557f2bcfd4faad6c304819b049d L564–573

2202.12158 quadratic mean via covariance. 8192 calculated synthetic Gaussian highlight footprints LCG4091271: u,v=.12*10^(1.8U), random orientation, dx,dy±3, f(z)=exp[-.5||diag(u,v)Rz+d||²]. Ordinary exact analytic convolution exp[-.5(dx²/(1+u²)+dy²/(1+v²))]/sqrt((1+u²)(1+v²)). Midpoint/UT5 κ1/GH4/hex7/GH9/GH16 RMS max(u,v)<.65 (1371) .027284/.001541/.002683/.000448/.000336/.0000456; .65–2 (2466) .116641/.023059/.040619/.026359/.021895/.011880; ≥2 (4355) .227587/.069142/.071589/.099035/.086837/.051693. High max UT .4279, GH9 .4413, GH4 .2986, GH16 .2185. Hex7 center .5 plus radius2 six each1/12. Ordinary exact analytic strongest, HOLD UT budget when unavailable and low anisotropy only; no generic lobe approximation/native/visual or proof verification.
