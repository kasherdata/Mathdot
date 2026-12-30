# Authored cloth sheen: normalized multiply basis, certified energy envelope, optional full-visibility table

**Research-only handoff.** CPU/cloud only, no owner PC, no engine/default changes, no private artwork. Source and board fetched before starting branch at Mathdot `ac0e24adbae937785a19ff09f02256884a2acc6b`; Claude's reserved shaders and shared board/ledger were left untouched. Goal: visually distinguish selected fuzzy cloth (velvet-like robe, wool/cotton ornament) from ordinary glossy surface shading, with adjustable quality/cost options. Not a universal cloth shader, glTF conformance claim or measured real-game speedup.

## Why this is practical for characters

Current `scene/resources/material.h` blob `9287a7dc17b0ea57cbc4de4edf47612a02967548` standard feature enum includes rim, anisotropy, clearcoat, SSS/transmittance and backlight, but no sheen field. Current shared `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob `2449897c99e8b445f24aef0a15e0639c1e0cc0d0` lines 191–195 adds user rim based only on NdotV; 269–296 ordinary/anisotropic GGX surface specular, not a normally oriented fuzz NDF. The core `modules/gltf/gltf_document.cpp` blob `43b67c65b9a012782096439007d79837a35645c7` does not mention KHR_materials_sheen; registered document extensions and native import behavior were not audited, so don't infer total absence or a proven import defect.

- [Khronos ratified KHR_materials_sheen](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md) specifies independent cloth sheen color and roughness, references Charlie NDF and full/cheap visibility and explicitly warns cheap visibility is not automatically energy-conserving. Mathematical formulas referenced, not copied shader code. This is a useful prospective authoring contract, not a blanket assertion that this prototype implements the extension.
- [Conty Estevez and Kulla, Production Friendly Microfacet Sheen BRDF, 2017](https://blog.selfshadow.com/publications/s2017-shading-course/imageworks/s2017_pbs_imageworks_sheen.pdf) (also referenced in the Khronos document) motivates grazing micro-fiber scattering. [Filament's cloth material notes](https://google.github.io/filament/Filament.html) discuss the limitations of ordinary glossy NDFs on fabric and the cheaper visibility alternative.
- [Disney Research, Practical Multiple-Scattering Sheen Using LTCs](https://disneyanimation.com/publications/practical-volumetric-sheen/) is a richer volumetric scattering model, including effects beyond a single Charlie sheen lobe. This experiment does not implement that model, and does not benchmark area-light LTC or environment integration.
- [Epic's public cloth material overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine) identifies a fuzz-layer material distinct from generic surface shading. Feature benchmark only, no proprietary source read or copied.

## Core math: positive adjacent-power blend

Let v=N·V, l=N·L, h=N·H, x=1−h², and m=1/(2α), where α is the published sheen distribution roughness parameter (not Godot's ordinary roughness). Exact Charlie NDF D_m=(m+1)x^m/π. Its projected-area normalization equals 1. For fixed authored m≥1, choose adjacent integers a=floor(m), b=a+1 (at endpoint use exact basis). Approximate D_m as (1−w)D_a+wD_b with w∈[0,1]. Since both basis distributions are normalized and nonnegative, so is the mixture in exact arithmetic. Under projected-normal measure, f_m(x)=(m+1)x^m on [0,1]. The inner product of f_j and f_k is (j+1)(k+1)/(j+k+1). Compute the least-squares mixture weight analytically from these pairwise inner products, clipped to the convex interval. This is an offline authored constant. The actual shader expression is a multiply ladder for x^a times affine (A+B*x), avoiding dynamic power. Integer ladder length 1–8 (addition chain, not eight sequential multiplies mandatory). For .5≤m<1 use sqrt+linear basis in the **angular study only**; strict energy certificate below excludes it. Nonuniform per-pixel roughness not supported by this palette prototype.

Compare 34 authored exponents × 25,000 training and 50,000 independently seeded held-out light/view pairs, mixed uniform/grazing angular distributions. Native-source GGX/rim comparator is generous: 60 GGX isotropic/anisotropic roughness combinations and 12 independent rim exponents, with nonnegative fitted amplitudes; independent roughness/rim tuning exceeds ordinary material constraints. Isolated directional sheen, not total Godot material radiance.

| Model | Mean relative L2 | Worst relative L2 |
|---|---:|---:|
| Fitted native-style GGX/rim vs exact Charlie NDF + cheap visibility | 58.307% | 69.012% |
| Linear exponent blend vs same target | .3123% | 1.5828% |
| Mean-moment blend | .4515% | 2.1059% |
| Projected-density least-squares blend | .2902% | 1.4716% |

This is 1.7 million held-out pairs per method over exponents, not measured cloth reflectance. The full published visibility is a different target.

## New mathematical work: conservative azimuth/energy integration

Cheap symmetric visibility `1/[4(v+l−vl)]` reduces operations, but it can violate unit hemispherical energy if sheen intensity is not capped. To certify directional albedo of the **actual integer-power NDF mix**, derive the azimuth mean of x^m for integer m≤8.

The half-angle relation x=1−(v+l)^2/[2(1+vl+√(1−v²)√(1−l²)cosφ)]. Binomial expansion plus standard azimuthal rational integral gives a closed polynomial using scaled Legendre recurrence:
a=(v+l)/2, b=(1+vl)/2,
Q0=1, Q1=a, Q2=a b,
Q_(k+1)=[(2k−1)bQ_k−(k−1)a²Q_(k−1)]/k.
Then P_m(v,l)=Σ_(k=0)^m (−1)^k binomial(m,k)Q_k is the azimuth average of x^m. In exact arithmetic it is in [0,1]. The cheap lobe's directional albedo is E_m(v)=(m+1)/2 ∫_0^1 l P_m(v,l)/(v+l−vl) dl. This separates arbitrary azimuth sampling into a 1D integral. Numeric cross-check versus independent direct 2D quadrature max ~1.2e−5 absolute for integer basis (at the grazing boundary finite azimuth sampling limits agreement).

**Continuum enclosure, not only sampled fit**: build exact rational P_m coefficients, convert exactly (Fraction) to tensor Bernstein coefficients, enclose their F64 conversions, use outward-rounded dyadic de Casteljau subdivision to bound P_m on each v/l box; Bernstein convex hull supplies cell extrema. The visibility ratio is monotone ↑l, ↓v, so endpoint products bound all nonnegative integrands; outward-rounded dyadic width/summation gives lower/upper E_m for every v interval. Singular point v=l=0 handled only by limiting integral (zero-measure), no deliberate shader evaluation at joint zero. The code uses dyadic grids and finite IEEE binary64 nextafter model; exact-rational coefficient conversion, cell arithmetic assumptions and independently evaluated samples are explicit; this is not proof of GPU precision.

8 integer basis powers × 4 grids (32×128 through 256×512) checked on dense uniform/logarithmic/seeded view points, **zero observed enclosure violations**. m=8 grazing direction energy ~1.669 is genuinely above one (uncolored); certified cell upper ~1.674. KHR's caution matters.

Two low-cost conservative lookup forms:
- 129-vertex upward-rounded R16F envelope (128 v cells). Set each vertex to maximum of both adjacent cell bounds plus one neighbor padding; convex linear interpolation is above every cell's bound, assuming actual coordinate stays within padded interval. Reuse per-view lookup across lights; per-light reciprocal mode also fetches E(l). For fixed noninteger mixture, precombine both positive basis envelopes offline and round vertices upward again.
- Optional degree-4 polynomial of sqrt(v), fitted then **certified above the cell bounds** by exact-rational conversion of represented float32 coefficients and outward Bernstein minima on 512 t cells. Enlarge v intervals for adjacent t cells, add a conservative Horner error margin. Returned minimum coefficient margin for m1–8 is 1.22e−5 to 2.21e−5, exceeding the modeled arithmetic error bound; actual GPU sqrt/precision/operations still need validation. No texture, sqrt+4 mul/add/FMA, but larger conservative attenuation. For a mixture, re-certify actual combined represented coefficients instead of assuming float32 blending leaves margin unchanged.

Only Lambert or separately certified energy-bounded base is within the mathematical guarantee. Use reciprocal min layer allocation (Khronos's known strategy): for tint max s, reserve U(v)≥E(v), U(l)≥E(l); cap s using global upper so sE(v)≤1, then base scale=max(0,1−s max(U(v),U(l))) and add colored sheen lobe. For any v, scale≤1−sE(v); combining any nonnegative base whose directional integral≤1 yields total≤1. Positive mixture and reciprocal min preserve symmetry in ideal arithmetic. Existing Godot approximate multicomponent BRDF energy has not been certified; don't assume this proof for multilayer metals/clearcoat/IBL. Use a white Lambert base as hard control and a separate authored material.

18 sampled white Lambert layer conditions (6 exponents, 3 requested tints; cap max tint as appropriate) showed naive additive energy up to 1.93265; exact conservative table max .999784, polynomial max .996026; no sampled >1. Upper envelopes can darken legitimate substrate: table max diffuse/total energy difference .1350 and degree-4 polynomial .0702 vs exact budget in these controls, worst at large intensity/steep grazing; at tint .2, .0490/.0255. This is **not** an unconditional quality win. Table mean excess generally lower than global-offset polynomial; compare actual cloth appearance and choose only suitable coverage. Higher resolution or nonuniform certified subdivisions could reduce conservatism later. Low intensity, diffuse-base material is the intended specialist cheap tier.

## Quality tier: full published visibility via tiny encoded table (not certified layer yet)

The full Charlie masking fit is distinct. Evaluating exact published scalar masking function λ(v) and λ(l) with pow/exp per light adds cost. Let g(v)=1/(1+λ(v)); G(v,l)=g(v)g(l)/(g(v)+g(l)−g(v)g(l)). For authored fixed roughness, precompute g only. **Encode sqrt(g) into FP16**, use t=fourth-root(v) texture coordinate (two sqrt), linear filter and square the decoded sample. This avoids dynamic expensive λ per light and reduces near-grazing FP16 underflow/interpolation failure. Uniform authored roughness means one small table reused for palette groups.

34 full-reference cases, exact scalar fit, same 50k held-out pairs:
| Comparison vs full Charlie reference | Mean relative L2 | Worst relative L2 |
|---|---:|---:|
| Native-style best GGX/rim | 57.949% | 68.968% |
| Exact cheap visibility, oracle best scalar amplitude | 8.0049% | 9.0038% |
| Positive NDF mix, exact full masking | .2840% | 1.4434% |
| 64-entry FP16 sqrt-encoded mask/fourth-root coordinate + NDF mix | 1.0286% | 1.7299% |
| 128-entry same mask + mix | .3726% | 1.4647% |

Direct FP16 g without square-root encoding and coarse sqrt-coordinate can fail disastrously at grazing (16 samples mean 555% relative L2; 128 samples mean 28.8%). Hence don't use a low precision arbitrary LUT. 128×R16F=256 bytes nominal, or RG16F=512 bytes including future energy reserve. This test includes FP16 represented texels + ideal linear weights, not actual GPU filtering.

**Full-energy HOLD**: separately integrate 8 exponents over dense views v≥1e−4, 2D quadrature. Full mask-table + integer powers differs from full exact directional albedo by up to .004574 absolute. Even full fitted model shows E≈1.02379 at m=8 in the numerical target (candidate 1.02411), so don't claim universal energy conservation or blindly add this lobe. Integrating/packing a separately certified full-mask energy envelope, or using a deliberately capped authored model with confidence, remains required. The strict Bernstein proof above applies only to cheap visibility (integer basis), not full λ. A possible conservative hybrid can clamp full lobe visibility to certified cheap upper on an explicit domain, but visual darkening/error and full-layer performance aren't proved. Full mask is currently the quality-reference candidate; not render-default-ready.

![Synthetic folded cloth comparison](comparison.svg)

Analytic height-field folds, same colors, normals, light/exposure, decorative threads and tiny ambient. Five columns compare fitted GGX/rim and full reference (same full reference base allocation for fairness), full mask LUT with numerical base allocation, bounded cheap tier and exact cheap mixture budget. Two oblique light directions. This illustrates directional response, not a physically rendered textile mesh, cast shadows, IBL, measured silk or actual hero clothing. Open/download SVG if hosting viewer restricts embedded images.

## Reproduction

Python 3 + NumPy; Pillow optional display. Run from disposable copy of this directory:
```
python probe.py > regenerated-angular.json
python certify.py > regenerated-bounds.json
python certify.py poly > regenerated-poly.json
python full.py > regenerated-full.json
python full.py energy > regenerated-full-energy.json
python layer.py > regenerated-layer.json
python visual.py > regenerated-comparison.svg
```
`layer.py` and visual use committed envelope/coefficients; to reproduce updated coefficient data, substitute generated bound/poly JSON in disposable copy. All primary columns/raw data included; full results compact arrays label fields. No GPU fixture or engine integration executed.

## Claude/owner quality and performance handoff

1. Start with explicit fixed-roughness nonmetal fuzzy cloth material on eligible authored surfaces only, not auto-detect a historical silk/satin or leather/metal/normal woven texture from color. Separate sheen color (linear), sheen roughness, material type and existing metallic/clearcoat/anisotropic parameters; no edits to asset identities or defaults. No silently rewriting incompatible glTF import. Real cloth weave, directional yarn sheen, thread color shift, transmission, IBL and area lights are separate.
2. Prototype three versions on same authored robe/folded fabric and same baseline view/light: stock GGX/rim, cheap bounded Lambert-base specialist, full Charlie mask LUT quality tier. Initially direct punctual/directional, opaque cloth only, preserve actual attenuation and shadow visibility, no additive unbounded sheen. Test forward/back/grazing lighting, torso movement, close and gameplay distance, broad/narrow cloth roughness, roughness interpolation and incompatible skin/metal controls, HDR/TAA motion. Compare offline exact full-reference material render under same renderer geometry, plus actual matched fabric appearance if available. Validate layer numeric integration (white/albedo-saturated controls) including extreme grazing, finite response at degeneracy and zero tint. Confirm table half-texel mapping, precision, nonnegative values, per-material shader flags and correct light/view vectors.
3. Cost: current game GPU-limited about 160fps (6.25ms). Cheap lobe has fixed multiplication chain + one reciprocal instead of ordinary GGX D/G/F and optional rim; if replacing authored material on opaque fuzz, saves some conceptual arithmetic, but energy envelope introduces one cached per-view and optional per-light texture lookup or a polynomial. Full-mask tier similarly uses tiny scalar table reused per-view/light, two sqrt+square and reciprocal; saves full dynamic pow/exp, **not shown faster than stock**. Neither adds another fullscreen pass; actual GPU register occupancy, cache, branch divergence, draw permutations and frame costs are unmeasured. Use default-off authored performance and quality tiers, not a global forced change. Adjust quality upward where it visibly earns measurable cost, as owner requested. Repeated warm A/B GPU timestamps in actual packed party/fabric scene, frame p50/p95, eligible pixels/lights/material switches and memory. Report actual ms/frame and image difference. Prefer near-equal budget for cheap tier; don't discard an explicitly chosen high-quality option solely for an understandable measured cost, nor promote if fidelity gains are marginal or shape tests fail.
4. **No source ownership change**: only this research handoff; shared rendering shader and board/ledger remain Claude/integrator territory. No defaults changed, no PC use, no claim to implement external engine shader or actual hardware performance.
