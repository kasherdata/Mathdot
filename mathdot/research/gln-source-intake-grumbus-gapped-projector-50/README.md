# GLn source intake: gapped polynomial range projectors

Source-only receipt, public constantterm/gln commit `9924a353b78b2920c20fdf585ae0e302d6206451`, recursive tree `67b01c7c25b2ab0d38bded4db7c131a31dd541ce`. Canonical prior 1652 at `36988e81580b78b47389a9e8b420a83f0d46189f`. Read 80 complete source files, retained 50 pure mathematical modules, 100 actual selected proof/term body anchors, 7519 LF-split lines, all exact tree/content blob matches. Zero overlap against prior conservative tracked sources; proposed 1702 after adoption, not completion denominator. Exclusions not counted. TSV FNV1a64 fingerprints over UTF-16 code units of selected body excerpt joined by LF; exact blob SHA authoritative. No Lean execution or proof verification.

## Actual source

- [OrthogonalProjector.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Arakelov/Hodge/ChernForms/OrthogonalProjector.lean), blob `2b7f69e43d4d70777cb6e96bb4970e7c052958ea`, L14–40 constructs a smooth generalized inverse relation for a constant rank Hermitian matrix family using characteristic polynomial with the zero root powers divided out. Nonzero constant coefficient is necessary. L65–80 applies it to obtain Hermitian projector onto the range of a rectangular operator under constant-rank input. This is exact symbolic analysis, not a claim that characteristic polynomial computation is numerically good.
- [PolynomialNorms.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Arakelov/HermitianLineBundles/StrictInclusions/PolynomialNorms.lean), blob `99cbffc570779b2dd360487421b9f0ce8f88fc04`, L41–60 uses Fourier circle coefficient orthogonality to bound coefficients by unit torus supremum, L62–82 uses geometric series for coefficient-weighted bounds on smaller polydisc. Do not import complex analytic supremum bounds from only real samples.
- Contraction/Seminorms.lean L32–73 proves a limiting finite-test contraction bound plus residual under a specific ultrafilter hypothesis, not a practical runtime test from unspecified probes.

## Independent finite computational specialization (candidate only)

For a known real symmetric PSD matrix A with eigenvalues in {0} union [m,M], 0<m<M, let P be its exact orthogonal range projector. If the distinct positive eigenvalues lambda_j are known, Q(t)=product_j(1-t/lambda_j) gives P=I-Q(A) exactly. This follows by acting on each eigenvector, including the nullspace; no characteristic polynomial coefficient calculation is recommended. More practical strong ordinary Chebyshev control substitutes
```
r_n(t) = T_n((2t-M-m)/(M-m)) / T_n(-(M+m)/(M-m))
P_n = I-r_n(A).
```
Then r_n(0)=1, so P_n annihilates exact nullspace. Operator norm ||P_n-P||_2 <= 1/|T_n(-(M+m)/(M-m))| via spectral theorem, uniformly over known spectrum. With n>=1 all nonzero outputs remain strictly positive but not necessarily <=1 (not necessarily a true projector or physical positivity/passivity constraint). This is standard polynomial spectral filtering, related to earlier reciprocal/heat receipts, here targeting range projection specifically.

Input matrix quantization matters. If Atilde differs by ||Atilde-A||_2<=delta and p(t)=sum c_k t^k is a fixed exact polynomial, then telescoping noncommutative power differences gives
```
||p(Atilde)-p(A)||_2 <= delta sum_(k>=1) k |c_k| H^(k-1),
H >= max(||A||_2,||Atilde||_2).
```
Add coefficient decode, recurrence rounding and finite output precision errors separately. The exact projector of the perturbed matrix can jump at rank changes; this bound is to the known original certified P. No claim matrix projection itself remains correct for arbitrary slightly perturbed near-nullspace. Known positive spectral gap and rank domain require proof or trusted authored metadata; if rank changes, spectral interval seals fail, or transform changes conditioning, refuse. Small m relative M can make n too expensive; conditioning squared for forming A=B B^T, so using B's actual sparse matvec factors avoids constructing dense A but not its conditioning. A numerical Chebyshev three-term recurrence is the control rather than naive monomial expansion.

Possible specialist: apply a known authored sparse linear material-response or animation constraint-subspace projector when explicit orthonormal basis storage is a real bottleneck and sparse operator already exists. Standard thin QR/SVD/orthogonal basis, direct B(B^T B)^-1 B^T if well-conditioned with stable factor solve, ordinary iterative LSQR/CG and precomputed projection are required comparators. Small dimensions/repeated known basis generally favor direct factorization; no actual workload has shown value. No mesh simplification/relief, no new shader or physical projection claim. Only source-based mathematical receipt; HOLD until ordinary-first real appearance/efficiency/memory comparison.

## Coordination

Fresh main `bf6c9467a24c384a09d6a12cf8eea650d17ce5eb`, ledger `184867dbd58008d5f5c85144749bffd0cbe3bf1d`, failed results `c7d37281d2a4489cb4f1eae6caff17fdd07e90d5`, SWARM `166528b06d233a172ccf77c65566c048a87c9843`, Cloud board `2d14e92e0778077b47344d749868113749e1262f` unchanged before archive. Unique review-only research, no main/PC/engine/shared file changes, no prototype, GPU or theorem validation.
