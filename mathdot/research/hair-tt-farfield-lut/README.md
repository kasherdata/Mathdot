# Cheap authored strand TT transmission: analytic cylindrical reference + warped FP16 table

**Research-only Claude handoff, no source/engine changes, no PC or GPU use.** Current public Mathdot source baseline `2d19cc1ad9dba91e749861890afaf864251eeff7`. All data are original synthetic fibers; no private artwork. The target is believable tinted directional backlight for a small hero strand group at roughly the same frame budget, not a wholesale hair renderer replacement.

## Feature/primary references

- [Marschner et al., Light Scattering from Human Hair Fibers, SIGGRAPH 2003](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html): observed surface reflection and transmission/secondary paths from dielectric absorbing cylindrical fibers; establishes the optical distinction from ordinary surface highlights. This experiment derives one smooth circular-cylinder TT component (transmission in and out, no internal reflection), not the full published scattering model.
- [Chiang et al., A Practical and Controllable Hair and Fur Model for Production Path Tracing, Disney](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/): modern near-field fiber transport, high-order paths and roughness. We use far-field, azimuthally averaged fibers and a deliberately simpler Gaussian angular blur; not their full model or source.
- [Epic public shading model overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine) and [Digital Humans hair authoring overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/digital-humans?application_version=4.27): separate colored/white highlights and hair-card-specific controls. Feature benchmark only; no proprietary source read/copied.
- [Unity HDRP official hair material documentation](https://docs.unity.cn/Packages/com.unity.render-pipelines.high-definition%4017.1/manual/hair-master-stack-reference.html): distinguishes approximate cards and physical strand material. Geometry/authored representation matters.

## Actual native baseline and what is compared

Current public `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl`, blob `2449897c99e8b445f24aef0a15e0639c1e0cc0d0`: lines 62–76 anisotropic GGX functions, 178–189 generic transmittance branch, 191–195 rim, 221–248 diffuse/backlight complement; line 248 adds BACKLIGHT times (1/π−diffuse BRDF times N·L), with light and attenuation, and 269–282 selects anisotropic or ordinary GGX surface specular. There is no cylindrical two-interface TT path in this generic light routine. Existing transmittance and SSS are not the tested isolated single-fiber TT distribution.

Isolate the additional *azimuthal TT* component conditional on unit intercepted incident power. The source-informed backlight baseline uses a view-facing perpendicular card normal and the exact Lambert or Burley complement (with best of four roughness values) and fits nonnegative per-channel amplitude to each reference independently. For a strong comparator, also independently fit a periodic Gaussian per channel over 180 widths and amplitudes by least squares to each held-out reference itself. This is deliberately more generous than practical fixed material tuning. The comparison does not claim the total Godot material appearance will numerically differ by these percentages; existing reflection, other lobes, shadow/visibility, roughness parameterization, longitudinal response and albedo differ and are not in this isolated metric.

## Independent optical reference + algebraic candidate

Let T be the unit strand tangent, D the incident propagation direction (negative of conventional light direction to source), V the outgoing direction to camera. Axial absolute cosine μ=|T·D|. This smooth circular-fiber TT lobe applies only on the cone where incident and emergent *propagation* axial components match (longitudinal scattering outside scope).

A 3D explicit geometric path reference samples 262,144 deterministic midpoint impact parameters h uniformly on [−1,1]. It refracts incident ray at entry, intersects cylinder interior ray with exit, refracts into air, computes both unpolarized Fresnel transmissions and Beer absorption along the chord, and accumulates a 4096-bin outgoing azimuth histogram. Circular Gaussian roughness blur conserves discrete DC (FFT). Optical index η=1.55. Color absorption τ_R,G,B represents diameter optical depth, not RGB albedo. No stochastic path sampling variance; finite impact and angular bins remain numerical error.

For circular cross-section and s=√(1−μ²), s_t=√(1−(μ/η)²), effective 2D index e=η s_t/s. Standard Snell relation sin γ_i=e sin γ_t and TT deflection magnitude φ=2(γ_i−γ_t). Setting α=|φ|/2, c=cos α, W=√((e−c)²+sin²α), direct algebra yields

- h=e sin α/W.
- cos γ_i=(e c−1)/W.
- cos γ_t=(e−c)/W.
- dh/dφ=e(e−c)(e c−1)/(2 W³).
- Density for uniform h is 0.5×dh/dφ = e(e−c)(e c−1)/(4W³).

Support e c>1 (else zero). Both interface cosines are ci=s cos γ_i and ct=s_t cos γ_t, and the internal path length in diameter units is cos γ_t/s_t. Multiply density by (1−F(ci,ct,η))² times exp(−τ cos γ_t/s_t), with ordinary unpolarized dielectric Fresnel. This algebraic inverse requires no numerical root inversion and no trigonometric operations given projected-direction dot: c=√((1+cos φ)/2). Not a claim that this known smooth-fiber optical law is novel; our contribution here is the independently verified bounded implementation and warped table experiment.

Blur the azimuth with Gaussian width σ; σ is an authored angular width, **not** direct Godot roughness. Runtime Gauss–Hermite 3/5/9 sample approximations were evaluated, but per-light multiple exponentials are not my recommended game budget. Instead precompute for each authored fixed η, absorption RGB, σ palette group. Bin angle coordinates using half-azimuth u=√((1−cos φ)/2) and axial slope v=(μ/√(1−μ²))/(.95/√(1−.95²)). This removes atan/acos/log from shader lookup and concentrates resolution near important angular features. Store nonnegative RGB density in RGBA16F texture with actual filtering, no mip generation or sRGB conversion, clamp only within tested valid domain. Correct half-texel transform before sampling. Geometry outside μ≤.95 must explicitly fall back, not clamp to model edge. Table generation uses Fourier blur of analytic lobe, not fitted measured assets.

A surface/strand shader still needs original tangent projected directions, a proper separately tested longitudinal factor, visibility/shadowing, projected cross-sectional energy and lobe normalization. Do not blindly use a card normal or multiply by arbitrary coverage several times. This normalized TT density alone is not a complete BSDF. Reallocate existing transmission energy; don't add an unbounded lobe on top of unchanged diffuse/specular.

## Numerical evidence

Run with Python 3, NumPy and Pillow (Pillow display only):

```
python probe.py probe > original-results.json
python probe.py lut > original-lut-results.json
python probe.py fastlut > original-fastlut-results.json
python probe.py smalllut > original-smalllut-results.json
python probe.py ellipse > original-ellipse-results.json
python check_weights.py > original-weight-results.json
python probe.py visual > comparison.svg
```

Example generated material table: `import probe as p; import numpy as np; np.save("tt-table.npy", p.build_table_fast(p.TAUS[1],.1,24,193,"slope"))`. Code and output arrays are research data only. Compact JSON files include column names; compact numeric records are rounded to ten significant digits, scripts regenerate full output.

80 conditions: 5 axial cosines (0,.25,.5,.8,.95), 4 independent synthetic absorption profiles, 4 σ values (.025,.10,.25,.45 rad). All 4 absorption profiles from near-clear grey to dark colored fibers. Reference convergence at 4× samples across 12 narrow-blur cases: worst relative L2 .001675%; analytic unblurred lobe lightly filtered to .004 rad agrees within .02442% worst relative L2 (histogram/bin convergence limits).

| Isolated TT method | Avg relative L2 | Worst relative L2 | Worst RGB integrated energy error |
|---|---:|---:|---:|
| Zero TT | 100% | 100% | 100% |
| Tuned Godot BACKLIGHT-like | 62.652% | 69.975% | 14.234% |
| Oracle-fitted per-channel Gaussian | 2.5416% | 5.0614% | 4.7663% |
| Unblurred analytic | 5.7715% | 23.5712% | <5e−8% |
| 3 Gauss–Hermite taps | .2722% | 2.3431% | <5e−8% |
| 5 taps | .06114% | .48155% | <5e−8% |
| 9 taps | .01352% | .08002% | <5e−8% |

For narrow and moderate angular blur 3 taps may suffice mathematically, but wide .45rad blur needs substantially more. Candidate **table** 128 held-out axial/material/blur combinations per shape; no native shader tests.

| Per authored material FP16 LUT (RGBA16F for storage) | Coordinate mapping | Nominal bytes | Mean rel L2 | Worst rel L2 | Worst integrated RGB energy error |
|---|---|---:|---:|---:|---:|
| 8×65 | slope + half-azimuth | 4,160 | .6424% | 2.4974% | 4.7070% |
| 12×97 | slope + half-azimuth | 9,312 | .2758% | 1.3146% | 2.6101% |
| 16×129 | slope + half-azimuth | 16,512 | .1569% | .6389% | 1.2967% |
| 24×193 | slope + half-azimuth | 37,056 | .0602% | .1834% | .3697% |
| 32×257 | sqrt axial warp + half-azimuth | 65,792 | .0250% | .0588% | .1191% |

Alternative atanh axial/linear azimuth table 16×129: .0824% avg, .2025% worst relative L2, but evaluated log/angle coordinates; useful quality comparison, not preferred runtime. For the direct-math warp we explicitly model binary16 texels then interpolation; actual GPU filtering not assumed. Fixed weight quantization sensitivity 768 held-out variants (six/eight/ten fractional bits) at 16×129 and 24×193: worst 16×129 relative L2 .6563%, 24×193 .2054%, worst RGB energy 1.333% and .3830% respectively. Actual hardware precision/FMA and shader sampling still must be tested.

**Strong negative control**: elliptical smooth cross-sections with identical x-radius and varying perpendicular axis ratio, 60 conditions. Actual 3D reference computes true refraction, chord and possible total internal reflection (TIR); our circular-model approximation fails up to 133.4% relative L2 at ratio .6 (TIR on up to 59.6% of rays), 49.5% at .8, 37.2% at 1.25 and 42.3% at 1.6; ratio 1 control <.000451%. It can overpredict energy more than double at .6. Do **not** infer circularity for real curly/kinky or flattened/elliptic hairs; even ratio .8 is not a validated near-circular domain. Use authored circular strand/fiber-equivalent palette only, and separately validate any approximated hair geometry. Dense dark clumps and layered alpha hair cards have strong multiple scattering/visibility; opacity and strand tangent texture do not determine single-fiber path. They are explicitly unsupported without validated empirical coupling. Retain existing material for these.

![Synthetic transmission composition](comparison.svg)

Synthetic 2D lock-like strand curves with same geometry, ambient and illustrative longitudinal visibility gate; side-by-side backlight, tuned Gaussian, candidate azimuth response. Plot compares independent 3D red-channel reference and 5-point analytic lobe. This is **not** a full physically lit or photorealistic hairstyle, nor a measurement of actual card transparency or diffuse energy. SVG embedded images are display-quantized; measurements use float arrays. Download/open if web viewer restricts embedded data URIs.

## Claude: performance-aware practical quality validation

- The real game is already GPU-limited near 160 fps (~6.25ms per frame). **Favor authored LUT 16×129 or 24×193, not runtime quadrature.** A lookup is nominally one filtered texture sample per eligible light (underlying texel operations/cache dependent) + projected directions/dot and a few scalar sqrt/rsqrt/multiplies, no dynamic exponent, trig or integration. The existing BACKLIGHT complement is a few arithmetic operations; this is not known to be cheaper than stock. Replace existing authored backlight transmission rather than double-add; reuse tangent/light/view normalization already available where possible. No additional full-screen pass, no per-frame LUT regeneration. Reserve actual circular-strand subset and same palette table across compatible materials. Keep unsupported/low-quality tiers unchanged.
- Author contract: strand tangent frame, authenticated circular effective fiber group, fixed absorption/roughness/index palette, explicit longitudinal and projected coverage normalization. Hair cards are a geometry simplification, not literal fibers; prototype only on actual authored strands or isolated wisps where optically calibrated reference supports it, with original cards unchanged. Preserve front-lobe color/shape, alpha clipping/coverage, order, shadows, dark hair readability, face and non-hair material output. Don't promise full Marschner R/TT/TRT; separately measure reflection and high-order transport.
- Test actual stylized hero hair model (same camera/material/geometry), single strand swatches vs path-traced circular cylinder first, close shot with warm/cool backlight moving across grazing angles, front and mixed lights, then full party scene with many characters and shadows. Compare stock, oracle-tuned practical Gaussian, one texture LUT at two resolutions under identical exposure/tonemapping. Capture moving head closeup, rim motion/pixel flicker, TAA off/on, hair shadow/occlusion, noncircular and dense-card negative controls. Inspect clipped subpixel strands, tangent discontinuity, near-axial μ>.95 fallback. Validate RGB energy bounds numerically on real GPU samples, including zero/near-support boundaries and table UV half-texel centers.
- **Equal-frame-budget tier**: alternate warm A/B runs with same scene, game resolution/settings, repeat actual GPU timestamps and frametime p50/p95, number of eligible pixels/lights, shader instructions/cache/texture memory. Quality tier only if it fits existing GPU frame budget without meaningful regression (proposed maximum whole-scene ~0.05ms or <1% of 6.25ms, within measurement stability), or explicitly label and let owner choose a slower quality option. No claim that CPU cost/texture count translates into GPU milliseconds. If overhead is meaningful, limit authored coverage to truly visible hero wisps/closeups or HOLD; do not trade unrelated visual fidelity without A/B evidence. A cheaper ordinary material fallback is an honest outcome. Actual source integration and PC tests belong to Claude/owner, never this research branch.

No engine patch/default change; no direct comparison against Unreal/Unity actual output. 
