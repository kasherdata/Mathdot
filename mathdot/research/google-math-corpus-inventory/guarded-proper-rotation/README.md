# Guarded nearest proper rotation for almost-rigid imported transforms

Offline asset QA and optional accuracy-focused rotation extraction. Do not change existing Basis semantics.

## Source screen
Pinned Google [PaperLib @829bf655c57354b315b04986a4be2a6d4e7388a4](https://github.com/google-deepmind/formal-papers/tree/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib):
- [NumericalAnalysis/LinearAlgebra/UnitaryProcrustes.lean:795–817](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/LinearAlgebra/UnitaryProcrustes.lean#L795) SVD unitary factor minimizes Frobenius distance; at positive determinant in real 3x3 case, orthogonal polar factor is proper rotation. Exact algebra is established, not a new theorem.
- NumericalAnalysis/TimeIntegration/PadeCayleySymplectic.lean:322–341 linear Hamiltonian condition plus invertible denominator guarantees symplectic rational propagation; PadeGauss.lean:1165 diagonal exponential A-stability; PadeStability.lean:961,1064 mixed-order dimensional restrictions and counterexample. Screened, defer general game spring integration; exact scalar modal evolution is strong baseline and A-stable is not phase-accurate nor universal nonlinear stability.
- Geometry/Euclidean/SignedDistance/Basic.lean:320 C2 eikonal and entire segment in open regular domain imply signed distance linear along normal ray. Torus.lean:248 exact regular toroidal parallel level. Screened, defer general mesh offset/collision claim: medial axes/non-smooth signed fields violate hypotheses; prior ring study already distinct force field.
- Actual [Mathdot core/math/basis.cpp:56–79](https://github.com/kasherdata/Mathdot/blob/91287fa20cfb75b23ecc121d082d4a2c10f5a404/core/math/basis.cpp#L56) Gram-Schmidt by columns; :421 rotation quaternion extracts from orthonormalized basis. This is legitimate existing behavior and can represent authored scale/shear convention; nearest rotation is a *different objective*, not a bug fix. Do not silently replace or apply to skeleton data lacking explicit intent.

## Guarded construction
Normalize M by positive scalar (max entry, then Frobenius norm/sqrt3; polar invariant to positive scale). Positive determinant only; mirrored transforms require explicit convention, not accidental reflection removal. For Q initially normalized M, E=I-Q^TQ, δ=||E||_F. If δ>=0.5 refuse specialist. Newton–Schulz correction Q_new=Q(I+E/2). In exact arithmetic right factor SPD and commutes with Q^TQ, so polar rotation unchanged while residual E_new=3E²/4+E³/4. Uniform scale normalization keeps rotation invariant. Final Gram-Schmidt gives O proper rotation numerically, avoiding leaving a merely near-orthogonal matrix.

For singular values of Q in [sqrt(1−δ),sqrt(1+δ)], ||Q−R_polar||_F ≤sqrt3 δ/(1+sqrt(1−δ)). Hence ||O−R_polar||_F ≤ ||O−Q||_F + this bound. Proper rotation angular error = 2 asin(min(1, normDifference/(2sqrt2))). Check this conservative angle bound plus 1e−10 rad floating margin against .01 degree, zero through four correction iterations. If rejected, use independent properly conditioned SVD/polar workflow when intended, otherwise refuse—do not use arbitrary Gram-Schmidt as supposedly equivalent nearest rotation. Exact arithmetic derivation; floating margin empirical not certified intervals. Original application is conditional stop rule using explicit angle bound plus native-style cleanup, not Newton–Schulz itself.

## Reproducible witness
`node experiment.js > results.json`. 1,280 synthetic float32 input matrices (160×8 families) with scales sampled across 1e−6 to1e6, proper random rotations, SPD perturbations, additive asymmetric controls, singular/reflection cases. Binary64 evaluation. Reference via symmetric eigendecomposition of M^T M plus inverse sqrt; independent full inverse-transpose Newton iteration as strong numerical comparator; planted rotation check for SPD cases. Reference refuses det<=0, min eigenvalue<1e−10, or insufficient orthogonality. 320 reflection/near-singular references withheld, not claimed valid. Three malformed matrices refused.

| family | admitted | native-style GS mean angular diff from reference | guarded mean (admitted subset) | guarded worst |
|---|---:|---:|---:|---:|
| near |160/160|.178945°|.000467°|.001755°|
| mild |160/160|1.433426°|.000242°|.001566°|
| moderate |147/160|4.641070°|.000211°|.001677°|
| heavy |11/160|24.531072°|.000357°|.001422°|
| near-singular |0/160|not reference-eligible|refused|—|
| reflection |0/160|not reference-eligible|refused|—|
| uniform scale |160/160|~.00000070°|same (zero correction)|.00000217°|
| general positive det |143/160|5.125671°|.000239°|.002159°|

781 accepted, 499 refused; zero observed bound violations with independent reference and stated rounding slack. 160 uniform-scale matrices admitted zero corrections, others usually 1–3. Worst accepted orthogonality residual <8.1e−16 in binary64. Planted rotation agreement <5.2e−6 degrees on reference-eligible SPD inputs (float32 input perturbation). Full inverse-transpose Newton comparator averaged ~3–5.7 iterations, angular error near machine precision; one fixed correction+GS is inadequate for mild/moderate distortions (moderate worst 1.59 degrees). Candidate each attempt costs Gramian and Gram-Schmidt plus one correction matrix multiply; not demonstrated faster than inverse Newton or SVD on actual hardware. No actual rig asset or skinning/deformation improvement measured. Native GS remains cheaper and potentially correct for the existing authored convention.

**Review only:** possible explicit nearest-rigid-transform QA/authoring tool, especially for mild shear/noise; compare actual imported transform conventions, FP32 angular/orthogonality behavior, exact reference and measured runtime. No PC, engine, main changes.
