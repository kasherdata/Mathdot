# Family 078: Bochner–Riesz volume texture filter — negative transfer + bounded approximation

Source: [OpenAI raw manuscript](https://github.com/openai/math/blob/main/preprints/Bochner-Riesz-Multipliers-in-Three-Dimensions-September-24-2026/Bochner-Riesz-Multipliers-in-Three-Dimensions-September-24-2026.pdf), PDF blob `2dd11d2a25a1d2fc0dd86bfca549162f970d8d5b`. Read PDF Eq.(1.1) and Theorem 1.1 (p.2): the continuous Fourier multiplier is (1-|ξ|²)_+^δ; for every δ>0 it has a finite L³(R³) operator norm, initially on Schwartz functions. This is an integrability/continuity claim, not a uniform pointwise-error bound, nonnegative spatial kernel, Nyquist reconstruction theorem, or GPU algorithm. The manuscript is raw research; this study does not verify its 100+ page proof. Our numerical witness does not rely on its truth.

## Original transfer test

Use a compact radial frequency taper Bδ(f)=max(0,1-π²|f|²/(6δ))^δ as volume-texture minification filter, calibrated to match the quadratic small-frequency term of a unit cube physical voxel footprint. Compare ordinary separable box average from 2,4,8 midpoint samples per dimension, exact cube averaging (product of sinc(π f_i)), second-moment-matched Gaussian, and sharp radial/cubic Nyquist filters. Test 11,520 independent weighted plane waves (6 families ×40 sets ×48 modes). Frequencies in cycles per coarse voxel. Errors are continuous transfer errors (not PSNR on downsampled real game frames) and high-frequency energy can remain under physical box averaging: a true physical sample box is not an ideal anti-alias lowpass. Therefore the JSON separately records energy leaving the Nyquist cube and attenuation inside it, rather than interpreting either alone as image quality.

Best BR order among five tested (δ=.25,.5,1,2,8) / direct 8-midpoint / exact cube transfer RMS:
- smooth: .000296 / .000831 / 0
- near Nyquist: .00875 / .00416 / 0
- high: .06485 / .00385 / 0
- axis: .10991 / .00687 / 0
- diagonal: .00343 / .00293 / 0
- mixed: .05126 / .00358 / 0

The low-order tapers suppress non-Nyquist energy at the expense of massive passband loss. Sharp cutoffs entirely remove non-Nyquist content but also blur or ring; their hard-edge behavior is not a good physical footprint model. A periodic 32-unit binary step embedded in a 3D volume (2049 samples, window ±2 around edge) has exact cube response clamp(x+0.5,0,1). Midpoint baselines evaluated directly on the binary signal; radial FFT analogues evaluated via 256 odd Fourier harmonics, more than enough to cover compact cutoffs. BR δ=.25, .5, 1, 2 yield negative density minima −.06480, −.04506, −.02727, −.01119; δ=8 still −.000285. Matched Gaussian has positive response but wider transition. Midpoint averages remain nonnegative. Exact cube is exact by definition. General BR volume mip integration HOLD: no universal advantage or positivity; an isotropic radial response also cannot match orientation-dependent cube footprints.

## Small bounded alternative for authored finite modes only

For each component use P(x)=1−(πx)²/6+(πx)^4/120. For |x|≤0.5, the alternating Taylor series gives 0≤P−sinc≤(π|x|)^6/5040; both P and sinc are in [0,1]. Telescoping the product gives |∏P−∏sinc|≤Σ(π|x_i|)^6/5040. Admit only if all components within [-0.5,0.5] and the sum bound ≤1e−4; otherwise use exact sinc. For finite authored coefficients, amplitude-weighted sum of individual bounds bounds complete signal error. The separate 20,000 random frequency check accepted 4,371; observed worst error 9.846e−5, no observed bound violation. Full test smooth transfer RMS 1.022e−5, mixed 1.311e−5, high all exact fallback. This is a cheap-polynomial research hypothesis, not a performance win yet: gate costs, FP32 rounding, compiler, and exact sinc implementation all need measurement; precomputing exact responses may be superior. Never apply blindly to sampled bitmaps/density data; unknown/discontinuous source retains physical spatial filter. No actual engine source or GPU edits.

Run `node test.mjs` to reproduce JSON with deterministic PRNG. The exact reference is analytic for these independent plane-wave tests; step reference independent clamp. No actual GPU or production assets. Known limitations: not all modes are commensurate with a shared volume; no alias phase cancellation claim, no cross-mode interference, no perspective screen footprints, no anisotropic mip textures or real GPU timing.
