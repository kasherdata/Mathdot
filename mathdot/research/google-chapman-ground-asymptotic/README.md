# Google Fourier–Bessel source transfer: uniform bounded Chapman ground approximation without LUT

**Research-only, HOLD shader.** A distinct mathematical bound and fixed-parameter no-texture polynomial for upward optical columns in a spherical exponential atmosphere. Does not duplicate or replace the prior curved-column/2D LUT study, does not modify native PhysicalSky or sun-shadow idea137. No PC, renderer code, native/GPU test, timing or visual fidelity claim.

## Source receipt and primary literature

Google DeepMind formal-papers-2026 pin f9d1bd914e884d4f49573abc7aa3f2ba82fec413, [arXiv:2609.26537v1, Notes on Fourier-Bessel wavelets](https://arxiv.org/abs/2609.26537), Marcel Venturotti and Georgios Exarchakis; README blob c7b2ace4ea5cc001bd474c10d26478878ae4c4a1 reports missing 2π factor and m=0 restriction correction to source formulas. Actual selected Lean bodies:
* `arxiv/2609.26537/Papers/arxiv_2609_26537/FourierRepresentation.lean` 58e6fff6bd40e5502341f0785ead9bea93d95451 L157–206 Gaussian radial BesselJ integrals transformed to modified BesselI using Weber integral and rescaling; L208–224, L256–310 corrected `fourierWavelet_eq`, angular factor and radial Hankel decomposition, only m=0 or K=0 permits stated correction. No direct wavelet-to-atmosphere theorem.
* `.../Normalisation.lean` 4bbf0c259bd70e99f54a835ba81fdafde811ddae L605–677 scaled/unscaled response distinction and zero-frequency relation. No arbitrary normal-map or filter transfer.
No explicit sorry/admit/axiom/unsafe token seen in these file texts; imports not checked or Lean executed; no proof certification.

Relevant primary atmospheric source: D. Vasylyev, [Accurate analytic approximation for the Chapman grazing incidence function](https://doi.org/10.1186/s40623-021-01435-y), Earth Planets Space 73:112 (2021), public [author/institute PDF](https://elib.dlr.de/142416/1/Vasylyev-2021-Earth%2C_Planets_and_Space.pdf), especially table1 and Eqs. 13–15,35–36. Links Chapman exponential atmosphere to incomplete modified Bessel functions (Macdonald K), and derives uniform asymptotic expansions. Table1(b) supplies classical Fitzmaurice leading erfcx approximation, not a claim newly invented here. Our narrow result independently derives a simple error bound and first correction from positive altitude integral; not copying the published formulas or claiming novelty against all asymptotics. At exact horizon it reproduces standard first term of the complete Bessel asymptotic.
Prior Mathdot `review/spherical-atmosphere-optical-columns` commit 1c3a97cbeb4f9949cc1e9a5e90321a16601840d1 already compared curved species columns, certified piecewise chord/tangent integration, 2D species and direct RGB transmittance LUTs, single-scattering checks and default optical saturation. That approach remains the stronger general altitude/direction renderer building block. We intentionally do not repeat LUT/visual comparisons. New scope: no-LUT analytic upward column bound, not downward-to-top rays, arbitrary profiles or full atmosphere.

Current Mathdot source pinned 80acbce3de5f80060be41e9946275293a84d410a: `scene/resources/3d/sky_material.cpp` blob 823167a0ae1f471916c9fe007b130aa169e303ba L760–788 uses nominal zenith scales H_R=8.4 km, H_M=1.25 km and shared empirical (1/(μ+.15(3.885+54.5μ)^{-1.253})), μ=max(0,up·view). L790–815 applies analytic phases, artistic in-scattering/ground/disk corrections and output exponent. This is a cheap existing authored approximation (not a demonstrated defect). Large optical column errors are often negligible in actual default transmittance because of optical saturation, as previous study found. No default change justified.

## Exact-real derivation in narrow physical model

Spherical atmosphere starting at radial distance R>0, exponential scale height H>0, outward unit ray cosine μ∈[0,1], normalized local density (actual density at start can subsequently multiply). Define X=R/H. Let dimensionless altitude increment t=h/H and normalized optical column M=path integral of exp(-h/H) divided by H. Geometry change from path distance to altitude gives
```
D = X² μ² + 2 X t
M = ∫₀∞ e^(−t) (X+t) / sqrt(D+t²) dt .
M0 = ∫₀∞ e^(−t) X / sqrt(D) dt
   = sqrt(π X/2) erfcx(μ sqrt(X/2)).
```
At μ=0 integrable t^-1/2 singularity, use t=z² or exact Bessel relation for independent oracle. At μ=1, M=1. Horizon M=e^X X K1(X); leading M0 and correction below match classical horizon expansion, not new Bessel identity.

Let w=e^-t X/sqrt(D), a=t/X and b=t²/D≤a/2. Exact integrand / leading integrand is (1+a)/sqrt(1+b), between 1 and 1+a. The density w normalized to unit mass has E[t^k]≤k!: factor multiplying e^-t is decreasing in t, so covariance of increasing t^k with decreasing factor nonpositive (pairwise integral proves it), versus unit exponential. Consequently M0 ≤ M ≤ M0(1+1/X). Midpoint M0(1+1/(2X)) absolute relative error ≤1/(2X).

**Second-order accurate simple correction:** Taylor inequality 0≤(1+b)^−1/2−(1−b/2)≤3b²/8 for all b≥0 follows derivative remainder. Thus difference from 1+a−b/2 is at least −ab/2≥−a²/4, at most 3a²(1+a)/32. Integrated relative to M0, moments E[t²]≤2,E[t³]≤6 yield deviation between −.5/X² and .1875/X²+.5625/X³, hence max magnitude≤.5/X² for X≥2.

First-order correction integral collapses by parts:
```
g(t)=X/sqrt(D); g'(t)=−X² D^(−3/2)
∫ e^-t g(t) b dt = (1/X)∫e^-t g(t)(2t−t²)dt
M1 = M0 + (1/(2X)) * I2
I2 = ∫ e^-t t² X/sqrt(D) dt .
|M−M1| ≤ M0/(2X²), so relative error ≤1/(2X²), X≥2.
```
Boundary term t² e^-t g at 0/∞ vanishes even horizon. This bound is exact-real calculus, no numerical rounding claim. At X758.45 (Earth-like Rayleigh) bound8.692e-7; X5096.8 (Mie) bound1.925e-8. If both species approximate relative error ≤ε and nonnegative extinction coefficients, Beer-Lambert relative optical depth errors ≤ε; absolute transmittance error ≤ε/[e(1−ε)] for ε<1 by mean value; this applies only to optical T, not final stylized sky RGB.

**Compact single polynomial per fixed X:** set x=μ sqrt(X/2), u=1/(1+x), v=(1+x)(sqrt(t+x²)−x). In this chart t=2(1−u)v+u²v².
```
G(u)=2/sqrtπ ∫₀∞ e^-t dv
Q(u)=2/sqrtπ ∫₀∞ e^-t t² dv
M0 = sqrt(πX/2) * u * G(u)
M1 = sqrt(πX/2) * u * [G(u)+Q(u)/(2X)].
```
G,Q smooth finite on u∈[0,1]. Fit independent polynomial coefficients in Chebyshev basis T_k(2u−1), then combine offline p_X=p_G+p_Q/(2X), fixed X, one polynomial evaluation (same number of terms as leading-only), reciprocal and multiplication per species. No extra texture storage, but two polynomial evals vs cheap existing one pow; native compiler and texture cache determine cost. Dynamic camera altitude (upward ray only) could update uniform coefficients as r/H changes, density factor separately; no implementation or validation. Downward and arbitrary profile/general 2D LUT remain prior solution.

Analytic optional polynomial envelope: G≥(1−e^-2)/sqrtπ by integrate v∈[0,1], where t≤2v. G'' absolute ≤200 using derivative polynomial and exp(-v) on u≤.5 or exp(-v²/4) on u≥.5. Q'' derivative chain has corresponding conservative moment bound395131.31; see original witness. Chebyshev p'' bounded by sum |c_k|*4 k²(k²−1)/3. Max error at exact nodes plus second-derivative interpolation remainder (G''+Q''/(2X)+p_X'')/(8 grid²) bounds exact-real between nodes. Numerical node quadrature/coefficients, runtime F32 and hardware rounding are not outward-certified; reported conditional grid envelope is not unconditional GPU certificate. Use independent high-precision/directed validation before relying on formal tolerances.

## Results (cloud CPU/V8 only)

Run `node witness.js` (may take a minute). Original adaptive Simpson direct path and altitude-coordinate integration (finite altitude t≤40; tail bounded by monotone altitude Jacobian *e^-40 for these upward rays). First attempted whole-interval adaptive quadrature for Q incorrectly missed positive interior bump (detected by two-tolerance and independent-coordinate comparisons); final source splits v intervals at 0,.5,1,2,4,8,16,24,32,40 and recomputes. Segmented two-tolerance Q difference ≤1.48e−12; for v≥40, t≥2v−1 and t≤v²+2v give tiny tail bound. Reference agreement between altitude/direct path max2.30e−8 over X2–100000, and ≤1.06e−9 at Earth-like values. No observed analytic bound violations with stated finite numerical slack; independent exact-real proof above, not formally directed quadrature.

8 X values ×514 μ each (uniform and horizon-clustered) = 4112 corrected-column checks. Strong classical leading M0 comparator, exact M1, degree6/8/10/12/16 precombined polynomial F32 proxy and independent strict separate-round check.

| Earth-like species | native shared mass worst rel error | classical M0 worst observed rel | exact M1 worst observed rel | analytic M1 rel bound | degree10 F32 corrected worst | degree12 F32 corrected worst |
|---|---:|---:|---:|---:|---:|---:|
| H8.4km R6371km |7.127%|.0013133|3.054e-7|8.692e-7|8.447e-7|4.446e-7|
| H1.25km R6371km |59.199%|.00019609|6.774e-9|1.925e-8|5.340e-7|2.514e-7|

R/H50 worst exact M1 6.84e-5 (bound2e-4) and R/H2 worst .02524 (bound.125), use tolerance rejection for thick atmospheres. F32 polynomial precision dominates very large X. Degree8 may suffice where 1e-5 optical column error acceptable; degree10–12 for tighter optional objective. Fit at Chebyshev nodes, independent4097 grid checks and held-out2048 u; strictly separate-rounded and grouped-round proxies agree closely, no actual GPU claims. Exact-real corrected column can improve numerical error greatly but prior default optical saturation means this does not by itself imply noticeable sky improvement.

## Disposition

Narrow no-texture candidate only if a project wants more physically meaningful separate species upward optical columns (e.g. specialized aerosol-aware clear horizon) at fixed/slow-changing medium; compare direct established Chapman approximation, previous direct RGB32 and log-species 2D LUT and existing artistic native path. The prior 2D LUT handles more complete ray geometry and may be faster. Test actual sky view, valid rays and finite coefficients, zenith/horizon, arbitrary altitude and unsupported downward fallback, linear/HDR source shader behavior, sky/reflection cache, total GPU timestamps, real scenes and visual objective. Do not alter native physical sky, ambient lighting, solar disk/soft shadows, HG behavior or artistic defaults automatically. HOLD absent actual need/profile. No universal frame gain or photorealism claim.
