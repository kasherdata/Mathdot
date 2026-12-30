# Google PSD source transfer: exact packed L2 lightmap capture positivity certificate

**Research-only; optional offline validator, HOLD complex window optimizer as default.** Native signed SH coefficients intentionally represent directional variation. This study concerns nonnegative physical diffuse irradiance evaluations on the sphere, not coefficient-wise sign, arbitrary signed artistic signals, L1 directional lightmap, or environment/SSR/GI code. No engine/PC/GPU/default changes, no measured performance or visual output claim.

## Actual public proof bodies and primary rendering references

Google DeepMind formal-papers-2025 pin 2b76adaaed316373e74e4d8467083fc1f8d8b6c7, arXiv:2507.09165v2 [Factorization-free Orthogonal Projection onto the Positive Semidefinite Cone with Composite Polynomial Filtering](https://arxiv.org/abs/2507.09165), Shucheng Kang, Haoyu Han, Antoine Groudiev, Heng Yang. README blob 99117f0863a86d4ee4e02bc2bfd3aafc6afd9f40 documents corrected sign of minimum-eigenvalue KKT residual: negative signed feasibility residual would disappear under max of nonnegative terms. Actual selected source bodies under `arxiv/2507.09165/Papers/arxiv_2507_09165/`:
* `SpectralProjection.lean` 2a4e0ebcfeac352567ecf93bc9c71db3d597e55e L133–183, compatibility with PSD metric projection, `psdConeProj_argmin` and uniqueness (Higham Frobenius projection). This motivated testing a positive-cone certificate rather than clamping directional coefficients. Direct spectral projection of an arbitrary 3x3/4x4 SH matrix does not preserve mean or shared color bands, nor minimize sphere irradiance error; we do not use that algorithm.
* `AdmmKkt.lean` 1c5a934a9877ae11f1d3e769e2fd90e330ed636c L677–707 actual corrected `kktResidual_eq_zero_iff_isSdpKkt` proof body; separately reviewed `ResidualBounds.lean` 3160d5ac00d6bd536cd909fb0f5c4c856a6dab13 declarations, no additional full-body coverage claim. Keep feasibility explicitly nonnegative; no trusting numerical residual sign or solver status alone.
No explicit sorry/admit/axiom/unsafe token seen in these selected texts; publisher's standard-axiom claims not independently audited, imports and Lean not executed. One additional actual source body in lane, 827/11003 P2 pending owner consolidation.

Primary existing strong baseline: Peter-Pike Sloan, [Deringing Spherical Harmonics](https://research.activision.com/publications/2020-03/deringing-spherical-harmonics), SIGGRAPH Asia Technical Briefs 2017, [author PDF](https://www.ppsloan.org/publications/shdering.pdf). Sections2.3–2.4 analyze quadratic SH minimum conservatively and use a tabulated window search, shared RGB band scaling; this is known work, do not claim deringing novelty. We test the published 7-point table path with *our tighter modeled sphere minimum* (favors baseline), both plausible interpretations of table vs stated sinc^4 power, choose smaller valid coefficient loss. It is a stronger independently written Sloan-style path comparator, not their exact code benchmark. Ramamoorthi/Hanrahan [An Efficient Representation for Irradiance Environment Maps](https://aperture.stanford.edu/papers/envmap/) and [relationship between radiance and irradiance](https://doi.org/10.1364/JOSAA.18.002448) explain low-band diffuse convolution and approximation/ringing limitations.

## Actual Mathdot source/conventions

Pinned current Mathdot 80acbce3de5f80060be41e9946275293a84d410a:
* `modules/lightmapper_rd/lm_compute.glsl` 7a0aeb4b618d3edcd95d1a4c40addad460751a57 L1149–1184 accumulates sampled incident RGB radiance with nine real-SH basis values (.282095, .488603, 1.092548, .315392, .546274) and multiplies by 4/ray_count. Negative directional coefficients are valid; finite nonnegative incident RGB is target physical scope.
* `servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl` d001bd4c55423da97066524ae892c890f3f6e7e7 L1841–1865 evaluates lightmap capture using world normal and convolved constants C=(.886227,1.023327,.858086,.247708,.429043), adds to ambient with IBL exposure. No local clamp in this expression; final material/exposure/display may behave differently. Do not infer actual negative screen pixel from polynomial. L1867 onward separate L1 lightmap explicitly excluded.
* `.../forward_clustered/render_forward_clustered.h` 46e3051bf1e6a6e8e08f766058b388fb4d0fc15f L283 float[36] capture; `.../render_forward_clustered.cpp` c81df527047daf392f6e786eddb7ea2c8e8ea76e L1153–1166 copies nine Colors to buffer; shader `.../scene_forward_clustered_inc.glsl` cddc87a8cf54b62a63d12856ae9c5a860f07aae6 L263–270 vec4 sh[9].
* `scene/3d/lightmap_gi.cpp` 7a4f4e4427e91fe84bb7bda37b6b2044e75281bb L1571–1592 collects baked probe SH; `servers/rendering/renderer_rd/storage_rd/light_storage.cpp` c03644f24ff3d729179e580ac640a9be3b9fbe69 L2253–2271 interpolates probe weights clamped nonnegative (not necessarily normalized); `servers/rendering/renderer_scene_cull.cpp` 1b887997a6b6b551646fddcb1a6a5cb214ab8dbc L2093–2175 rotates via orthonormalized lightmap basis, nonnegative blend/interior replacement, L3252 temporal lerp. In exact arithmetic nonnegative linear sums and exact sphere rotations preserve nonnegative functions. Actual finite rotation/weights/temporal update and packed normal precision require independent validation; our bake-level certificate is not automatic downstream proof.

## Exact represented-polynomial certificate

For one color channel with SH coefficients s[0..8] and unit world normal n=(x,y,z), source evaluates
```
f(n)=c+b·n+nᵀ A n
c=C0*s0
b=C1*(s3,s1,s2)
u=C3*s6, v=C4*s8
A diagonals=(v−u,−u−v,2u)
Axy=C2*s4/2, Ayz=C2*s5/2, Axz=C2*s7/2
```
A symmetric tracefree. Same source polynomial within 1.78e-15 max relative to c in F64 witness. For nonunit normal w=ρn, source includes extra u(ρ²−1) vs tracefree quadratic representation because literal uses (3z²−1). Ignore neither this nor the linear scaling.

Trust-region sphere minimum: in eigenbasis A=V diag(d)Vᵀ, g=Vᵀ b/2. Global optimum `n*=−V diag(d−λ)^−1 g` for λ<d_min where Σ(g_i/(d_i−λ))²=1; hard case λ=d_min when minimum eigenspace component vanishes and other components fit in unit ball, fill remaining norm in minimum eigenspace. Direct b=0 and A=0 special cases, bisection secular equation, near-hard finite residual matters. For any λ with A−λI PSD, completing-square dual lower bound c+λ−(1/4)bᵀ(A−λI)^−1b (inverse only where positive definite). Alternatively for unit witness n*, residual r=2(A−λI)n*+b and any other unit n, f(n)≥f(n*)−2||r|| if A−λI PSD. Jacobi eigensolve and Gershgorin bound in rotated basis generate provisional λ and residual lower bound (F64 approximation, not certificate by themselves).

For a proposed λ, unit-sphere positivity follows from exact symmetric 4x4 PSD witness
```
M = [[A−λI, b/2], [bᵀ/2, c+λ]]
f(n)=[n;1]ᵀM[n;1] when ||n||=1.
```
Positive-semidefinite iff all principal minors nonnegative. We independently compute exact dyadic BigInt products/sums of **represented FP32** source literals and packed FP32 coefficients, and exact represented F64 λ, scale all entries to common power-of-two exponent, compute all 15 principal minors by exact integer determinants. This is a sufficient exact proof for that represented real polynomial, no eigenvalue rounding claim. Trust-region dual gives appropriate λ in exact arithmetic, but finite witness selection, exact zero margin/hard cases or unrepresentable λ can refuse even when function is actually nonnegative. Refusal means not certified, not proof of negativity. A negative primal directional value is a separate witness. Keep existing data or trusted fallback when refused; no automatic clipping of signed coefficients.

Robust nonunit margin: for ||w||=ρ and |ρ−1|≤δ, difference from unit f bounded by
```
δ||b|| + (2δ+δ²)(||A||op + |u|)
```
Use exact conservative δ||b||₁+(2δ+δ²)(sum_ij |Aij|+|u|). Subtract this exact dyadic amount from bottom-right c+λ before checking PSD, using represented δ=1.000001e-6 (>1e-6). Certifies mathematical source literal including its (3z²−1) behavior for length error≤δ; does not cover arbitrary invalid/nonfinite normal or actual floating-point arithmetic. CPU/GPU rotation and normalization, exponent and FMA/half precision still separate.

## Optional band fit and strong comparator

Preserve c/DC and use same attenuation α1,α2∈[0,1] for all RGB channels (no independent hue scaling). Minimize mean squared coefficient-window difference:
W1(1−α1)²+W2(1−α2)² with W1=ΣRGB ||b||²/3, W2=ΣRGB 2 tr(A²)/15 (tracefree sphere integration). For each color and each unit normal require c+α1 b·n+α2 nᵀAn≥finite margin, including length δ bound (linear in αs). Start square, or triangle α2≤α1 for ordinary monotone low-pass. Query global min, add offending linear halfspace, clip polygon and project (1,1) in weighted 2D metric, repeat. Exact-real convex feasible intersection; finite iterations/provisional oracle need final PSD verification, not claim exact optimizer if cap/refused. Uniform shrink toward DC using min lower bound is cheap one-parameter comparator. Sloan table path as above. Compare raw signed evaluation, direction clamp max(0,f) (adds energy), and sampled direction clamp with per-channel or shared energy normalization (strong shape reference but nonlinear, additional metadata needed, not same L2 representation or interpolation semantics).

Simple universal kernel alternative: nonnegative incident directional radiance means SH irradiance sum of directional truncated cosine kernels k(t)=1/4+α1*t/2+α2*(5/32)(3t²−1), t=n·ω. For interior minimum constraint α1² ≤15α2/8−75α2²/64. Fixed α1=.85787, α2=.90936 give ideal min6.436e-6; rounded source literal product differences bound1.293e-6 for a single directional kernel via |n_i ω_i| and monomial maxima, exact-real safety remains >5.143e-6 before coefficient accumulation/packing. This is a cheap conservative physical nonnegative mixture window with no optimization, but attenuates even already-positive diffuse probes and α2>α1 is not usual monotone low-pass. Exact packed validator still necessary. Use only finite nonnegative-radiance input, not signed art. Cheap Gershgorin/||b|| positivity screening can miss many safe probes; exact oracle optional offline.

## Results

`node witness.js` runs two original models (initial unit-margin vs length-robust exact PSD). 84 synthetic nonnegative RGB directional light environments, 7 families (delta, opposed, two, many, ambient, HDR, zonal) ×12, 2048 independent Fibonacci directions each and exact true RGB clamped cosine sum. Common absolute source normalization is arbitrary (shape comparison); same source basis/literals used. No actual scene images. In robust run 9626 sphere-minimum calls (963 hard-case branch calls), four analytic hard/linear examples agree within F64 rounding, 100 arbitrary quadratic dense+multi-start tangent comparisons no lower bound violation against independent approximate minima (max primal gap1.861e-5, numerical local reference not proof). 668 cutting-plane constraints over fitted variants, zero final cap fallback in robust run. 103 raw packed channel negative primal witnesses; exact PSD rejects these λ candidates. No corrected sampled or modeled lower bound negative violations.

**Exact verification**: 1008 packed corrected channels (uniform/Sloan/free/monotone), all 1008 pass all 15 exact dyadic PSD minors for sphere and robust |ρ−1|≤δ. Additionally 252 fixed universal packed channels all pass both. Actual shader evaluation of those packed values separate F32 proxy at min directions: initial simple 1e-6 c margin unit 0/1008 negative, perturb ±1e-6 gives189 negatives (max normalized −6.56e-7), showing unit-only insufficient. Robust exact dyadic margin + corrected scale: unit0/1008, ±1e-6 zero negatives, sampled minimum normalized 5.06e-6; deliberately out-of-scope ±1e-4 length perturb still308 negatives, min −.0001546. No GPU rounding proof, preserve correct actual normal assumptions and fallback.

**Visual/energy model**: 36 ringing environments (delta/two/HDR). Mean normalized squared RGB error vs true directional diffuse, denominator Σ over sampled channels c²:
| method | MSE |
|---|---:|
| raw signed | .0151376 |
| direction clamp | .0129534 |
| sampled per-channel energy normalized clamp | .0141580 |
| sampled shared energy normalized clamp | .0141401 |
| uniform shared shrink | .0366828 |
| Sloan exact-oracle table path | .0434656 |
| free two-band fit | .0359303 |
| monotone two-band fit | .0366828 |

Free shared fit better than Sloan 36/36 (17.34% MSE reduction averaged ringing families), never worse all84, but only 2.05% MSE reduction vs uniform. It prefers retaining greater quadratic scale than linear (nonmonotone low-pass), not necessarily desirable positive-ring aesthetic. Monotone fit effectively uniform. Raw negative direction evaluations42,618 in sampled ringing families, clamp removes them with mean energy inflation (delta mean +.003707 on model channel average, HDR +.115075); DC-preserving windows preserve raw mean in ideal sphere, at cost of directionality and much higher pointwise fitted error than clamping. Normalized clamp is a useful shape-quality reference, not a reusable linear coefficient operation; per-channel normalization changes hue, shared doesn't preserve each channel DC. 48 nonringing scenes remain unchanged by exact adaptive correction. Universal fixed window oversmooths already-safe probes: many-light family squared error .003516 vs original .000993; cheap bound detects only21/48 positive scenes, false refusals may unnecessarily filter. Full details per family in JSON.

## Disposition / handoff

* Most useful new thing is **offline exact represented L2 sphere/near-unit positivity validator** for legitimately nonnegative diffuse captures, with explicit refusal and separate actual shader precision checks. Actual native pipeline may already deliberately use signed harmonics or final clamp; inspect project scenes and semantics before changing anything. A negative coefficient is not a fault. Negative polynomial from truncated projection is known approximation trade-off, not automatically a defect.
* If visible negative-light artifacts or reliable physically nonnegative L2 coefficients needed, start simple uniform shared shrink or Sloan style with actual capture bake values, compare to retained raw and direction-clamped reference, photographic/irradiance ground truth, mean energy and hue, color transitions, moving normals/probes. Use exact PSD on final packed values and after native rotation/interpolation as needed, robust norm-error margin only within chosen bound. For nonnegative weights and exact orthogonal rotation, mathematical positivity preserved; actual numerical mixing/inverse-view/normal maps and known shader precision must be validated. Larger normal-length errors refuse or require different authorized policy.
* HOLD complex two-band optimizer/default: small gain over simple uniform, more CPU solve work, prefers nonmonotone scales and may harm directional character. Fixed universal mode also blurs many already valid probes, no universal benefit. If actual clamp shape superior but mean preservation desired, investigate separately normalized clamp and shader/storage/runtime costs, blend semantics; don't conflate with L2 coefficient solution. No PC/native work or deployment.
