# Guarded radial diffraction pupil profile (Zernike–Bessel transfer)

Research only, for optional authored artistic/optical lens kernels. Not a replacement for geometric depth-of-field, not a game camera simulation.

## Source and screened items
[Netzer Moriya, A Hybrid Zernike–Lyapunov Framework for Aberration-Based Statistical Wavefront Reconstruction of Chaotic Optical Surfaces](https://arxiv.org/abs/2506.16847), with pinned Google formalization:
- [WavefrontSWRF.lean:653](https://github.com/google-deepmind/formal-papers-2025/blob/2b76adaaed316373e74e4d8467083fc1f8d8b6c7/arxiv/2506.16847/Papers/arxiv_2506_16847/WavefrontSWRF.lean#L653) exact radial Zernike Fourier identity, :182 normalization counterexample, :707 original printed Fourier formula counterexample. Correct radial exponent sign and area normalization matter.
- SWRFSpectralConsistency.lean:637 repaired stationary-field projection covariance identity; independent modal realization does not generally preserve arbitrary finite-aperture spectral covariance. No stochastic claim transferred here. Lean not independently compiled.
- Actual Mathdot [bokeh_dof.glsl](https://github.com/kasherdata/Mathdot/blob/6b15d8b4b4d105e080f233b81af521330abdeb39/servers/rendering/renderer_rd/shaders/effects/bokeh_dof.glsl#L16) box, hexagonal, circular modes; existing geometric blur is NOT the same physical model as diffraction. This would be an offline optional authored kernel table only.
- Other screened items: Keyfitz–Kranzer arXiv:2607.28860, pinned 2026 SmoothBreakdown.lean:454 actual reciprocal derivative theorem requires nonzero u, classical smooth solution, nonzero spatial derivative and special homogeneous flux; ClassicalRiemann.lean:1035 corrected shock-limit sign. No practical transfer to generic physics/atmosphere/cloth without deriving conservativity and entropy-stable multidimensional numerical solver; defer.
- Protein combinatorial interaction model arXiv:2608.29086, MoleculeErrata.lean:84,89 exact counterexamples to unrestricted integral/rational inclusion and equality due to infinite hexagonal tiling. Finite variant not generally proved; geometry adjacency inspiration only; defer rather than claim a new procedural mesh algorithm.

## Original conditional witness
Scalar Fraunhofer diffraction for unit disk, uniform pupil amplitude, radial phase in radians phi(t)=a P1(2t−1)+b P2(2t−1), t=r². Remove constant piston midpoint of exact quadratic extrema on [0,1] (intensity unchanged); then B=max |phi|. Normalized complex amplitude A(x)=integral_0^1 exp(i phi(t)) J0(x sqrt(t)) dt. Radius x is dimensionless spatial frequency, not screen pixels. No source-spectrum wavelength, aperture shape, lens thickness, geometric defocus, focus model, polarization, caustics or asymmetric aberrations.

For integer p even, Taylor expansion exp(i phi) through degree p, remainder ≤B^(p+1)/(p+1)! by real-parameter integral remainder and unit modulus derivatives. Expand resulting complex polynomial in shifted Legendre basis P_j(2t−1), equivalent to unnormalized radial Zernike R_{2j}^0. Its normalized transform is 2(-1)^j J_{2j+1}(x)/x, continuous at x=0. Gauss quadrature with 2p+2 nodes exactly integrates coefficient polynomials in ideal arithmetic. Since |J0|≤1 and pupil normalized, amplitude discrepancy ≤e. |A|≤1 implies intensity discrepancy ≤(2+e)e. Admit the smallest p∈{2,4,6,8} with bound≤5e−4; refuse otherwise, nonradial shape and x outside [0,20] (finite-series floating point range). Bound is absolute intensity relative to unaberrated on-axis intensity, not relative pixel error or energy over infinite frequency plane. Float64 computation is tested rather than outward-certified. Use only for this model, no claim about source's broader chaotic optics.
 
## Reproducible witness
`node experiment.js > results.json`; 240 deterministic phase presets in six modes, 161 radial locations (121 grid+40 separate random radii). Candidate uses Bessel power series for transform, independent reference 96-point radial Gauss-Legendre + 128 angles for J0; 8/16/32 Gauss radial baselines use same independent angular quadrature. Precompute frequency tables for all methods (not a timing test). The ideal analytic identity matched tested radial basis j=0..8 vs quadrature with worst absolute 8.19e−11. 187 admitted, 53 refused by phase bound; 80 modeled nonradial and 80 out-of-frequency-range explicitly refused. Zero admitted cases exceeded analytic bound +1e−9 rounding slack. Largest observed admitted intensity error 5.68e−5; max relative numerically integrated finite-band energy error .0153%. For equal-cost reference use Gauss quadrature, not just Airy zero-aberration.

| phase family | Taylor accepted /40 | mean basis terms admitted | Taylor worst absolute error | 8-node direct worst |16-node direct worst|
|---|---:|---:|---:|---:|---:|
| mild |40|5.30|3.85e−6|5.76e−8|2.78e−15|
| medium |40|10.90|1.48e−5|6.69e−6|2.34e−15|
| strong |33|14.70|5.39e−5|1.80e−4|4.05e−12|
| severe |3|14.33|1.76e−5|8.04e−2|5.69e−5|
| pure defocus |40|7.75|6.20e−6|3.11e−7|2.34e−15|
| cancellation |31|14.42|5.68e−5|5.72e−5|1.66e−13|

57 of 187 admits use fewer than 8 terms (37 mild, 1 medium, 19 pure defocus), remainder often costlier than direct 8 or 16 nodes. All 32-node baseline matched 96-node reference within 2e−15 on this finite synthetic suite. Real exact integration is not certified by their agreement. Taylor also requires coefficient quadrature per lens preset and Bessel basis construction. No measured runtime improvement; ordinary precomputed direct radial quadrature is the strongest practical baseline. The candidate's differentiator is explicit absolute truncation bound in ideal arithmetic, not superior quality or demonstrated FPS. Near Airy zeros absolute error bound permits large relative error; physical energy and finite pixel integration need separate checks.

**Hold:** use direct quadrature for exploratory authored diffraction profile; no Taylor engine integration now. Test actual lens/bloom image, wavelength-dependent and pixel-area normalization before any production feature. No PC, main, engine edits.
