# Layered spectral skin transmission — authored material palettes and angular lookup

**Research only / Claude integration handoff.** Source and current board fetched before branching from `ac0e24adbae937785a19ff09f02256884a2acc6b`. CPU/cloud work, no owner PC, runtime/default/board/shared ledger changes, private assets or external proprietary source. Independent of the earlier screen-space SSS surface-provenance guard. This studies *through-thickness* backlighting (thin skin-like slabs, a prerequisite for convincing ears, fingers, nostrils), not lateral diffusion or a claim of photorealistic human anatomy.

## Practical source deficiency and prior art

Current `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob `2449897c99e8b445f24aef0a15e0639c1e0cc0d0`: lines 33–44 `SSS_skin` takes absolute `transmittance_z`, scales by 8.25/transmittance_depth, sums six fixed RGB Gaussian terms, multiplies by transmittance_color **alpha**, light color and angular boost. Unlike generic `SSS` (47–51), skin branch does not multiply transmittance_color RGB. This makes fixed profile RGB response depend on scalar depth/intensity, not independently authored spectral pigmentation. Example shadow-depth gaps computed at 669, 909 and 1254 are not automatically certified tissue thickness. Current separate `shaders/effects/subsurface_scattering.glsl` blob `553637dc4fe14444779f7d05853fde92515d339a` uses two-pass screen-space diffusion, which addresses lateral light spreading; do not replace or double-apply it. The prior provenance research addresses unwanted cross-surface bleed; this one addresses genuine transmission within an authored slab.

Public primary references:
- [Donner and Jensen, A Spectral BSSRDF for Shading Human Skin, 2006](https://graphics.ucsd.edu/~henrik/papers/skin_bssrdf/) uses spectral layered skin physics; [Donner et al. 2008 heterogeneous spectral skin](https://gfx.cs.princeton.edu/pubs/Donner_2008_ALH/donner08hskin.pdf) highlights independent pigment/blood variation.
- [Jiménez et al., Real-Time Realistic Skin Translucency, 2010](https://www.iryoku.com/translucency/) explicitly separates thin-geometry transmission from lateral screen-space filtering and uses physically-motivated texture access.
- [Burley, Disney 2015 shading notes](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf) normalized diffusion is useful for spatial reflection profiles; a radial profile alone is not the same as a layered finite slab transmittance. [Epic public Subsurface Profile documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/subsurface-profile-shading-model-in-unreal-engine) and [public Substrate material overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-substrate-materials-in-unreal-engine) motivate authored wavelength-distance and thickness/transmission controls. Feature comparison only, no external engine code used.
- [Jacques, Skin Optics Summary](https://omlc.org/news/jan98/skinoptics.html) gives approximate wavelength-dependent baseline/pigment/blood and reduced-scattering coefficients; [Prahl OMLC measured Hb extinction compilation (Gratzer and Kollias)](https://omlc.org/spectra/hemoglobin/summary.html) provides coarse sampled numerical inputs here. [Wyman, Sloan, Shirley, analytic CIE color functions 2013](https://www.jcgt.org/published/0002/02/01/) used mathematically for display color projection. These are approximate rendering data, not clinical material properties or inferences about individuals.
- [Continuous/discrete two-flux layering mathematical study](https://iopscience.iop.org/article/10.1088/1464-4258/10/3/035006) provides radiative slab modeling context. The original code here uses discrete ordinates and scattering-matrix adding/doubling, not a third-party shader.

## Independent optical reference

Visible wavelength samples 400–720nm at 10nm spacing (33 samples; coarse spectral observer and input approximation, no full spectrum/IR claim). Symmetric planar epidermis–dermis–epidermis stack. Total authored normal thickness d∈[0,8]mm; each surface skin layer e=min(authored epidermal thickness,d/2), central layer d−2e. Six synthetic author palettes vary melanosome fraction, equivalent homogeneous blood fraction, oxy/deoxy mixture, epidermal thickness and scattering scale. Physical coefficients are published approximate spectral functions converted to inverse mm; not fit to actual game or individual skin. No cartilage, bone, fat, veins, water/fat wavelength variation, local tissue anatomy, actual Fresnel boundaries, rough/discontinuous geometry or inter-layer refraction. Reduced isotropic scattering baseline approximates transport similarity; anisotropic controls below.

For angular ordinate μ_i with quadrature weight w_i, monochromatic planar transport obeys

dI_i/dz = [−(a+s)I_i + (s/2)Σ_j w_j I_j]/μ_i

for absorption a, scattering s, same refractive index and open boundary on both sides. Build thin transfer operators exp(A h), partition +/− directions, solve for reflected/transmitted boundary matrices then combine via a stable interface scattering solve. For adjacent layer operators A, B, interface internal returning intensity satisfies a linear system containing I−R_A,right R_B,left; solve, don't form divergent thick transfer exponentials. Thin slices are recursively doubled. This is our independently written reference implementation of standard transport methods; no novelty claim for the transport equation. For isotropic reference use Gauss–Legendre directions mirrored across hemisphere; boundary incoming unit angular radiance normalized by projected incident flux. Transmission T and reflectance R are integrated exiting hemispherical flux fractions; spectral energy R+T≤1.

Reference n=12 positive ordinates (24 total) compared with n=24 positive (48 total) on 18 independent profile/thickness cases; spectral relative L2 max 1.423e−6, projected RGB max 9.19e−7. n=8 positive offline table generation has spectral max 1.285e−5. Model control:
- No absorption, s=3/mm, d=.25 and 5mm: R+T within 9.3e−13 of 1.
- Pure absorption: analytical diffuse-beam transmission 2 E_3(a d) independently matches to max 1.32e−8; no reflection.
- Same homogeneous slab split into 37%+63% layers, recombined: max discrepancy 7.5e−13.
- Main optical cases max R+T .92120, no negative spectral transmitted/reflected samples. Some transformed linear-sRGB channels become slightly negative for highly saturated red (out-of-gamut tail); retain signed physical reference in metrics, clamp **only** display previews. Actual engine color/gamut policy needs explicit validation, do not treat negative RGB as negative physical light energy.

Also an independent cheap two-stream model: scalar forward/back scattering rate A=(a+s/2)/μ, B=s/(2μ), k=√(a(a+s))/μ; stable homogeneous reflection R=(B/k tanh(kd))/(1+A/k tanh(kd)), T=sech(kd)/(1+A/k tanh(kd)), with k→0 limits; combine spectral layers by scalar reflection/transmission composition. This is a possible fast offline approximation but not exact multistream scattering. Directional extinction, thickness, pigmentation and illuminant are different inputs, unlike a single radial distance multiplier.

## Main benchmark: thickness profile / practical palette LUT

11 training normal thicknesses and 11 disjoint holdout thicknesses per 6 profiles. Compare the exact native six-Gaussian profile shape with wide calibrated depth-scale and nonnegative intensity (shape completely free to choose effective units); an additional stronger comparator independently fits each RGB amplitude even though current skin source does not expose it. Optical profile comparison only: common light/boost/π factor omitted; not a claim about full native final render or a particular game material. White equal-energy SPD projected through the analytic CIE observer, normalized by the unattenuated white channel responses.

| Method vs converged diffuse slab reference | Mean rel L2 | Worst rel L2 | Worst absolute RGB error |
|---|---:|---:|---:|
| Best fitted six-Gaussian scale + scalar intensity | 24.956% | 33.684% | .141523 |
| Six-Gaussian with oracle extra RGB tint | 20.818% | 31.316% | .097249 |
| Unfitted two-stream | 26.510% | 49.881% | .079817 |
| Train-fitted effective two-stream ordinate | 3.179% | 5.224% | .014958 |

Instead of recalculating spectral layers or six exponentials per light/pixel, precompute palette transmission in signed linear-RGB under authored diffuse illuminant and interpolate as FP16. Nonlinear thickness coordinate important because pigment-only thickness transition is near d=2e and large variation occurs within few tenths of a mm. Our simple **layer-aware warp** assigns first quarter of table to d∈[0,2e] linearly, remaining 3/4 to sqrt((d−2e)/(8−2e)). Node counts 17/33/65 align exact breakpoint. This is an authored palette approximation, not a universal data-driven filter.

| FP16 lookup shape | Worst held-out RGB rel L2 | Worst abs RGB error |
|---|---:|---:|
| 32 linear thickness | 405.10% | .609585 |
| 32 sqrt thickness | 7.864% | .022668 |
| 64 sqrt thickness | .4303% | .001452 |
| 17 layer-aware | 2.4253% | .009769 |
| 33 layer-aware | .8436% | .001669 |
| 65 layer-aware | .2239% | .000437 |

One RGBA16F table nominal 264 B for 33 nodes or 520 B for 65, fixed palette and fixed SPD assumption. Decode normalized coordinate with actual half-texel mapping; no sRGB texture conversion, no interpolation between incompatible material IDs. Actual GPU half precision, sampler interpolation, signed RGB treatment and gamut validation pending. Linear thickness coarse table is a **real failed optimization**, massive error at very thin high-pigment boundary. Keep reference comparisons and only select supported coordinate warp. A straight white-derived color multiply cannot reproduce arbitrary spectra.

## Higher-quality directional thin slab lookup (same nominal sample count)

The incoming angle can matter much more than a scalar thickness/boost. Instead of uniform incoming angular radiance, use transfer operator column normalized by incident ordinate projected flux, then compute emerging integrated flux. This supplies discrete-ordinate collimated-incidence response at μ positive nodes; interpolate among nodes (not exact continuous beam). Independent n=12 vs n=24 positive angular reference interpolation max relative L2 .2993% across 4 profiles × heldout 7 angles × 11 depths. Outgoing direction distribution and true BRDF still missing; this is integrated emerging flux, not directional camera radiance.

Using diffuse result irrespective of incidence fails max 65.29% L2; strong fitted effective thickness d/μ^k control max 38.86% (fit k on training angles; finite sampled depth outside 8mm clamps for this comparator, not proposed runtime). Two-axis authored table normal thickness and entry μ:
| RGBA16F directional table | Worst held-out rel L2 | Worst abs RGB |
|---|---:|---:|
| 32×16 sqrt-thickness / linear angle | 6.929% | .023125 |
| 64×24 sqrt-thickness / linear angle | .5244% | .004572 |
| 33×17 layer-aware / linear angle | .9206% | .006070 |
| 65×25 layer-aware / linear angle | .3911% | .003979 |

The 33×17 table ~4.38 KiB, 65×25 ~12.7 KiB. Runtime still one bilinear texture sample plus scalar coordinate math. This can be a quality tier or replace many expensive spectral operations; not measured faster than actual stock against whole renderer. Supported authored μ range .08–.98 and normal thickness 0–8mm. Explicit refusal outside tested domain. Entry normal is NOT automatically the exit N·L or shadow gap; only known approximate parallel thin slabs admit conversion from true same-material path to normal thickness, otherwise require authored thickness and entry-angle proxy with validated geometric error. This supports deliberate backlit skin-like fabric/tissue rendering but not arbitrary occluding surfaces.

## Spectral illuminant quality tier and fundamental RGB failure

For three explicitly authored broad nonnegative light-spectral basis functions B_j (synthetic positive RGB-like spectra with white pedestal), project input into normalized linear RGB matrix Q and output T(λ) into per-thickness M. Under exactly this basis family, output for an RGB light admitting a nonnegative basis combination is M Q^−1 L_rgb; Q condition number 2.626. This captures cross-channel color changes due spectral absorption; diagonal white-transmittance multiplication cannot. Use matrix rows/columns packed in three textures or array slices, 64×RGBA16F each nominal 1.5 KiB plus three filtered samples and fixed dot products. Reuse for explicitly configured light palettes only; do not infer real lamp spectra from RGB. 44 test illuminants (basis singles, combination, 40 seeded nonnegative weights) × 6 profiles × 11 holdout thicknesses:
- Diagonal white-calibrated palette: relative L2 max 4.0173%.
- Fixed six-Gaussian under same light family: max 35.3508%.
- 64-node sqrt-thickness FP16 spectral transfer matrix: max .4225% (basis/model assumptions).

**Metamer negative control:** construct two nonnegative smooth-ish sampled spectra with equal RGB by projecting perturbation into the observer nullspace. Inputs match to ≤4.45e−15, but transmitted output differs up to .1126 RGB L2 at same profile and .55mm/2mm thickness. Therefore no screen-space shader depending only on RGB can recover arbitrary spectra; our matrix only works under authored basis family. Reject negative basis weights / out-of-basis spectral semantics or use existing diagonal/stock fallback. Never label RGB prediction fully spectral.

**Anisotropic scattering negative/limitation:** 3 palettes × 4 depths × g=.6/.8 Henyey–Greenstein, full scattering rate from reduced coefficient/(1−g), azimuth phase quadrature and symmetric energy-normalizing scaling (largest raw phase normalization deviation 6.22e−7, corrected ~4e−16). Reduced isotropic reference differs up to 3.253% RGB in these diffuse tests. Strongly forward skin optics, directional inputs, refractive interfaces, cartilage and heterogeneous anatomy can differ much more; they are not proven equivalent and not treated as solved.

![Synthetic transmission-only phantom](comparison.svg)

Original thickness-gradient/crease phantom, three optical palettes under diffuse incident light: calibrated six-Gaussian profile, layered slab reference, and one lookup. Bottom row directional path vs reference vs angular lookup. Same exposure/geometry and decorative low ambient. Illustration only, not a human face, actual ear shape, surface texture, reflection or SSS full render. Open SVG locally if viewer suppresses embedded images. Measurements use float arrays before display clipping/tonemapping.

## Reproducibility

Python 3 + NumPy + SciPy; Pillow for visual only. Run in disposable copy of directory:
```
python probe.py > regenerated-baseline-and-spectral.json
python lookup.py > regenerated-lookup.json
python angles.py > regenerated-angle-and-anisotropy.json
python warp.py > regenerated-thickness-warp.json
python warp.py directional > regenerated-directional-warp.json
python visual.py > regenerated-comparison.svg
```
Committed baseline summary and spectral samples are separate; compact spectral values rounded to ten significant digits, regenerated probe emits original full precision. Palette tables built per authored parameters from own solver. No hardware/actual game comparison from cloud.

## Claude/owner implementation & adjustable quality/cost

1. Prototype **default-off, explicit authored** thin skin-like transmission material; create independent palette controls (pigment, hemoglobin-equivalent absorption, thickness, scattering, thickness units in mm), not automated ethnicity labels or inferred biological parameters. Start fixed profile per existing compatible character material, preserving authored identity. Do not assume UV skin textures or normal maps supply true thickness; for thin hair/cloth/flesh/opaque control don't mix models. Entry and exit must refer to same intended skin surface/path; previous provenance guard addresses lateral screen blur. Existing shadow-derived `transmittance_z` can describe unrelated caster/receiver depth; no automatic trust. Use validated authored thickness texture or controlled same-object two-surface geometry; refuse unrelated occluder, unsupported thickness/angle and arbitrary incompatible materials.
2. Performance tier: 33/65 one-dimensional layer-aware palette LOD, or 64 simple sqrt warp; one lookup and small math, potentially avoids six exp evaluations and fixed RGB shape, actual GPU improvement not demonstrated. Higher fidelity: 33×17 or 65×25 angular table when entry normal/thickness proven; same nominal lookup count with extra memory. Additional 3-basis spectral transfer only on authored light families as optional more expensive tier. No whole-screen pass. Use FP16 linear tile sampling coordinates with actual GPU precision tests, clamp/refuse unsupported input with exact stock parity, validate gamut and color handling rather than hiding negative projected RGB.
3. **Energy/layering:** measured spectral R+T≤1 in mathematical slab; current renderer may already apply separate diffuse reflection/SSS and translucent terms. Rather than blindly add new T on top, allocate reflectance and transmission consistently with existing material, keep specular direct/clearcoat/IBL separate, no accidental double use of skin color or attenuation. For now only isolated transmitted flux modeled; native full light transport, direct camera directional response and existing screen-space reflection kernel still need coordinated evaluation. Do not use this as substitution for Burley lateral diffusion. Candidate quality tier requires proper reflectance/transmission coupling, Fresnel interfaces, real nonparallel geometry and anatomy checks before any claims of physically-based rendering.
4. Actual hardware A/B later by Claude, not here: same actual authored hero head/ears/nose/fingers, known thickness calibration, hard warm/cool backlighting vs frontal negative controls, moving head/camera close and gameplay distance, same exposure, compare stock and authored palette under matched reference path-traced slab/mesh (not only our phantom). Check highlights, tinted light, white balance, thin silhouette response, dynamic thickness, occlusion/skin-to-skin bleed, incompatible hair/clothing negative controls, no perceptual color drift. Use actual GPU timestamps and frame p50/p95 in packed party scene (currently near 160fps/6.25ms GPU-limited). Owner values CPU/GPU efficiency and adjustable quality cost; compare near-equal-budget tier and clearly label when higher fidelity earns measurable extra time. No claims that one texture equals fewer milliseconds before native timing. Keep no default changes.
5. Review only. No source ownership transfer; shared renderer/board/ledger left for integrator/Claude. Actual calibrated optical model diversity of human skin remains future data/asset-specific work.

