# Authored quadratic-phase shutter integration (077/079/080 public math intake)

## Actual-source reading and limitations

- OpenAI family **077**, [Diagonal Fourier extension for positively curved surfaces in three dimensions](https://github.com/openai/math/blob/main/preprints/Diagonal-Fourier-extension-for-positively-curved-surfaces-in-three-dimensions-September-24-2026/Diagonal-Fourier-extension-for-positively-curved-surfaces-in-three-dimensions-September-24-2026.pdf), PDF blob `fad1f757b5f86b3e2f4a3970f1749715bdb0aede`. Actual p.1 Theorem1.1: compact smooth positively curved 2D surface in R³, definite second fundamental form, smooth boundary allowed, diagonal L^p extension bound for 3<p<∞ with surface- and p-dependent constant. It is not a pointwise or temporal reconstruction guarantee for a moving textured polygon.
- Family **079**, [Critical local smoothing for the three-dimensional wave equation](https://github.com/openai/math/blob/main/preprints/Critical-local-smoothing-for-the-three-dimensional-wave-equation-September-24-2026/paper.pdf), PDF blob `a9c2f9546989909fdd4440162a3b5499b60cd25e`. Actual p.1 Theorem1.1: L³ space-time norm on R³×[1,2] of free wave propagator bounded by positive Sobolev loss norm, for any strictly positive loss. Time integration recovers part of fixed-time norm loss; not every-pixel frame generation or arbitrary optics guarantee.
- Family **080**, [Endpoint convergence for the planar Schrödinger equation](https://github.com/openai/math/blob/main/preprints/Endpoint-convergence-for-the-planar-Schrodinger-equation-September-24-2026/paper.pdf), PDF blob `6b8bf2de533d0b7bc85d9533622c78d9c18caa53`. Actual pp.2–3 Theorem1.1 and §1.2: H^(1/3)(R²) initial data, full-measure spatial set, Gaussian regularization limit first, all real t∈(0,1), continuity to t=0. Paper explicitly does not assert stronger local L³ maximal estimate. Almost everywhere continuum limit does not bound fixed discrete temporal error.
  
The wave-phase integrals and time averaging are inspiration. None of those global theorems is necessary for our independent elementary finite-phase derivation; we have not verified their proofs. No claim this is a new theorem.

## Narrow application: authored procedural material wave over a shutter

A finite sinusoidal term whose phase throughout a centered shutter exactly equals p+A t+B t², t∈[-1,1], has mean I=(1/2)∫exp(i(p+At+Bt²))dt. This can model explicitly authored scrolling ripples, fine repeating pattern, or sinusoidal optical fringe under known constant acceleration in phase. The real part gives the cosine term. Any unknown phase, varying amplitude/visibility, disocclusion, alpha test, changing BRDF, arbitrary bitmap, or nonlinear/quadratic-in-UV mapping without certified phase metadata refuses the method; never equate this to integrating all final lighting. Authored sum of terms can budget errors per absolute amplitude and sum them via triangle inequality.

Three exact-math error-controlled paths:
1. Taylor-expand only exp(iBt²), not the high-frequency linear carrier. With M_k(A)=(1/2)∫t^k exp(iAt)dt, even M_k real:
I≈exp(ip)[M0 + i B M2 − B² M4/2].
M0=sin(A)/A; M2=sin(A)/A+2cos(A)/A²−2sin(A)/A³; M4=sin(A)/A+4cos(A)/A²−12sin(A)/A³−24cos(A)/A⁴+24sin(A)/A⁵. At |A|≤2 use even-cosine Taylor series (12 terms; alternating/remainder <2^24/(24!·25)). The real Taylor-exponential remainder yields absolute mean error ≤|B|³/42. Splitting into n equal panels gives local B/n² and same average bound ≤|B/n²|³/42. Constant velocity B=0 is the old exact sinc case, not a unique benefit.
2. Fast nonstationary carrier: if m=|A|−2|B|>0, integrate by parts twice. Approximate by endpoint difference [exp(iφ)(−i/φ'−2B/(φ')³)]/2. Remainder magnitude ≤12B²/m⁴. Refuse if the derivative crosses or approaches zero. This uses only endpoint sin/cos and avoids aliasing of rapidly oscillating sampled waves.
3. Ordinary four-point Gaussian quadrature with composite panel error bound. For local phase and derivative d=|A|+2|B|, D8≤8! Σ_{j=0..4} d^(8−2j)|B|^j/((8−2j)!j!). Normalized integral four-point Gauss error ≤K D8/n^8, K=2^8 (4!)^4/(9 (8!)^3), from standard nonnegative Peano kernel. A separate recursively split local Gauss baseline uses the same bound. No standard shader API changes.

Use 5e-5 exact-math budget (reserve half of nominal 1e-4 for eventual implementation). Choose least estimated sine/cosine pairs, not runtime. Taylor cap16 panels, domain |A|<=256, |B|<=32, |p|<=π; known exact quadratic only. Candidate remains research. Arbitrarily high frequencies/phase coefficient errors and GPU fast trig rounding not included in proof. Preserve exact source path or existing phase integration on refusal; TAA remains independent.

## Reproducible CPU witness

Run `node witness.mjs`. 4200 randomized complex shutter means, seven families, independently integrated using composite 16-point Gauss with doubled panels; maximum reference disagreement 1.44e−15. Zero observed analytic bound violations for candidate and independent adaptive Gauss baseline. Candidate worst absolute error <4.87e−5; chosen branch counts and controls in results.json. Bound is exact-arithmetic mathematical; this code is ordinary binary64 and does not prove outward floating-rounding.

| Family | Candidate RMS | Adaptive Gauss RMS | Candidate trig pairs / adaptive Gauss |
|---|---:|---:|---:|
| Linear | 2.79e−16 | 1.02e−6 | 1200 / 206272 |
| Slow | 1.03e−5 | 4.05e−6 | 1660 / 2892 |
| Small curvature | 2.81e−6 | 1.36e−6 | 1312 / 64684 |
| Near stationary | 9.36e−6 | 6.82e−7 | 13746 / 65344 |
| Fast curved | 2.24e−6 | 2.59e−7 | 4556 / 283000 |
| Strong curvature | 1.02e−5 | 7.66e−7 | 13442 / 54048 |
| Near zero | 5.00e−6 | 4.82e−7 | 1324 / 2480 |

Estimated trig pairs conservative for small-argument polynomial moments, but ignores substantial polynomial arithmetic (36 series terms per small-argument panel), branch divergence and GPU/compiler behavior. Adaptive Gauss is more accurate than candidate in all curved families. For slow/near-zero terms, direct Gauss may be faster in practice and is clearly more accurate; select by measured native workload, not pair count. Fixed 16/32 samples can alias severely at fast velocities.

24 authored sequences ×120 frames (2880 scalar intensities, 2856 temporal deltas): candidate RMS 1.362e−6, delta error RMS 1.894e−6; exact linear-carrier sinc ignoring acceleration .001993/.002660; 32-midpoint .05189/.05551. This demonstrates much less false flicker on known moving procedural fringes; **not arbitrary image enhancement or frame generation**. Deliberate hidden cubic phase .25t³ causes .03212 complex error if wrongly admitted, so explicit provenance/guard is critical. Unknown cubic, too-fast, too-curved cases refuse. Need actual GPU F32/FP64 and shader arithmetic tests, compare strong analytic Fresnel/quadratic-phase implementations, validate a real authored material. No engine, GPU, PC or production assets used; no claim of novelty or speed.
