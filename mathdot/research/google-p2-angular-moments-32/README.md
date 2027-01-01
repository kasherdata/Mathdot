# Google P2 next 32: angular moment realizability and numerical methods

Source-only technique screen, 32 distinct actual public modules, 30,986 lines fetched, no duplicate IDs against proposed 3513. Proposed 3545/11003 (32.22%); sorted newline-delimited ID FNV-1a64 d003e6b2efcc0298. Selected source statements/arguments inspected, not full proof verification. No GPU/native benchmark.

## Ordinary-first disposition
For positive scalar angular density on [-1,1], KershawRealizability (2106.09445) gives a strict interior fourth-order moment test: given m1²<m2<1 and admissible lower moments,
(m2³+m3²−2m1m2m3)/(m2−m1²) < m4 < m2−(m1−m3)²/(1−m2).
Uniform density m1=0,m2=1/3,m3=0,m4=1/5 passes 1/9<1/5<1/3 but fails the erroneous printed inequalities discussed by the source. Calculated mathematical witness, not a rendering measurement. This can reject impossible scalar positive angular distributions; established Hausdorff moment/localizing PSD checks or positive quadrature are stronger ordinary baselines; not full sphere, signed residual, or singular boundary case. UniversalQuadratureClustering gives necessary exponentially clustered positive nodes near zero for root-exponential uniformly accurate integration of x^α, α∈[0,1]; conventional Gauss–Jacobi/tanh-sinh or analytic power integrals preferred. HOLD, no implementation.

## Receipts
Public repositories google-deepmind/formal-papers-2023 @ b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 @ 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 @ 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path convention arxiv/<ID>/Papers/arxiv_<ID with underscore>/<module>; year from prefix. Each row ID | module | immutable blob | inspected lines | ordinary comparator.
```
2303.04892|Stability.lean|5a531ea90dad1af260b61baf545df45aac16d4ec|1403–1440|pivoted factorization
2303.03314|EfficiencyModel.lean|03fea2fe038f8b62a2edbd2b9540ab718cd82cb9|105–139,590–625|Brent/bisection
2303.01967|UniversalQuadratureClustering.lean|8276e4da7fda9276a86c5c02ab7c1299d50a2101|65–77,305–335,429–466|Gauss–Jacobi
2303.01163|AlgorithmAndTheory.lean|b9265d012352840488f846e7fb9d07bbaeb3badd|1452–1483|domain decomposition
2302.14125|KochTriangulation.lean|49390e97cf401400808c2db3c35848b979798efc|724–760|constrained triangulation
2302.06776|PathSurgery.lean|c0bc1504139b0daa61f32418b42ebf60cbd5d65e|1189–1215|navmesh
2301.07991|ConvergenceOrder.lean|5989f2b36ddd0442b17c06085e08719e9e8341f5|700–722|monitored nonlinear solver
2212.12700|TelegraphPDE.lean|fe99a999fbfb63bbf159e364124ae018cf698a4c|790–834|modal solution
2212.10478|CircularConv2D.lean|e958f67698f88af8f7f50922add32ae418a6188f|484–529|wraparound convolution
2212.07642|DeterminantFormula.lean|b8eeb2ac5b05969e2f2ded693e07d3471cc8b4f4|1393–1427|block tridiagonal LU
2208.04068|NewtonSchulz.lean|d6412b56ccee85a0c045eb4ef56f942f79cfaa0f|740–780|Newton–Schulz
2207.09791|ScreenedLaplaceTwoSubdomain.lean|f7c9bd6b7de9ca4c0bffbfa1ea9fa3b6e224b6f9|391–412|optimized Schwarz
2207.08632|ResidualOptimization.lean|6a581fd351d54e2debf7b0c101dd8de38649e49b|47–75,793–843|residual/interval
2207.03865|WeightedPseudoInverse.lean|122bb3e82e2f6ca47ffe9ddf9c29a535e500be1e|312–365|Schur complement
2206.12901|DenoisingDFT.lean|e4f7468bb7db45524aa7483a0e6c3a93d6622e44|634–671|spectral thresholding
2206.12554|DeterministicConvergence.lean|40ad6c223de60c8fda5e8c71c2b5eecd74a4a697|819–845,928–966|robust least squares
2206.12143|RedBlackDecomposition.lean|dc7192b49c3ad8445ea57dfcb766863f8171bcf7|989–1017|checkerboard diffusion
2206.09462|Convergence.lean|37289c791c024ddc71778d77dfcd7cea1818b105|957–1014|monitored convergence
2206.07474|EllipticError.lean|d747524eb0f07b570df93931fa83fadf0e4d94d8|1385–1414|FEM residual
2204.11529|Existence.lean|21c359bd32ce514a243c43e0d9590dfe389926d7|892–922|block tiling
2204.08621|EnergyStability.lean|ff694610e07778e48a819ecc266d89629d6305a6|301–349,816–844|implicit gradient flow
2106.09445|KershawRealizability.lean|2ef9438d45d5f465f3ae53713c8d90bb6488c22c|308–357,1324–1350,1411–1450|moment PSD
2106.07603|ScaleInvariance.lean|2454b1593f8ae6d6825f0defd0ca34d3aec0fa9f|1461–1487|nondimensional scaling
2105.14583|PartiallyWeighted.lean|5ab28c0921c8f15bafba53f19b8f2ec32d43fbcf|1235–1265|adaptive projection
2105.05740|KoganProcess.lean|2737f7f31e18c67b566541e4cc8c3ef6a31f99c8|484–521|modified Newton
2104.12802|ResidualEstimator.lean|d6601a8cd4cbbf9aa5d3f07f4d73b3c8a2fae968|620–665|enriched residual
2104.02823|SaintVenantModel.lean|35ddf8deafc71761a125c1f986b8fcbd3e1a77|148–180,989–1019|hydraulics
2103.12259|StabilizationCore.lean|edbdf4d8eae03f60bffdfde604950d17fa18e9b3|810–843,909–940|stabilized discretization
2103.10010|ScalingFactors.lean|a9cee5069eb30e4b0d114b800ef682770832163f|1236–1260,1274–1301|positive curvature
2211.12098|OneDimScalability.lean|a3e8b0a9bd06e0eedd10875d3483168f1a79835a|747–796|multilevel decomposition
2210.01268|ClassicalLCPBounds.lean|8ab3ccf766adde3b953a6235f6dfa1c9116f72fe|773–825|contact conditioning
2110.15920|AtmosEntropyStableDG.lean|d8f016543fec274a1ee9f750558f979e2ae7d321|319–351,394–430|entropy-stable flux
```
