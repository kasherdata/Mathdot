# GLn selected source intake: distinguishing commuting and independent constraint projections — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt 40d2c9ad0b5a8021b9d4280aef2dd2cb50f4f79a (4,002). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 4,256 path-shaped prior receipt references (not a canonical count). 96 proof-body excerpt anchors; 6,457 LF split lines in selected files, not a claim every line was reviewed. FNV-1a64 over UTF-16 code units of selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or claim of proof validity.

## Ordinary method first
Physics and offline constraint solvers ordinarily use graph coloring / independent blocks, projected Gauss-Seidel or Jacobi iterations, exact small block solves and compliance/regularization for near-singular systems. Potential transfer is not a proposed engine optimization. Actual [CommutingProjections.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergRankThree/GaussPoints/Multiplicity/Eigenvalues/CommutingProjections.lean#L12-L28) proves a special graph projection commutation statement with complementary subspaces X,C and both commuting relations; L43–44 applies it to a commutant. Its context is a formal matrix-valued point over tensor/site machinery, not a game physics algorithm. Independently examine ordinary real Euclidean projections of two mass-whitened linear bilateral constraints, no contact nonlinearities.

Let U have unit row vectors u,v, c=uᵀv, with mass-whitened correction z and prescribed residual b. Gram U Uᵀ has diagonal1 and offdiag c. If c=0 rows independent in mass metric even if sharing a body; exact least-norm correction Uᵀb once. Parallel processing must also avoid data races or reduce writes. If c≠0 exact small solve or existing solver handles coupling. Jacobi one step from zero multiplier gives residual norm |c| ||b||; known upper bound no particular state assumption beyond this linearized problem. The orthogonal homogeneous projectors P=I−uuᵀ,Q=I−vvᵀ have commutator PQ−QP = c(uvᵀ−vuᵀ), norm |c|sqrt(1−c²). Small commutator alone is NOT an independence test: near-parallel and near-orthogonal pairs both commute approximately; repeated identical constraints commute exactly yet may impose incompatible RHS if not identical offsets. Gram determinant/condition and RHS consistency required. This counterexample is an independent elementary calculation; not a GLn-derived contact solver.

## Synthetic arithmetic
Unit row u=(1,0), v=(cosθ,sinθ); 256 sampled unit residual vectors b=(cos(2πi/256),sin(2πi/256)) per θ. Compare one Jacobi, one sequential Gauss-Seidel and direct2×2 solve z=(b0,(b1−c b0)/sinθ) in JS binary64. No angular DOF, real mass, friction or integration. θ0 singular, direct solve not evaluated. Metrics maximum residual ||Uz−b|| and maximum direct correction norm over 256 directions.

|θ deg|Gram coupling c|Jacobi residual|sequential residual|direct residual|direct correction|
|---:|---:|---:|---:|---:|---:|
|0|1.000000|1.000000|1.414214|singular|singular|
|15|0.965926|0.965926|1.342919|2.22e-16|5.417355|
|30|0.866025|0.866025|1.145642|1.11e-16|2.732051|
|45|0.707107|0.707107|0.866024|2.22e-16|1.847759|
|60|0.500000|0.500000|0.559015|2.22e-16|1.414214|
|75|0.258819|0.258819|0.267339|1.11e-16|1.161550|
|85|0.087156|0.087156|0.087481|1.11e-16|1.046650|
|89|0.017452|0.017452|0.017455|5.55e-17|1.008842|
|90|0.000000|0.000000|0.000000|2.47e-32|1.000000|

Additional calculated exact worst amplification 1/sqrt(1−c) for c≥0, commutator spectral norm and one-step Jacobi worst:
|θ|commutator norm|Jacobi worst|direct correction amplification|
|---:|---:|---:|---:|
|0.1|0.00174533|0.99999848|810.284787|
|1|0.01744975|0.99984770|81.029497|
|89|0.01744975|0.01745241|1.008842|
|89.9|0.00174533|0.00174533|1.000874|

θ=.1° and89.9° both commutator ~.001745 but Jacobi residual ~.999998 vs .001745, direct correction amplification810.28 vs1.00087. Thus a commutation shortcut is objectively unsafe near dependent constraints. Even truly independent linearized rows can cease to be so after nonlinear pose/state changes; friction cone inequality, unilateral contacts, regularization, rotating inertial tensors, warm-start and actual solver semantics must remain intact. Ordinary graph/block solver and direct mass-metric Gram check stronger. No realistic workload, end-to-end speed or simulation quality gain measured; HOLD, no engine change.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
