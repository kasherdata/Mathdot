# Positive optical variance and analytic subpixel energy for luminous particles

Standalone research only, no engine sources modified. Source baseline 80acbce3de5f80060be41e9946275293a84d410a. Existing Mathdot conventional mix/add blending in doc/classes/BaseMaterial3D.xml:139,669–672. Cloud Claude board checked; this is authored smoke-free particle emission, not atmospheric fog, clouds, water or reflections. No actual GPU timing or engine picture claim.

Public primary context: [Nguyen, Fedkiw, Jensen, Physically Based Modeling and Animation of Fire](https://graphics.stanford.edu/papers/fire-sg02/); [Volumetrically Consistent 3D Gaussian Rasterization](https://arxiv.org/abs/2412.03378); [Does 3D Gaussian Splatting Need Accurate Volumetric Rendering?](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70032). No third-party code copied. Established volume integration/analytic Gaussian techniques are the foundation, not claimed novel; the specific positive source-variance certificate and hybrid use below are an independently derived candidate.

## A. Positive optical depth source variance
For a ray with authored diagonal-covariance Gaussian particles, extinction κ_i(z)>=0 and constant per-particle RGB source S_i>=0, define total κ=Σκ_i, cumulative K(z)=∫κ and terminal optical depth τ. This is emission-absorption, with emissivity j_i=κ_i*S_i; no volume scattering, phase function, temperature simulation, multiple bounces or arbitrary negative/mismatched emissivities. A known opaque depth clips the ray segment. Pure additive magic with negligible extinction is a separate exact linear case; this model matters only when luminous particles also absorb.

Analytically restrict a 3D Gaussian to a ray: precision Q, displacement w=o-c, ray d. A=d^TQd, B=d^TQw, C=w^TQw. Along ray the Gaussian has mean -B/A, standard deviation 1/sqrt(A), and projected amplitude proportional to exp[-(C-B²/A)/2]. The integral τ_i over a finite depth slab is a Gaussian CDF difference, not a point sample. Exact total T=exp(-τ). Center-sorted sprites using per-particle exact integrated opacity 1-exp(-τ_i) are a strong cheap control, but wrong when different source colors overlap.

For any slab τ>0, select random depth z with density κ(z)/τ. Then U=K(z) is uniform on [0,τ]. Conditional source S(z)=Σκ_i(z)S_i/κ(z), and mean Sbar=Στ_i S_i/τ. True emission C=τ E[S(z)exp(-U)]. Homogeneous approximation C0=Sbar*(1-exp(-τ)); its error is τ Cov(S(z),exp(-U)). By Cauchy–Schwarz and total variance, for each channel
|C-C0| <= τ sqrt(Vsrc Vexp),
where Vsrc=Σ_i τ_i/τ (S_i-Sbar)² (upper bound for Var S(z)); Vexp=(1-exp(-2τ))/(2τ)-[(1-exp(-τ))/τ]².
For small τ, avoid cancellation using universal Var(exp(-U)) <= Var U = τ²/12 because exp(-u) is 1-Lipschitz on u>=0. This is exact for constant source, independent of overlap, positive, linear work in particle count, no 3 channel sorts needed. Use weighted Welford variance for numeric stability. The formula is an ideal-real arithmetic certificate, not an outward interval implementation.

Stronger arbitrary-order bound: in optical coordinates, every infinitesimal source segment has decreasing positive weight exp(-U). For channel maximum, arrange source values highest first; minimum reverse. This rearrangement argument includes fractional interleaving because each particle owns mass τ_i, and the extremal ordering is achieved by contiguous groups sorted by source. Exact min/max emission from those ordered groups is a tight bound given only mass and color, though it may be looser than knowing actual Gaussian overlap. It costs three sorts. Covariance and rearrangement bounds are separate valid comparators.

Adaptive solver selects slab with largest accumulated channel bound, splits it in depth, calculates each child mass analytically (one CDF interval per parent active particle; sibling by difference), reapplies mixture and bound. All slabs have exact prefix attenuation in ideal arithmetic; add their emission bounds using positive T_prefix. Incrementally replace a parent contribution by two child contributions. Budget cap returns an explicit unresolved error interval, not a silently certified pixel. Actual CDF, sort, memory, lane divergence and queue costs matter. Current max-bound slab selection scans the slab list; GPU would need bounded work scheduling/no arbitrary heap assumption.

## B. Original moving particle experiments
Five original cohorts: homogeneous warm source; mixed hot fire with bright narrow sparks; densely overlapping colored hot particles; near/far source stratification; multicolor magical emission. 48–72 authored axis-aligned 3D Gaussian particles, two moving poses, 12×10 rays per pose/cohort; camera direction changes, opaque foreground clips selected rays. Thermal RGB uses three wavelength samples of Planck's law normalized to authored intensity (not calibrated colorimetric spectral integration). Reference uses high-cap rearrangement interval (128 slabs, .0005 target, not always reached), independent 512-step midpoint density quadrature on 40 selected rays, combined exact optical depth. No interval conflicts on those 40 at numerical 1e-4 tolerance; max reference estimate difference .000348. 20/1200 reference pixels exceed .005 bound and are omitted only from qualified RMS, not from logs or cost. Largest unresolved reference bound .0293. Initial excessive workload lost hosted ephemeral output; only this smaller complete reproducible experiment is retained.

|Method|Qualified max-channel RMS (1180 rays)|Mean depth CDF mass calls|Mean additional covariance/source visits|Accepted of 1200|
|---|---:|---:|---:|---:|
|Center-sorted true-alpha sprite|.04840|initial mass only|—|not certified|
|Additive true-alpha sprites|.84967|initial mass only|—|not certified|
|Single weighted mixture|.11562|initial mass only|—|not certified|
|Fixed8 analytically preintegrated slabs|.01784|210.45|also visits every slab|not certified|
|Fixed16|.00598|420.91|also visits every slab|not certified|
|Fixed32|.00144|841.81|also visits every slab|not certified|
|Adaptive covariance .02, cap64|.00203|222.19|467.40|1185|
|Adaptive sorted bound .02, cap64|.00345|172.40|368.28 +4294 sort comparisons|1196|
|Adaptive covariance .005, cap96|.000388|641.04|1303.73|1138|

Initial per-ray mass projection averages 26.31 active particles and is common. Fixed slicing charges a CDF interval per particle per cell; adaptive charges one split mass interval per parent particle and derives sibling by subtraction. Fixed moment/source arithmetic also applies; "additional visits" not separately instrumented for fixed controls. These are work proxies, not matched GPU timings. All adaptive candidate intervals had zero observed conflicts against the bounded reference. Single homogeneous-source cohort is exactly one mixture slab and center-sorted sprites also exact (within Float64); no reason expensive method should replace that. High-density cases need cap/fallback; sorted source bounds give stronger certification but higher cost. Ordinary sprites much cheaper when error acceptable. Temporal RMS against reference change is retained in logs, not a frame-interpolation claim.

All Gaussian calculations use approximate erf/erfc (documented numerical rational approximation, not exact arbitrary precision) and Float64; tiny particle tails below per-ray threshold omitted identically by all comparators. Logged local omitted emission+extinction proxy max2.1e-7 is NOT a full error enclosure for attenuation of other high-radiance sources. A rigorous dropped-mass bound could use global source/background max times omitted optical depth plus directly omitted emission. Require outward numerical margins, representable coefficients, robust ray conditioning, and explicit unknown-geometry fallback before production use. Comparison.svg is a tiny synthetic CPU visual, not native output.

## C. Tiny isolated/overlapping sparks: analytic pixel footprint energy
When a projected optical depth is an authored separable 2D Gaussian τ(x,y)=a exp(-((x-μx)²/sx²+(y-μy)²/sy²)/2), constant source S, no in-footprint unknown opaque geometry, exact per-pixel emission is S∫(1-exp(-τ)) dxdy. For one Gaussian use Taylor:
Σ_{k=1}^K (-1)^{k+1} ∫τ^k/k!,
with each power another separable Gaussian of standard deviation s/sqrt(k); rectangular integral is two CDF differences. Taylor integral remainder sign alternates and absolute remainder ≤∫τ^(K+1)/(K+1)! for τ>=0, irrespective of term monotonicity. The test uses K=6, one extra term bound. This is optional high fidelity subpixel integration, not adding nonexistent detail. For several same-source Gaussians, avoid multinomial explosion with first two Taylor terms:
I≈∫τ - (1/2)∫τ², where τ=Στ_i.
Product of two Gaussians is another Gaussian: variance=(1/s1²+1/s2²)^−1, mean precision weighted, amplitude multiplied by exp[-(μ1−μ2)²/(2(s1²+s2²))] per axis. Therefore exact pair integrals, O(N²), third-order remainder ≤τ_max ∫τ²/6 with τ_max≤Σ amplitudes. Works for tiny overlap only; no general color-varying or depth-dependent source claim. Reject high optical depth, rotated covariance without appropriate bivariate integral, partial opaque boundaries, pixel-varying color or unsupported geometry, use proper sampling.

384 original sampled footprints with moving centers, subpixel widths .018–.148, variable HDR source and positions including edge crossing. Independent 256×256 midpoint grid, 128×128 resolution check; one thick-particle apparent violation at 1e-4 tolerance independently rechecked at 4096×4096, confirming inside analytical Taylor bound (value .45682508264, bound .00001250027, refined reference .45683686139). Other comparisons remain numerical, not exact real-arithmetic proof.
|Cohort|Accepted error bound ≤.005|Analytic qualified RMS|8×8 reference RMS all|
|---|---:|---:|---:|
|One thin|96/96|.00000585|.02188|
|One thicker|89/96|.000759|.08218|
|Two overlapping thin|96/96|.000698|.01647|
|Five thick|1/96|not representative|.12290|
One thin uses 6 Gaussian area terms + guard, two thin uses 2 masses+4 ordered pair products + guard, no 64 point-sampled opacity evaluations. CDF costs and actual GPU filtering could outweigh gains; strong exact box-integrated Gaussian and EWA alternatives should also be profiled. Pure additive emission is already linear and requires only one integrated Gaussian per particle. No claim that all particles need the nonlinear approximation.

## Decision
Research GO optional high-quality authored emitting effects with known particle optical sources, same-ray geometry and opacity, especially small spark filtering. Engine default HOLD. No smoke/cloud shading, scattering, GI, glow/post process, temporal history, panorama or arbitrary geometry inference. Need actual GPU performance, numerical enclosure and scene integration. Run each .mjs using Node 20+ without dependencies; JSON captures exact emitted metrics except large image arrays regenerated by the main script.
