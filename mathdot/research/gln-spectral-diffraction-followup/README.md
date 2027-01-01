# Spectral angular grating follow-up — REJECT harmonic runtime change

Round 50 candidate from `gln-angular-diffraction-grating` (Fejer kernel). This is a CPU-calculated optical response, not a Godot render, actual GPU benchmark, physically calibrated BSDF, or human perception test. No new source-file count. No engine changes.

Optics: finite 64-element coherent grating spacing 1600 nm, slit ratio 0.45. The normalized intensity is `[sinc(Nq)/sinc(q)]² sinc²(0.45t d/λ)` for `q=t*d/λ-round(t*d/λ)`. Rectangular slit diffraction envelope and array factor are ordinary optics, see [Cornell diffraction notes](https://muchomas.lassp.cornell.edu/p214/Notes/Interference/node19.html). Spectral response integrates sampled 380–780 nm blackbody (6500 K, NOT D65), Wyman/Sloan/Shirley 2013 Eq4 analytic approximate CIE XYZ curves ([JCGT](https://www.jcgt.org/published/0002/02/01/)), then linear XYZ→sRGB. Fixed explicitly authored gain (0.15N) and base (0.015) followed by Reinhard and sRGB display mapping. Display-code RMS/max are continuous numerical code differences, not measured JND. Not energy normalized in outgoing solid angle; optical geometry omits polarization, blaze, multiple scattering, spatial coherence variation.

Fixture: cylindrical surface `x` across [-0.8,0.8] radius, normal `asin(x)`, orthographic view, light angle `l` in 12 equal values 0.15–0.65 rad. Centered screen pixel intervals of width 1.6/W, W=32,64,128. Independent light incidence width 0.0093/0.05/0.15/0.3 rad; each pixel uses actual `t=sin(l)*sqrt(1-x²)-(cos(l)+1)*x`. 10,752 pixel fixtures; rows are independent lighting configurations, not one physically rendered image. Reference: 32769-point 1nm-spectrum direction-cosine table on [-2,2], double interpolation and 64×64 Gauss angular integration, plus independent direct spectral check at 16 locations per regime (maximum .00106 display code) and 0.5 vs1nm convergence 4 per regime (max3.56e−5 code). Supplemental broad 128×128 tests: .3rad 64-vs128 RMS .049/.089/.237 codes, 96-vs128 .0036/.0077/.0166 codes; .15rad 64-vs128 RMS below0.0002 codes. Broad comparisons below use refined reference.

Candidate: prior harmonic expansion, each term times separate sinc of local affine pixel/light widths, threshold 1/1024 angular tail, finite slit envelope at central direction only; integrate 5nm spectrum (81 wavelengths) and test 2nm/10nm. Local linearization and center envelope cause bias not covered by prior angular harmonic tail certification. 889–4126 retained terms per pixel, before tail setup/sinc/cos calculations.

Ordinary control: 2048 entries RGB16F spectral direction LUT (12 KiB nominal) evaluated with actual geometry via 16×16 ordinary Gauss quadrature (256 interpolating RGB reads); alternative double exact two-box filtering of linearly interpolated table via second antiderivative of piecewise-linear interpolation (four cubic evaluations, requires extra double first/second prefix arrays ~96 KiB, plus ordinary LUT, slope can be derived; actual float32 conditioning and GPU cost untested). This alternative shares local affine-angle approximation, yet much better than the harmonic candidate. Double precision baseline is not claimed as an immediately suitable GPU implementation.

RMS display codes at W=64: width .0093/.05/.15/.3 rad harmonic 1.137/1.577/3.438/6.118; LUT2048+prefix 0.148/0.080/0.358/1.030; ordinary 2048+16sq sampling .133/.114/.461/1.269. W=128 harmonic .483/1.165/3.326/6.285 vs LUT+prefix .164/.101/.444/1.260. At broad W=64, anatomical-free neutral cylinder fixture: harmonic 222/768 pixels >10 code, prefix 4, quadrature 2. Ordinary direct analytic and precomputed table filtering remain stronger on these constrained authored materials. Dynamic varying spectrum/grating parameters not demonstrated; reject adding a new general renderer. Retain as a precomputed ordinary specialty authoring effect if user ever needs diffraction/holographic material. Images `comparison64.png` (192x48 rows reference, LUT1024×8×8, harmonic5nm) and `prefix_comparison64.png` (128x48 reference, prefix1024), unscaled raw CPU calculations at diagnostic strip resolution.

Reproduction with Python 3, NumPy, Pillow:

```
OPENBLAS_NUM_THREADS=1 python experiment.py
OPENBLAS_NUM_THREADS=1 python second_integral.py
OPENBLAS_NUM_THREADS=1 python ref_check.py
OPENBLAS_NUM_THREADS=1 python refined_comparison.py
```

Results JSON includes elapsed wall time only as a reproduction receipt, not fair GPU or CPU method benchmark. Inputs deterministic, no random samples.
