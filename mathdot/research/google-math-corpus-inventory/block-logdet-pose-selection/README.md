# Multi-component pose selection: do not confuse leverage sums with determinant increments

Research-only, offline. No engine edits, no user assets, no GPU claims.

## Provenance and scope
- [Residual-Christoffel Sampling for Random Feature Collocation of Linear PDEs](https://arxiv.org/abs/2607.13382), with [pinned Google formalization, GreedySampling.lean line 471](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2607.13382/Papers/arxiv_2607_13382/GreedySampling.lean#L471), theorem `exists_systemGreedyRowScoreSum_ne_blockLogDetIncrement`. Reading indicates trace score 72/25>2 while determinant 97/25<4 for rank-redundant vs independent blocks; exact mathematical counterexample, not a graphics theorem. Formalization was not locally built.
- Existing Mathdot D-optimal pose sampling research inspired by second moments. Distinct followup is treating each pose's XYZ rows as indivisible block; leverages alone double-count repeated evidence.
- Related Anthropic abc-lean modular rank transfer idea from the separate proof lane: rank of an exact integer matrix modulo a prime is a lower bound on rational rank, not a floating-point conditioning test. Applied here to quantized sensitivities only.
- Actual native interface at [Skeleton3D get_bone_global_pose](https://github.com/kasherdata/Mathdot/blob/02e3aa674030bdaf6e4098582b3b0e551c1b9f16/scene/3d/skeleton_3d.cpp#L611) and [set_bone_pose](https://github.com/kasherdata/Mathdot/blob/02e3aa674030bdaf6e4098582b3b0e551c1b9f16/scene/3d/skeleton_3d.cpp#L898). This is an offline candidate for selecting captured pose measurements in a future skin-fit tool, not a substitute for these functions. No specific rigging model asserted; actual constraints, affine offset, simplex weights, correlated noise, retargeting artifacts and deformation behavior require their own tests.

## Algebra
For whitened sensitivity block B (3 measurements by d coefficients) and accumulated SPD precision G, determinant lemma gives logdet(G+B^T B)-logdet G = logdet(I+B G^-1 B^T). Summing independent prior row leverage gives tr(G^-1 B^T B), not the determinant increment. Sequential exact rank-one logdet updates with inverse updates are algebraically equivalent to the block determinant and are NOT a distinct quality comparator.
Prediction loss under isotropic Gaussian prior and white measurement noise is the exact model-based posterior variance, tr(H_test (G+lambda I)^-1), in units of noise variance. This is not observed real-world bone-weight/deformation error. A-opt minimizes inverse trace; E-opt maximizes smallest eigenvalue; predopt uses training pool covariance (not heldout); calibrated chooses among block, A-opt and E-opt on 72 separately generated representative rows. The 240 heldout rows are not used to choose candidates. Thus calibration only applies where representative target measurements are available.

## Reproducible witness
Run `node experiment.js > results.json`. 400 deterministic pools, six coefficients, twelve candidate poses each with three rows, choose four; five distributions x80. Exact enumeration of all 495 four-pose subsets for logdet and heldout-loss oracles. Finite binary64 Cholesky/Jacobi, not interval-certified. Lower is better; risk values below are synthetic model units.

| Distribution | Uniform | Trace | Block logdet | A-opt | Calibrated (3 candidates) | Exact best heldout (oracle) |
|---|---:|---:|---:|---:|---:|---:|
| correlated | 50.843 | 30.783 | 29.659 | 28.073 | 26.672 | 24.972 |
| diverse | 1.366 | .6183 | .6116 | .6345 | .6013 | .5752 |
| shifted | 3085.259 | 1657.139 | 1637.045 | 1149.650 | 1087.773 | 1007.304 |
| rank deficient | 19965.654 | 19965.438 | 19965.438 | 19965.440 | 19965.434 | 19965.428 |
| near deficient | 19965.491 | 19965.270 | 19965.264 | 19965.236 | 19965.229 | 19965.205 |

In correlated pools block wins trace in 33 trials, loses in 26, others tie. Its worst oracle ratio 2.016 is worse than trace 1.756. Diverse block wins 28, loses 30. Shifted block worst 5.568 vs trace 2.773. Calibration reduces mean risk across identifiable modes, with worst oracle ratios 1.332,1.385,1.535 respectively; it still loses some individual cases and cannot conjure missing constraints. Exact logdet minimizes a different objective than prediction risk. 42 candidate evaluations each greedy method, 126 combined plus three calibration metrics, vs 495 exhaustive subsets. These counts are not elapsed-time estimates; direct d-dimensional dense Cholesky and inversion costs differ; an efficient implementation would maintain factorization and use the 3-row determinant lemma. User prioritizes accuracy over minor offline cost.

## Rank gate and caveats
Quantize rows to exact integers at 1e-4, modular elimination over primes 65521 and 65519 (products within binary64 exact integer range). 240/240 identifiable block selections full modular rank; 160/160 rank/near deficient refused at this quantization. A fixed-point matrix can have full modular rank yet min eigenvalue 1e-8 (explicit diagonal counterexample). A modular noncertificate is not proof of deficiency; floating-to-fixed conversion can even change true real-valued rank. Always separately verify original real sensitivity singular values/uncertainty against physical tolerance. Refuse if no representative target pose family or noise model, insufficient rank, or inadequate numerical condition. Additional measurements or manual rigging required for weakly identified directions. For production nonlinear constraints use actual heldout deformation error, not these ideal Gaussian metrics.

Recommendation: **research hold**. Try calibrated multi-candidate selection with exact small-subset local search and application-specific actual rig pose data; block logdet alone does not robustly improve the strongest baselines. No default, main, or PC change.
