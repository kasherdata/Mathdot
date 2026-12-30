# Guarded no-fit spherical-pivot GGX cap visibility (white-environment specialist)

**HOLD runtime integration; promising optional polished frontal material, not general indirect lighting.** CPU evidence only at `80acbce3de5f80060be41e9946275293a84d410a`. No engine/main/board/ledger/PC changes. The established cap-preserving spherical pivot transform gives an exact, very compact *NDF-only* reflection distribution overlap, which can closely approximate actual GGX cap occlusion for polished, near-normal view. We derive its explicit no-fit parameter, robust AO/chord evaluation, and conservative continuous parameter-region error guards. Not a new BRDF nor a claim of a novel general spherical transform.

![Visibility curve across cap edge at three roughnesses. No-fit pivot matches actual GGX close to normal view for glossy surfaces, broad roughness fails.](curves.svg)

## Native source and independent literature
- Actual `servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl` blob d001bd4c55423da97066524ae892c890f3f6e7e7 lines 2265–2296 under BENT_NORMAL_MAP_USED computes visibility cap cos_v=sqrt(1−ao), specular cap cos_s=exp(−ln10*max(roughness,.01)^2), separation from bent vector/reflected direction; classifies with three acos, then smoothstep approximation to uniform cap overlap and multiplies indirect specular. 2297–2306 no-bent heuristic remains untouched. 1722–1758 indirect reflection direction and environment LOD, 2379–2392 split-sum/environment BRDF energy correction. Scope white/uniform incoming radiance, scalar single-scattering isotropic GGX only with the **same assumed visibility cap**; not whole native IBL, actual bent AO inference, anisotropy or multi-scattering. Source `scene_forward_lights_inc.glsl` blob 2449897c99e8b445f24aef0a15e0639c1e0cc0d0 19–29,56–59,271–294 uses perceptual roughness squared alpha, GGX D, Hammon approximate visibility, Schlick F; compare actual directional kernel shape with Hammon and height-correlated Smith (strong physically based reference). Neither is claimed full native split-sum IBL.
- Prior Mathdot `review/bent-normal-spherical-lens` and `review/bent-normal-cosine-lens-gpu` head 10cdc23a… improve **uniform** cone geometry. This study targets the physically weighted GGX directional distribution; exact uniform overlap is a strong separate comparator.
- [Jimenez et al. 2016 GTSO (primary)](https://research.activision.com/publications/archives/atvi-tr-16-01practical-realtime-strategies-for-accurate-indirect-occlusion) uses cap-approximated visibility and full BRDF integration in a 4D LUT, reference is white probe. [Call of Duty material advances 2018](https://www.activision.com/cdn/research/siggraph_2018_opt.pdf) describes cap-culling GGX integration. Exact full quadrature under same cap/white input is our strong oracle instead of reproducing their optimized LUT. [Filament BRDF](https://google.github.io/filament/Filament.html), [glTF metallic roughness](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) established physically based models; no claims about production integration.
- Crucial existing primary precedent found during investigation: [Dupuy, Heitz and Belcour 2017, *A Spherical Cap Preserving Parameterization for Spherical Distributions*](https://onrendering.com/data/papers/pivot/pivot.pdf) derives general pivot transform and fits full GGX across roughness and view angle, also handles hemispherical clipping. [Kato and McCullagh spherical Cauchy distribution](https://arxiv.org/abs/1510.07679) is the directional-statistics family related to our derivation. **The general transform and sphere integration are established.** Our narrower contribution is no-fit GGX NDF parameter derivation, stable direct AO/chord expression, explicit rigorous-in-real-arithmetic conditional approximation bounds, and native-target comparative evidence. Full published fitted-pivot/GTSO methods are preferable for broad material/view coverage. No production implementation copied.

## Exact normalized NDF-only distribution and cap integral
Let R be unit reflected view direction, q=L·R, t=1−q, a=GGX alpha=r² with perceptual roughness r>0. At normal incidence (R=N=V), half-vector cos²=(1+q)/2. The GGX NDF mapped into reflected-direction sphere is
```
D(q) = a²/[π (a²+(1−a²)t/2)^2].
P(q) = D(q)/4 = a²/[π (A−Bq)^2], A=1+a², B=1−a².
u=t/(2a²+(1−a²)t), 0≤u≤1 on full sphere,
t=2a²u/[1−(1−a²)u], D dt/du = 2/π.
```
Because dΩ=dq dφ, uniform u and azimuth produce P, normalized over full sphere. This is an NDF-only probability (not actual Cook-Torrance throughput); q<0 below physical surface deliberately included in P, actual BRDF gives zero there.

Set β=B/A. Spherical Möbius/aberration transform q'=(q−β)/(1−βq), azimuth unchanged, tangent vector L'_perp=sqrt(1−β²)L_perp/(1−βq). Jacobian dq'/dq=(1−β²)/(1−βq)^2; since 1−β²=4a²/A², this is 4π P. Thus probability of arbitrary visibility cap under P equals its transformed cap's ordinary spherical area divided by 4π.

Cap center C has cosine c=C·R and aperture cos_v=v, condition c q + sqrt(1−c²)L_perp,x≥v. Substitute inverse q=(q'+β)/(1+β q'), L_perp=sqrt(1−β²)L'_perp/(1+βq'): transformed cap plane has RHS h=A v−B c, normal components z=A c−B v, x=2a sqrt(1−c²). Norm W=hypot(z,x). Exact probability `0.5*(1−h/W)`. No integration, acos or table. With a=1 distribution uniform, returns ordinary cap fraction. For a→0 away from boundary it becomes delta reflection visibility; exact a=0 excluded; use separate mirror policy rather than assume continuous boundary.

### Stable direct cosine and vector forms
Cancellation if A and B both rounded to 1: split z=(c−v)+a²(c+v), h=(v−c)+a²(c+v). Identity W²−h²=4a²(1−v²). Small tail rationalization (works either sign):
```
u_tail=2a²(1−v²)/[W*(W+abs(h))]
Pcap = h>=0 ? u_tail : 1-u_tail
```
At exact v=1 cap zero, v=−1 full, finite a>0. F32 direct cosine eval is accurate on represented inputs but c and v round severely near1. **Current native AO available directly**, v=sqrt(1−ao); retain 1−v as h_v=ao/(1+v), and 1−v²=ao. For normalized C and R, instead of dot rounded near1:
```
h_d = .5 ||C-R||²; h_plus=.5 ||C+R||²
c = h_d<=1 ? 1-h_d : h_plus-1
delta = h_v-h_d
z=delta+a²(c+v); h=-delta+a²(c+v)
x=2a sqrt(h_d*h_plus); W=hypot(z,x)
tail=2a² ao/[W*(W+abs(h))]
```
Clamp only actual inputs to valid normalized AO/finite direction conventions; account for tiny FP32 normalization errors and unknown quantized asset normals. Normalization tests below use independent F32/F64 models, not actual shader half types. R may be reflected shading normal differing from pre-normal-map normal; preserve native semantics. User-supplied map texture precision may dominate this arithmetic (not tested).

## Actual normalized physical visibility and domain
With incoming uniform radiance and isotropic reflection lobe, unoccluded and cap-masked integrals, normalize ratio to [0,1]. Actual one-bounce kernel K(L)=D(H)V(N·L,N·V,a)F(V·H)max(N·L,0). Smith correlated V=.5/[N·L sqrt(a²+(1−a²)(N·V)²)+N·V sqrt(a²+(1−a²)(N·L)²)], or native Hammon approximate V=.5/[2NL NV+a(NL+NV−2NL NV)]. F0∈[.04,1] per tested conventional Schlick; colored generalized F82, low F0, anisotropy, clearcoat and multiple-scattering excluded. For normal view K=P times factor proportional g(q)=V(q,1)F(q)q for q≥0 else zero. Total variation TV(P, normalized K)=.5 E_P |g/E_P g−1| bounds absolute visibility-probability error for **all** caps, not just same test sample. Compute exact 1D integral in u with q=1−t(u), including lower hemisphere tail. 
Measured normal view TV r=.15 ≤.000579, r=.25 ≤.004900, r=.4 ≤.03363, r=.6 ≤.14865, r=1 ~.543. Broad materials reject no-fit approach. Truncated full-sphere NDF P conditioned on physical hemisphere removes tail and may help: P(hemisphere)=1/(1+a²) at normal view, cap wholly above N horizon (d+rv≤π/2) probability multiply by (1+a²) for that particular model; general cap needs P(C∩hemi) computed by intersecting transformed caps, as known pivot paper. Fitted 1D radial alpha oracle below shows broader quality requires more than no-fit. Do not claim full BRDF is exact.

### Conservative oblique/roughness rectangle guard
Full view dependence breaks axial symmetry. Derive oblique angular envelope for true K relative to P about reflection R. View tilt θ≥0, δ=acos(q) around R, w=tan(δ/2). Original normal frame, unnormalized H divided by (1+q):
```
H_x=cosθ*w*cosφ + sinθ*w²
H_y=w sinφ
H_z=cosθ+sinθ*w*cosφ.
```
For q where actual NL>0, q≥−sinθ and w≤sqrt((1+sinθ)/(1−sinθ)). With θ sufficiently small so cθ−sθ w>0, actual half slope r_h/w lies between Rlo=(cθ−sθ w)/(cθ+sθ w) and Rhi=(1+sθ w)/(cθ−sθ w). Derive lower/upper by triangle inequality for horizontal vector; denominator bounded by ±. For 0<a≤1, D in slope space is proportional ((1+r_h²)/(a²+r_h²))², with derivative of log D wrt log slope in [−4,0]. Therefore D_actual/D_radial lies in [Rhi^(−4),Rlo^(−4)] (when w=0 use limit). 
NL lies [max(0,cθ q−sθ sinδ), min(1,cθ q+sθ sinδ)]. For rectangle θ≤θmax,a≤amax, u in [u0,u1], evaluate maximum t=t(u1,amax) since t increasing both u,a, max δ, max w clipped only for physically illuminated L. Thus NLlo=max(0,cos(min(π,δmax+θmax))). For Smith, NL*V≥.5/[1+sqrt(1+amax²(NLlo^(−2)−1))] when NLlo>0, else 0; for Hammon ≥.5/[2+amax(1+1/NLlo−2cosθmax)] with appropriate zero. Both NL*V≤.25/cosθmax. Fresnel normalized by f0 in [1, 1+(1/f0_min−1)(1−sqrt((1+cmin)/2))^5], cmin=max(−sinθmax,cos(min(π,δmax+2θmax))). Multiplying these extrema yields lower and upper g=K/(D_radial f0) on each u bin, for **every** φ and parameter in the rectangle. Does not require interpolation table. 
Normalize via Zl=ΣΔu gl, Zu=ΣΔu gu; true normalization between. Then
```
TV <= .5 Σ Δu max(|gl/Zu−1|, |gu/Zl−1|).
```
These are analytical per-bin envelopes, not Monte Carlo fitted bounds; numerical FP64 evaluation and no interval-rounded transcendental implementation, allow explicit margin. 8192 uniform u bins plus geometric end knots. Small view/roughness fallback is essential. Sample representative joint rectangle ceilings for Smith/Hammon max (F0≥.04), all directions:
- r≤.04, θ≤3°: .004512
- r≤.08, θ≤2°: .004404
- r≤.12, θ≤1°: .003769
- r≤.15, θ≤.5°: .003183
- r≤.20, θ≤.5°: .006396
- r≤.25, θ≤.25°: .008574.
These are absolute probability error bounds in ideal model, not relative tiny-value error nor screen image error. Include input/FP32 evaluation budget, actual encoded AO/bent normal uncertainty, and renderer acceptance. Normal view beyond small guard can use separately fitted pivot or full GTSO. Do not attempt general automatic change across all roughnesses. At extreme gloss / actual normal direction near cap edge, high precision metadata essential; real maps of bent normals could be much noisier than test (decline unverified). 
`oblique.py` also computes tighter pointwise angular envelope D using actual slope extrema and quadrature in u; reference QMC independent angular variation. This confirms expected limitation but is not a proof of lookup interpolation. 

## Alternative positive cap mixture approximates full **normal-view** BRDF
Actual radial density at normal incidence decreases with t (F0≥.04). To see this in q=1−t: d log D/dq≥1−a² (≥.36 for a≤.8), d log(qV)/dq≥a²/2 for Smith and ≥a/2 Hammon (>.32 for a>.8), while |d log F/dq|≤.31223 using F0≥.04 and H·V≥1/sqrt2. Thus actual normalized radial CDF C(t) concave. Piecewise linear through exact CDF knots t_i has nonincreasing slopes s_i, gives positive uniform concentric cap mixture weights w_i=t_i(s_i−s_{i+1}), last slope0; weights sum1. At each cell width h, secant s, endpoint derivatives A≥s≥B, maximum deficit between concave CDF and chord bounded by intersecting endpoint tangents:
```
gap <= h (A-s)(s-B)/(A-B)
```
when A>B, else0. Greedy split at tangent intersection of largest bound builds high-quality positive mixture. Cap visibility fraction of ring is arccos(clipped((cv−c q)/(sqrt(1−c²)*sqrt(1−q²))))/π. Its derivative in q changes sign at most once because derivative of inside ratio proportional q cv−c. For cv≥0 it is monotonic or single maximum, total upward or downward variation individually ≤1. Integration by parts with CDF error in [−gap,0] yields absolute visibility error≤maximum gap (not 2×; upward/downward separately). Model CDF integration numerical uncertainty separately. This gives physically weighted alternative to exact uniform single cap at normal view, but many cap fetches costly. A directly precomputed accurate 3D GTSO-style radial table is stronger practical alternative than 16–32 runtime overlaps. Published 4D full GTSO for non-normal view. 

## Evidence
- `nested.py`: 3,840 normal-view cap queries, 8 roughnesses .04..1, F0 .04/1 and exact Smith/native Hammon. Independent Gaussian split-radial reference (128 vs512 nodes max difference 4.8e−6). Mean absolute error native smoothstep .062503; exact **uniform** capped native-width .072703, both max .841344 in highly glossy edge cases. Not a source correctness defect; uniform geometry target differs from physical weighted lobe. Positive nested caps 2/4/8/16/32 mean .092125/.019994/.004314/.000971/.000228, max .495/.1226/.03029/.007397/.001742; all within per-CDF tangent certificate (2e−6 reference margin), maximum generic bound at32 .00368 for sharp. 2 cap approach can be worse than native, runtime may be expensive.
- `mobius.py`: 6,000 normal-view cap queries, r=.01..1, both G and F0; independent full-sphere NDF cap quadrature agrees analytic transformed probability within 3.61e−7. Normal actual TV envelope tested; zero violations beyond 2e−5 reference tolerance. Example at r=.15 Smith F0 .04 mean .000231 max .000515, at r=.25 mean .001756 max .004152; broad r=.6 mean .0464 max .1276, r=1 mean .1754 max .5376. For ultra gloss reference uncertainty exceeds tiny TV bound; distinction explicit.
- `pivot_fit.py`: normal-view scalar alpha oracle minimizes TV with same full/hemisphere-restricted concentric pivot family, not complete published off-axis fit. At r=.25 actual Smith F0 .04 raw vs fitted full .004157/.004130, truncated raw/fitted .000302/.000291; r=.4 full .02926/.02775, truncated .00552/.00500; r=.6 full .14160/.11093, truncated .04335/.03248; r=1 full .54172/.23231, truncated .19264/.07643. Thus fitted/clipped model stronger for broad cases, still not exact. Published complete GTSO/pivot fits are appropriate baselines.
- `oblique.py`: 64 full Smith oblique QMC reference cases, two scrambled Sobol sizes 131,072/262,144. Sampled angular-envelope failures 0, max numeric residual1.74e−17, TV convergence max1.11e−5. At r=.08/view5° TV .001602, pointwise envelope .009903; at 45°~.1423, 75°~.5038. Cap errors up to .4707 outside domain. `rectangle.py` computes uniform parameter rectangle guard above; `rectangle_holdout.py` 576 random roughness/angle/F0 across six joint rectangles for Smith/Hammon, QMC 32,768 per case, zero observed bound violations. Real numerical certificate needs actual GPU precision, not implied by numerical QMC.
- `cosine_precision.py`: 200k near-tangent/near-axis/direct extreme cos inputs (including cap 0/full), a .0001..1. Stable residual max1.732e−7 F32 vs FP64 on same represented cos; zero nonfinite/out of range. Naive direct A−B cancellation & .5*(1−rhs/W) max~.50 finite, 1,198 nonfinite, 6,265 out of range. Original angle to F32 cos rounding error up to .565, so arithmetic-only result insufficient.
- `chord_precision.py`: 120k full vector/AO samples including tiny AO≈1e−12 and near-axis/grazing angles, stable chord/direct AO method vs original F64 max .00210, mean8.37e−7, P99 1.77e−5, zero >.005. Same represented normalized input max .000323. Dot route on same original inputs max .693, 4,192 >.005. Original vector representation already leads .00211 max before math. Actual engine map packing/normal precision not measured. Tight error-budget may exclude tiny r/cavity values, author-quality strongest.
- `environment_negative.py`: 3 polished/broad roughnesses, bright narrow environment patch on either side of cap edge; near-white normalized scalar ∼.41–.50 but true ratio .0955–.881, max error .453. This is expected split-integral failure, not resolved by exact NDF cap math. Do not use as general environment occlusion or ray-traced ground truth. 
- `visual.py`: same physical reference and native/alternative curves (not real render). 

## Handoff / quality and cost
1. **White/near-uniform test probe only first**; explicitly author same visibility cap and bent normal. Actual Godot AO scalar plus tilted cap may not correspond to real cosine-weighted visible geometry; must compare against traced visibility with actual mesh and map before saying physical accuracy. Existing cap inference and energy compensation unchanged, color F0 conventions correct. 
2. Opt-in polished front-facing author material; test robust AO/chord expression in FP32 (no implicit half truncation) and fallback below roughness precision threshold, high view angle, map uncertainty/broad roughness. Guard moment model only for accepted rectangle and independent numerical error margin. No change no-bent path or default. This mathematical formula uses no acos or texture, a few sqrt/products/reciprocal; replacing current 3-acos approximate cap plausible cost but no GPU timing. Chord route adds dot-normalization work, consider actual available vectors normalized; actual shader scheduling and branches may cost. 
3. Compare strong full weighted GTSO reference, existing exact uniform lens prototype, existing native blend, and full published fitted-pivot if broader domain valuable. Preserve complete IBL color/energy pipeline, do not replace split-sum unconditionally. Actual tests at user GPU frame budget and real ARPG polished armor/jewelry near cavities, static/dynamic sky, bright light correlation, varying F0/metallic, ambient maps, TAA. A continuous-view fade/fallback can prevent abrupt change but interpolation error across path boundary requires test. 
4. No broad material rollout; tiny near-normal guard is intentionally conservative. Quality/cost optional. For general view/lighting, use proper directional full weighted integration or fit rather than assume no-fit approximation, and actual geometry/visibility remains dominant limitation.

Rerun Python NumPy/SciPy/Pillow scripts; logs aggregated, generated graph PNG wrapped in SVG. No native code, user assets or proprietary source in this branch.
