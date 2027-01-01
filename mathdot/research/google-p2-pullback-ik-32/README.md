# Google P2 round30 — pullback projection and near-singular IK
32 distinct works,24955 selected primary lines, proposed3993/11003, sorted ID+LF FNV1a64 57dec40596240be7. Source screening, no proof verification. 2210.02764 PullbackProjection L131–176,341–377: metric pullback JᵀGJ and natural gradient generates task projection in G metric. Rank deficiency pseudoinverse, transpose necessary (G=[[2,1],[1,2]],J=[1;0],P=[[1,.5],[0,0]]). Calculated near-singular J=diag(1,.01), target motion(1,1) exact joint(1,100), ordinary damped least squares λ=.1 yields(.990099,.990099) and task(.990099,.00990099) sacrifices99.01% weak-direction motion. Exact infinitesimal projection not finite joint limits guarantee. Standard truncated SVD/damped constrained IK wins. 2405.15894 spectral vs Frobenius bound, 3D isotropic √3 overestimate maximum stretch; ordinary singular value. 2206.00618 standard cone lift; 2507.14354 steady-state Kalman gain. **HOLD QA**, no actual rig, graphics or GPU claim.
google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/ID/Papers/arxiv_ID_underscore/module.
```
2206.09824 ChangeOfVariable.lean 630–673 dcd4d4e37f2472282d75fb71c24142436d3cb34b
2205.15033 RelativeGrowth.lean 77–95 971a9de3f410f24aa2cb3c8f4e66a2dfaff7201d
2205.08078 FourierNeuralOperator.lean 58–85 b577db46aaa14a10f82ddd1a81154696ad656057
2210.02764 PullbackProjection.lean 131–176,341–377 1168a05cfecf7ae9806e9ebd0a6ec8a540f18bb1
2206.09901 EdgeConcentration.lean 85–120 cd6f5d88444e6117e0daf5e00bf4547eb4f7999e
2202.07316 DecomposableErrata.lean 129–160 c2a185c7fd01dd6829af00d64efbbdf443843f0b
2112.07163 CriticalBatch.lean 79–110 c9779bfdb48647713752ac3af0802b1499d487da
2405.15894 MatrixJacobian.lean 317–350 6b7542461767f51bbf13b397a31dd0450826989b
2603.00014 ExactMirrorDescent.lean 108–152 611e8b9ccc92d18c02b24911bd6d4da04bc105f7
2501.18164 RetractionEstimator.lean 763–811 10e416cbc9827c0b7c8eeb24208ab20883fd5bf2
2104.01945 CostComplexity.lean 130–174 5670b5957390db040a7dc599a2fad9fbb2e4b685
2302.13550 Counterexamples.lean 1029–1042 50d0f19ae56e8165946a99c4ce690a111c5f5359
2302.05197 GeneralizedKaczmarz.lean 97–128 92d8626c377c63c66d52d3397764c0455b363568
2305.17340 BilinearBounds.lean 156–207 7074ef35bb34194b4c37ec8766cac6ae4654117f
2303.14021 ProximalMapping.lean 95–122 bca5573d351953d58b7a3478859b98e655bf9d14
2210.02369 QuadraticImageConvexity.lean 788–833 63bb6cbf213c09b11a9757c4d2e932f9c47fda7c
2209.12467 FirstOrderBounds.lean 111–151 0df6e0b37dea3267ef0a648eef786d285ab36c62
2209.01272 TightnessExamples.lean 177–215 21067b88104d3a26c544e7573437d8f9789c18eb
2208.11678 Farkas.lean 233–288 5ef32bafd6e974763d895967eacaa516f858f116
2207.02078 FixedLevelCounterexamples.lean 699–740 1e6c769ee61e8de2f2d6cff8a1f3b77433c31f4d
2206.00618 SOCPRelaxation.lean 53–86 3574f6fb941b2f7d8c436b8b126e8ee1d0fe9853
2204.10490 CircleGeometry.lean 895–945 82383852470c103b8467583cd4ee469b44955f68
2204.00275 Algorithm.lean 388–421 e013d2e880b37dd5fa49b20e12cf13f383c6689e
2203.16271 LiftPermuteEquiv.lean 908–929 1bc4e37c8a9a05898af552b355ced0a4f69cd337
2202.02719 HyperbolicParaboloid.lean 71–120 ca38f0b662d85ac06ccf12854252480790d7dff2
2202.01061 ConvexAngles.lean 70–95 011003253809c2b3b8980572dd72fd9badbd5539
2311.15051 ToyRecurrence.lean 74–91 2562277a54facd27c7f6385f152ad5393154af62
2405.16255 Geometry.lean 120–139 a4c9889dc2312fa0d0881f0883d88f4cdadf4d0c
2404.14440 MainTheorem.lean 94–135 f1e75e0b1bc7a0f6f5ce3c551cc034af43d5e5ac
2506.15387 NormedDuality.lean 77–101 94b60a5ac2fd26f1a117dd6289516c7055b8ab99
2405.03233 SmoothingPenalty.lean 464–523 9d68167852c66d97ad17df4b7e70f413fcda7875
2507.14354 KalmanGain.lean 90–116 ce8c97e014549688be018969127fe5d5ef651be6
```
