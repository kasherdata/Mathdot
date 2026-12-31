# Projective slope-domain geometric specular antialiasing

**Quality specialist, not a default.** Actual synthetic CPU ray renders show
sharp polished jewelry glints can be preserved without broadening the roughness
or hoping to hit tiny peaks with ordinary samples. A mathematically restricted
same-affine-normal, same-primitive, directional-light path is required.
No engine/source/default/PC/GPU changes or timing claims.

Main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger
184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED_RESULTS
c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM_BOARD
166528b06d233a172ccf77c65566c048a87c9843 and Cloud board
26846e25cb660817a0c97ec50171b00b88bd2875 /
8e893943355f27f1f5bf3eff9774ba147cc3e65f checked. Sky/reflection/hair/cloth
claimed paths untouched. Existing normal-map/anisotropic angular glint/fiber,
binary direct material mixtures, adaptive actual-ray AA, roughness material
moments and F82 are separate. This is geometric specular footprint integration
for a single isotropic GGX lobe with actual supplied affine pre-normalization
normals, not a glinty multi-lobe material or normal-map reconstruction.

## Primary public references and actual native comparator

- [Tokuyoshi and Kaplanyan, Improved Geometric Specular AA (2019)](https://www.jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecularAA.pdf)
  and [Stable Geometric Specular AA with Projected-Space NDF Filtering (2021)](https://www.jcgt.org/published/0010/02/02/)
  use normal/half-vector derivative footprint filtering, including improved
  projected-space treatment and isotropic practical approximation.
- [Loubet et al., Slope Space Integrals for Specular Next Event Estimation (2020), supplement §3](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Loubet2020Slope_1.pdf)
  derives exact GGX slope polygon mass via projected spherical area. This
  exact mass is **established**, not our novelty. We independently derive
  an equivalent boundary-divergence expression and transfer it to the
  screen-projective normal chart with bounded BRDF weight.
- [Yan et al., Rendering Glints on High-Resolution Normal-Mapped Specular
  Surfaces (2014)](https://rgl.epfl.ch/publications/Yan2014Rendering)
  shows why ordinary sampling can miss tiny energetic peaks; complex normal maps
  are explicitly **outside** this specialist.
- Actual source [Forward+ shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1738-L1746)
  blob5eaa1e84add761eba8764fe8f1e913d3b71d8512, uses
  roughness² + min(2 amount (|dFdxN|²+|dFdyN|²),limit), clamped to1,
  sqrt result. Actual default amount .25, limit .18 from ProjectSettings,
  passed directly via render_scene_data_rd. Our CPU baseline same-primitive
  2×2 differential extrapolation rather than cross-geometry finite differences;
  same normal and source BRDF. Not actual GPU derivatives/precision or shader
  output. Strong conventional direct actual sample supersampling and a
  reactive geometry-reprojected temporal comparator retained.
- Actual [light shader](https://github.com/kasherdata/Mathdot/blob/bf6c9467a24c384a09d6a12cf8eea650d17ce5eb/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl)
  blob249de218a977bc1e133ed1afed364803cd175cb7, lines19–28 D_GGX,
  57–60 Hammon visibility, 286–287 isotropic branch and direct
  cNdotL*D*F*G. In this model F is Schlick for constant metal F0, no diffuse,
  energy compensation/F82/anisotropy/area light/decal/IBL/transmission.
  Forward+ half aliases float without EXPLICIT_FP16; no Mobile half claim.
- Source same Forward+ shader lines498 assigns normalized vertex
  normal_interp, lines916,1277 receive interpolated raw normal; fragment
  lines1397,1508–1510 normalize and apply normal map variant, lines1693–1702
  decal normal alters it. Eligibility must refuse arbitrary material-written
  normals, normal map/decal, nonlinear vertex fragment modifications,
  divergent primitive, unclear derivative/provenance, variable roughness,
  varying lights/materials, etc. Source supports mathematical premise only;
  there is no existing declared complete primitive provenance buffer or
  integrated feature.

## Exact domain transfer

Under perspective-correct interpolation of known vertex normals n_i, screen
barycentric λ_i and positive clip w_i,

    n_raw(p) = [Σ λ_i(p) n_i/w_i] / [Σ λ_i(p)/w_i].

Normalization cancels the positive denominator. Numerator n(p) is affine in
screen on a single triangle. With actual raw interpolated normal available,
n(p) = raw_normal_interp * gl_FragCoord.w in exact arithmetic (subject to
actual shader semantics; no guarantee derivative precision). For an authored
paraboloid slope field, raw n also affine in orthographic screen.
Take fixed half-vector H and right-handed perpendicular tangent axes T,B:

    d = H·n(p) > 0,  s=(T·n/d,B·n/d).
    M = affine homogeneous map from (u,v,1) to (T·n,B·n,H·n).
    det(ds/dp) = det(M)/d³.

A same-primitive screen footprint maps under this projective chart exactly
to a straight-edge quadrilateral with orientation sign detM. Positive d
at all corners suffices for positive d on the convex footprint. Nonzero
determinant required; use actual known raw-normal interpolation and complete
footprint provenance, do not invent omitted normals. If H varies, the
exact quadrilateral is a *frozen-H model*, not true domain. Orthographic
directional light has constant H exactly. For strongly varying perspective,
point/area lights or unsupported direction, decline.

The GGX slope density P(s)=α²/[π(α²+|s|²)²] where α=roughness² (matching source).
Actual D_GGX = P(s) (1+|s|²)². Divergence of s/(2π(α²+|s|²))
is P(s). Integrate each oriented edge a→b of CCW polygon:
q=(b−a)/ell, outward n=(q_y,−q_x), h=a·n, t0=a·q, t1=t0+ell,
z=sqrt(α²+h²),

    mass_edge = h/(2π z) * atan2(ell*z, z²+t0*t1).

Sum signed contributions, atan2 form avoids subtracting two nearby arctans.
This is equivalent to the established projected-spherical polygon mass,
verified independently. Reject near cancellation (mass≤1e−8 sum abs edge
terms), singular/negative/nonfinite mass; ideal real math does not certify
FP32 hardware. Four edge atan2, sqrt and signed accumulation, not cheap
free texture lookup. Tiny α/large slope far cancellation requires separately
validated precision.

## Bounding the complete BRDF, not just D

Source Hammon visibility G=.5/[(1−α)2 NdotL NdotV + α(NdotL+NdotV)].
Let raw n length m, raw projections l=n·L and v=n·V, all positive.
Changing from screen to slope domain gives slow factor W divided by |detM|:

    W = (1+|s|²)² * d³ * G * NdotL
      = m⁴/d * G * NdotL
      = .5 m⁵ / {d [2(1−α)v + α(1+v/l)m]}.

The last **correlated algebra** is materially tighter than bounding G
and NdotL separately. d,l,v affine corners; maximum m at convex corners,
minimum m exactly from box-constrained convex quadratic: unconstrained
stationary point if inside plus edge minima. Monotonic positive denominator
bounds give interval for W. Multiply P mass×constant nonnegative Fresnel, light
intensity and divide |detM|. Evaluate a representative real point at the
exact H-alignment solution if within the original pixel, else center.
Bound absolute error by max(abs(Wrep−Wlo),abs(Whi−Wrep))*mass*constant.
Author geometry raw z=1 with actual constant directional/orthographic
L/V, metal F0 constant within patch. Original and tightened guards keep
same relative interval threshold .30, dmin>.7, det>1e−7, both NdotL/NdotV
lower>.55 etc; no threshold relaxation. Tightened interval reduces artificial
dependency overestimation. F64 witness and finite actual reference checks,
not certified floating-point outward rounding. No clipping or arbitrary
microgeometry estimate.

### Perspective half-vector change

For true perspective V(p)=normalize([-screen_x/f,-screen_y/f,1]), unit
normalization derivative operator norm ≤1 on this segment with z=1.
Over one pixel, |V−V0| ≤δV=sqrt(.5)/f. Directional L fixed,
|H−H0|≤δV/(|L+V0|−δV); angle deviation δθ≤2asin(chord/2).
If true θ is angle N,H, log D derivative magnitude is at most
2(1−α²)/α, from 4(1−α²)|tanθ|/(tan²θ+α²). Thus D ratio between true
and frozen H bounded exp(±2(1−α²)δθ/α). Expand raw v range by
m_max δV for Hammon, bound Schlick color delta ≤5(1−F0)δH. Explicit
guard dlog<.20, actual angular/weight full interval width / estimate<.60,
NdotL/NdotV lower>.55, complete same triangle and no unknown normal map.
Only use when all bounds valid, no point light silently frozen. 
Point light position stress uses actual near light at world center surface
offset (.02,.01,.08), actual direction varies per true perspective point;
all refused. This is directional specialist, not a general point-light
or reflection BRDF integration.

## Actual moving visual experiments

`python witness.py 0 1` constructs a 256×192 analytic orthographic view
of a shallow polished metal medallion with 48 nonoverlapping round/elliptic
paraboloid plates, colored steel/gold, red center, broad etched base.
Each polished plate is an actual convex geometric region with exact linear
unnormalized heightfield normal and independent curvature eigenvalues (material
GGX isotropic). Camera/object motion subpixel translation and directional light
moving independently between frames. GGX direct source-shaped BRDF actual
evaluated for every ray at its real geometric position and nearest authored
surface. No images generated by external models; no microtexture hallucination,
ray tracing of general scene or native render. Tone c/(1+c), display sRGB.
Spec α=.0042–.0110 (roughness .065–.105); glints much narrower than pixel.
Full base direct actual 8×8 sample grid, independently identified physical
H-alignment ROI enlarged by 3×3; actual direct 64×64 then128×128 rays
within ROI. 64→128 tone RMS .0000327/.0000337, worst1% .000260/.000281
in ROI, supporting reference convergence there. Outside ROI ordinary
8×8 reference (not ground-truth geometry coverage everywhere). Candidate
only uses actual known convex patch with exact full pixel in same patch
(4 corners inside convex region, authored rings disjoint). Strong actual
1/4/16/64 samples; source-like limiter and reactive history model with true
global geometric reprojection and neighborhood clamp (not native TAA shader).
Outside guarded pixels ordinary direct16 fallback for all candidates. 
All 3D shading synthetic and no shadows, no native GPU cost.

| mode | frame0 full RMS | frame1 full RMS | temporal residual RMS |
|---|---:|---:|---:|
| ordinary point | .009254 | .010008 | .012122 |
| native-shaped limiter | .007636 | .008196 | .011226 |
| limiter + reactive history model | .007636 | .008166 | .010980 |
| direct 4 | .006755 | .007501 | .008824 |
| direct 16 | .004469 | .005290 | .006910 |
| direct 64 | .002089 | .002348 | .002996 |
| original projective, 16 fallback | .002277 | .003753 | .004640 |
| tightened projective, 16 fallback | **.000710** | **.001393** | **.001580** |

Original accepted 289/263 pixels, actual eligible RMS .000410/.000383
vs limiter .073302/.065712 and direct64 .022670/.022842; worst1%
.003004/.002700 vs direct64 .171804/.154532. Zero observed interval bound
violations versus finite independent reference (with fixed .004 HDR arithmetic/
quadrature comparison slack). Original full frame model does not beat SS64
in second motion frame; preserve this negative.

Tightened correlated bound (same threshold) accepted 1737/1736 pixels,
1448/1473 additional, no old accepts lost. Exact known-geometry direct
128×128 sample integration on union, independent whole-scene 4×4 vs
specialized ray geometry parity max1.21e−11/3.93e−12. True eligible
RMS .000232/.000278 vs direct16 .023473/.027154; new-only .000176/.000255
vs .012606/.020130. Zero observed bound violations. Reference 64×64→128×128
RMS .0000301/.0000364. All results [tight-guard-results.json](tight-guard-results.json).

Tight whole-image numbers in table **calculated from existing measured full
screen sum plus actual changed-pixel rerender**: union1630 changed pixels,
same actual high/low reference sampling grid per frame, subtract old residual
squared sum, add tightened residual squared sum, retain all unchanged screen
measurements. Temporal analogous on changed union across both frames. Verified
old accepted values remain ≤1e−10 identical. No new full-reference render and
no new global worst1% metric claimed. Full tightened output itself actually
rendered. Mean full RMS −86.72% vs native limiter, −52.59% vs direct64;
temporal −47.26% vs64. These are **not GPU performance measurements**.
Actual quality glint restoration is evident in [tight zoom](images/tight-zoom-frame0.jpg):
twofold nearest-neighbor crop of actual rendered JPEGs (existing native-shaped,
SS64, dense ref; actual tightened candidate JPEG). Original 6-way [frame0](images/frame-00.jpg),
[frame1](images/frame-01.jpg), actual tightened full [frame0](images/tight-full-frame-00.jpg)
and [frame1](images/tight-full-frame-01.jpg). Source and [full original metrics](render-results.json),
[changed-pixel receipt](global-tight-results.json). 
No actual native TAA or official render comparison; the geometry shader
limiter baseline is exact-source-shaped CPU calculation only.

## Independent true perspective triangle controls

`python perspective.py`: 208 independent actual screen triangles, varying
vertex depths, valid unit vertex normals, true perspective-correct shading
barycentrics and actual V from screen ray; pixel Gauss 64×64 vs128×128
independent high-order actual BRDF integration. Maximum raw-normal normalization
cancellation difference 6.6e−16; divergence vs independent projected spherical
polygon mass max3.33e−16. Strict angle/interval/geometry guards:
- 96 ordinary perspective triangles: original8 admitted, tighter14 admitted;
  **zero observed interval violations** on both, tighter actual max tone
  RMS .00593, accepted independent 64→128 Gauss convergence max4.72e−11.
- 32 high curvature, 32 grazing, 16 triangle boundary, 16 nonlinear normal-map,
  16 actual close point-light stress: **all refused**. Unguarded candidate
  max tone RMS .00964/.08452/.04792/.22540/.15173 respectively; some
  extreme stress references have unresolved quadrature (normal-map max
  .06529), no precise claim beyond refusal. Point light not directional,
  no new point-light certificate.
- Perspective availability low because ultra-narrow α and screen/view
  variation make strict error bound wide. Do not extrapolate orthographic
  success to generic game camera. Need native actual affine varying,
  same primitive provenance, derivative/angle bounds, projected light
  coverage, float rounding and estimator stability. No normal maps or
  normal-modifying decals/materials. 
- Source descriptor is exact-scope screen chart; actual GPU float varying,
  FP32 edge cancellation, precise derivatives and exact footprint clipping
  mismatch remain untested. Guarded ideal is not a general native proof.
  [Complete perspective data](perspective-results.json).

## Practical use and cost

Accepted ~3.53% of full image, selected by actual supplied affine geometry
and material/depth provenance, but contributes highly to visible glint
fidelity. Actual CPU witness computes entire direct16 fallback and then
analytic replaces pixels; no measured work-saving. A production selective
direct light implementation might only shade once + 4 raw normal slope
corners and 4 edge atan2/sqrt, weight interval and determinant/precision
checks per accepted pixel; native derivative reconstruction of
normal_interp * gl_FragCoord.w requires same-primitive quad as well as
full footprint, otherwise refuse. Need actual source verified geometry
provenance, not presumed free ID or inferred hidden data. Extra ALU may
be expensive in clustered scenes with many lights, must budget and measure
actual hardware. No global roughness change, no speed promise; optional
quality tier retaining ordinary fallback. Potential first safe authored
polished ornaments under directional light and nearly orthographic/action
camera; static near-constant-view cases are safer, actual perspective
test has low acceptance.

Claude PC plan after authorization: actual native directional light on
known smooth low-roughness metal paraboloid/triangle normals with no normal
maps/decals or clipping, verify projected-mass float precision vs independent
double high-sample pixel integration, real native limiter/TAA and actual
2×/4×/8× supersampling reference. Compare stable glint sharpness/peak,
full spatial and worst tails, moving camera/light and object, grazing and
normal-map refusal, rough broad materials, close point lights and interwoven
geometry. Camera projection/perspective valid guard provenance instrumented.
Keep optional adjustability, no default or production path until real image
quality and pass/frame-time on Vulkan/D3D12. Source-only read and cloud CPU,
no owner PC/GPU. All JPEG bytes independently re-fetched and validated.
