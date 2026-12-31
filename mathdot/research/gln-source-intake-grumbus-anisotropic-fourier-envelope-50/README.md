# GLn source intake: anisotropic Fourier coefficient envelope

Source-only receipt, public constantterm/gln commit `9924a353b78b2920c20fdf585ae0e302d6206451`, recursive tree `67b01c7c25b2ab0d38bded4db7c131a31dd541ce`. Canonical prior 1802 at `1c2ce76bb4e56cb5ae56107ee6ba9e014cfab407`. Read 80 complete files; retained 50 pure mathematical modules, 98 actual selected proof/term body anchors, 10566 LF-split source lines, all exact tree/content blob matches. Zero overlap against previous conservative registered paths. Proposed 1852 after adoption, not completion denominator. Exclusions not counted. FNV1a64 excerpt fingerprints over UTF-16 code units joined by LF; authoritative exact blob SHA. No Lean execution or proof validation.

## Actual source

- [FourierWithParameters.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AbelianVarieties/MumfordTate/TateForms/Analysis/ThetaGrowth/FourierWithParameters.lean), blob `cae2f44c50cc2fe0d42738f0029a3bad2c915bd3`. L11–68 shifts complex contour of an entire periodic function with global quadratic growth to obtain Gaussian harmonic coefficient decay, bounding shifted integrand and unit cube volume. L74–83 begins parameter analyticity under integrals. The growth premise is substantial, not established by finite real samples.
- [FourierTail.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AbelianVarieties/MumfordTate/TateForms/Analysis/SeriesPairing/FourierTail.lean), blob `fcb7aac7ca2dc4ed7e94a9ab28a1cfca3434b8ff`, L6–55 establishes portions of finite rectangular cutoff tail proof from assumed Gaussian coefficient envelope, reducing product-coordinate bounds to geometric series. This is complex-plane proof mathematics, not a texture compression theorem.
- GaussianFourierDecay.lean L255–315 reconstructs entire periodic functions from coefficients once Gaussian summability and complex shifts are controlled. This is related to earlier Gaussian/Poisson work, but below uses anisotropic growth covariance to select finite support.

## Independent finite anisotropic specialization

Let a known analytic 1-periodic d-dimensional response F extend holomorphically to complex shifts with certified global bound |F(x+i y)| <= M exp(y^T Q y), Q real SPD, for all real x in unit torus and real y. Under this premise contour displacement and periodic boundary cancellation give, for coefficient c_k=integral F(x) exp(-2*pi*i*k dot x) dx,
```
|c_k| <= M exp(y^T Q y + 2*pi*k dot y).
```
Optimal real displacement y=-pi Q^-1 k gives |c_k|<=M exp(-pi^2 k^T Q^-1 k). Standard anisotropic quadratic minimization, not a new theorem or a claim that the source uses this particular matrix. This permits anisotropic harmonic index retention based on ellipsoid k^T Q^-1 k<=R^2 instead of uniform cutoff. For omitted indices, split the exponent in half and bound remaining lattice sum by the smallest eigenvalue of Q^-1:
```
sum_omitted |c_k|
 <= M exp(-pi^2 R^2/2) * (1+sqrt(2*lambda_max(Q)/pi))^d.
```
Reason: sum over the entire integer lattice of exp(-a||k||^2), a=pi^2/(2 lambda_max(Q)), factorizes into d sums; 1D sum <=1+sqrt(pi/a) by monotone Gaussian integral comparison. Thus uniform absolute real-domain reconstruction error bounded (given actual Fourier series convergence, guaranteed by this envelope for continuous F). For known diagonal Q, use product-specific per-axis sharper sums or direct finite omitted coefficient bounds. For real F retain symmetric +/- indices and actual decoded coefficients; add coefficient quantization error sum and phase/evaluation error. If F only extends to a bounded complex strip, constrained shifts are needed and Gaussian optimum may be outside; do not assume entire growth. If only actual finite samples/FFT available, cannot infer any such analytical premise or guarantee unobserved continuum detail. Signed harmonics do not preserve positivity automatically; no arbitrary visibility, sharp boundaries, grazing singularity or unknown texture inference.

Potential specialist is offline authored periodic analytic angular/material response (or exactly known smoothly procedural texture), storing sparse harmonics on selected directions; this is about retaining real authored detail at smaller bytes, not hallucinating texture. Strong controls are directly measured coefficient magnitudes and exact finite decoded FFT reconstruction (often tighter), ordinary anisotropic textures/mips/EWA, standard low-rank LUT or DCT/Fourier coding, conventional block compression and native lookup. At equal memory/read/work budget actual GPU sine/evaluation costs can overwhelm any byte savings. No measured author-domain eligibility or visual superiority; HOLD prototype pending ordinary-first actual game image/memory evidence. No stained-glass focus.

## Coordination

Fresh Mathdot main `bf6c9467a24c384a09d6a12cf8eea650d17ce5eb`, ledger `184867dbd58008d5f5c85144749bffd0cbe3bf1d`, failed results `c7d37281d2a4489cb4f1eae6caff17fdd07e90d5`, SWARM `166528b06d233a172ccf77c65566c048a87c9843`, Cloud board `2d14e92e0778077b47344d749868113749e1262f` unchanged before archive. Own source-only review, no PC/main/engine/shared files, no prototype, GPU or theorem validation.
