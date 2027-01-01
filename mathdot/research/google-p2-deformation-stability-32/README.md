# Google P2: 32 more deformation and numerical methods source screens

Proposed cumulative 3513/11003, zero overlap against3481, canonical sorted newline-delimited ID FNV1a64 3066168ab1fb8db5. 32 actual Lean modules, 30,002 returned source lines; selected actual mathematical passages, not proof verification. Repositories google-deepmind/formal-papers-2026 pin f9d1bd914e884d4f49573abc7aa3f2ba82fec413, 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7, 2024 386f845dce130a8604f86e8df99303918c544a9f, 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7, 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10. Path arxiv/ID/Papers/arxiv_ID_underscore/module; repo year ID prefix.

2405.02934 trace-free affine increment N operator norm<=.5, positive determinant and |det(I+N)−1|≤4||N||². Ordinary determinant+cuberoot affine correction; does not prove global mesh preservation. 2312.06884 rank-one LDLᵀ positivity gate 1+α Σ(T^-1 a)_j²/g_j>0, existing Cholesky downdates. 2610.07236 convex rotationally invariant dissipative 2D stress potential under monotone invariant argument; ordinary physical viscosity stronger for current solver. 2601.16122 restricted near-zero Rodrigues error ε⁸/9!||w||||m||+ε³/8!||w||²||m||; ordinary sinc, half-angle, quaternion formulations. All HOLD source-only, no implementation or GPU benefit.

|ID|module|blob SHA1|lines|ordinary comparator or constraint|
|---|---|---|---|---|
|2601.16122|RodriguesExponential.lean|3ee1075e2a894e626544fcd53ed33f74d1d4ecfd|95–118,497–554,662–696|stable native rotations|
|2512.22366|DampedWaveBesselKernel.lean|7ad516b33c9faf6a2b85246d0d4a718fb76e90cb|280–299,643–663|known damped 1D modes|
|2512.14015|TrajectorySensitivity.lean|198d283448ba6654a8fee4379fcfbe65357448b0|741–768|Lyapunov covariance|
|2607.07665|FittedOperator.lean|74ae13e14b21b7ea9a0b84e18198141bfdc5e8ed|544–569,651–663|scalar fitted residual only|
|2607.06348|BurgersStability.lean|460ec49c7eadd9868bfa81820f804be031952ee3|141–171|smooth conservative solver|
|2606.18118|ApproximationAndOrder.lean|8a3231f9efbb70b97f05ded018a799a26236f6e4|1348–1373|residual convergence|
|2606.15506|TwindragonIFS.lean|393affe1691d5fb56aded788b7ec5bd6bb166bb2|1271–1310,1335–1360|ordinary IFS|
|2606.11650|PosteriorErrorBound.lean|862ffc6abe91e8b3655fbf661f500ad40ad41065|838–855,872–892|kernel regression|
|2605.26535|FewStepSampling.lean|3273fd9afcae2641a94fed0c0f03664599857738|113–139,270–289,620–650|adaptive integration|
|2610.18242|RelayHysteresis.lean|a42766fee084c6c8d35f80caa54a03fa82ba414d|1166–1205|Schmitt hysteresis|
|2610.07236|DissipationPotential.lean|b3f16d3adf51b72cbeafff6cb79311f105e1c5b1|515–542,561–573|convex 2D material|
|2609.20641|GaussNewton.lean|e38f34fc22418eca44d1789d5c4aa0cbf4a48c82|1401–1427|sparse variational solver|
|2407.01098|ChebyshevConvergence.lean|d59efc19630400ca687d666c0dff34bb723da403|286–323|synchronized CG|
|2406.07456|JacobiProperties.lean|cb9072a535e1757c8b2c49faa72fb7dbf9f1ce4e|760–785|basis change|
|2405.12182|ErrorAnalysis.lean|06141ecd636636a7db0eac10166be8c8cae39dc6|753–793|adaptive integration|
|2405.06333|RandomBatchEwald.lean|71beb09894e094d8e4eb07634b52e3ec70d3901f|162–202,377–410|periodic Ewald/FFT|
|2405.02934|Geometry.lean|bcf25dd07a5c612483a785d0a12843aec3170a2d|644–693,736–767|affine volume correction|
|2404.11822|Convergence.lean|4f58c45d1f665a6222d835099380fc8fc72bf1bb|771–812|solver residual|
|2312.11316|BenchmarkKernels.lean|993296565a142d8256a646eaa67d0f0aeb289632|829–856|ordinary spectral modes|
|2312.08803|AlgTwo.lean|e65377ed0125478ccf17d52c710889b06b3b30ac|1290–1320|BVH spheres|
|2312.06884|RankOneUpdate.lean|349d9b638ee34a5e98244fc82fa570aa8d2891b3|636–692|positive rank-one gate|
|2312.00994|CompletePivoting.lean|d650472b13f8cdf7a17f073f17c0e399dd0e97d7|970–1003|stable decomposition|
|2311.10892|GaussianMixtureScore.lean|b6f5f8e9e6b198ac874aef4e5cfde269b5f113b1|559–602|evaluation count not image quality|
|2311.05998|Robustness.lean|938ce821fbf4ff315ec917dfc51e1c10bb228f7d|847–877|optical transfer matrices|
|2310.16437|NoisyGridGuarantees.lean|2d91366ff28956d3325b559c870246f18ee104c3|495–534|noise-aware registration|
|2310.08919|FivePointConic.lean|643cfec8a180b6ec1444adc1fe6a2369a6a412ad|723–750|conic fit|
|2305.04686|DiscrepancyBounds.lean|91734334e5682f73da43a8f153d7df50a00db57c|495–552|Sobol/QMC|
|2304.02745|BisectorConics.lean|caa23331f38102a93911a4dfd8b55373a26b8342|818–854|weighted power diagram|
|2303.17265|AggBreakage.lean|1613bdc87800ef23bfb385bc6ed790991b1a3cf0|1278–1304|conservative population balance|
|2303.15449|WeightedDAG.lean|b7e3bf6a4d1fa766d98ba7227a3089b86a1703b7|77–102,940–975|topological DAG|
|2204.01077|Stability.lean|cbd90313449bf01804c55134da7ebfe4d2a38abb|416–449|Voronoi stability|
|2202.12394|ApproximationsGrid.lean|45ea54bd19c56cae762aca878d03f307d7b5470d|766–795|erf/LUT/minimax|

No extra numerical witness or repository code from this lane.
