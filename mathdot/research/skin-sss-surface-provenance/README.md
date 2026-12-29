# Skin diffuse-scattering boundary isolation — CPU research handoff

**Status: candidate for Claude GPU A/B; do not merge runtime code yet.** This is an original synthetic filter study, not a native GPU result or proof of photorealism. CPU only, no owner's PC and no private assets. The exact reviewed Mathdot base is `2d19cc1ad9dba91e749861890afaf864251eeff7`. All files here are research only.

## Why characters benefit

Close-up skin should soften diffuse shadow boundaries while preserving surface identity and specular highlights. A bright hand passing in front of a shaded face, overlapping noses/cheeks, or two SSS-rendered characters standing close together can introduce colored bleed unrelated to light transport if adjacent screen pixels are averaged indiscriminately. Existing high-quality character rendering literature provides motivation:
- [Epic public Subsurface Profile overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/subsurface-profile-shading-model-in-unreal-engine): screen-space diffusion with authorable scattering distance and color. This is a feature benchmark only, not an implementation source.
- [Jimenez et al., Separable Subsurface Scattering, EGSR 2015](https://www.iryoku.com/separable-sss/): separable filtering is the relevant published family; profile accuracy and two-pass tradeoffs.
- [Burley, Extending the Disney BRDF to a BSDF with Integrated Subsurface Scattering, SIGGRAPH 2015](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf): thin/curved surfaces and cavities limit flat semi-infinite diffusion approximations. This work **does not** implement Burley diffusion, change profile kernels, or copy an external engine.

## Actual baseline reviewed

`servers/rendering/renderer_rd/shaders/effects/subsurface_scattering.glsl` blob `553637dc4fe14444779f7d05853fde92515d339a`. The high-quality skin branch uses 25 sample separable RGB weights/offsets (lines 10–40). The neighbor sampler and mask break (lines 109–130) sample color/alpha only, stop when interpolated absolute alpha is less than 0.001, and accumulate RGB weights. Linear center depth determines step (151–167); neighboring sample depth, geometry normal and identity are not compared. Each pass divides by accumulated per-channel weights (175–185). Sign determines whether the center uses skin or generic profile; neighboring sign/profile equality is not tested. This review uses the public Mathdot/Godot shader's existing numeric weights, not third-party code.

## Candidate

For each candidate contributing *texel*, not an already-bilinearly blended color, compare its original geometric metadata to the **center** before adding it to the RGB weighted sum in either pass:

1. Require same explicit compatible diffusion group/profile; for extra geometry separation use per-instance ID/provenance where known (material ID alone is not proof of physical continuity).
2. Reconstruct original view-space positions P and Q from the depth buffer. With geometric normal n at P, tangent-plane separation is |n·(Q−P)|. Accept only when separation is consistent with a local curvature envelope and finite precision uncertainty. Also compare geometric normals. Do not use normal-mapped pore detail as the geometric normal. In the orthographic synthetic height chart this becomes |z(Q)−z(P)−∇z(P)·(Q−P)|, with tolerance 0.35 + 0.018·r² millimetres (r in pixels). This illustrative threshold is **not** a production parameter. A physical bound would scale with tangent distance in world units: small local tangent displacement t, curvature bound K, plus projection/normal/depth uncertainty, require |n·(Q−P)| ≤ (K/2)||t||² + uncertainty. This is a sufficient residual envelope only when curvature and chart assumptions are established; passing it is not proof of object connectivity.
3. Multiply the original kernel weight by accepted bilinear texel fraction, sum, then renormalize per channel. Use original depth/provenance in both passes. Do not let first-pass mixture overwrite metadata. Leave unsupported profiles and non-diffuse channels untouched; at unresolved contact a conservative fallback or explicit authoring group is required.

The synthetic comparison keeps the existing kernel exactly. Case-specific projection, actual texture samplers, FP16 boundaries, profile packing and native GPU validation are **not modeled**.

## Reproduction

Python 3 + NumPy; Pillow only for display. Run in a disposable checkout or copy:
```
python probe.py > generated-results.json
python tune.py > generated-sweep.json
python visual.py > comparison.svg
```

The primary 90 conditions use two-pass 64×64 synthetic diffuse charts, 3 subpixel contour phases and 3 sample scales per scenario. Continuous tilted/curved skin, discontinuous flat, fold and oval overlaps, near-contact, coplanar separate subjects, narrow non-SSS slit, constant-source energy control. High contrast cast shadow and subtle high-frequency input variation. The reference is a **same-kernel, per-texel known synthetic surface membership oracle**, not path-traced skin or a claim about optical transport. Independent original JavaScript trial on 81 non-constant cases (before normal gate) corroborated main values. The published vectorized version checks geometry-normal compatibility (dot ≥ .9; explicit analytic geometric normal) and seven cutoff values for a depth+normal comparator.

![Synthetic diffuse comparison](comparison.svg)

Display is sRGB converted, enlarged nearest-neighbor crop; no measurement is performed on display-quantized data. Open/download the SVG if the host restricts embedded data URI image display. Source and reproduction are included.

## Results

Maximum absolute linear RGB error over all nine cases per scenario, against the synthetic oracle:

| Scenario | Existing 25-tap | 1.25mm depth + normal | Tangent plane + object ID |
|---|---:|---:|---:|
| Continuous flat | 0 | .022804 | 0 |
| Continuous slanted | 0 | .094589 | 0 |
| Continuous curved | 0 | .062732 | 0 |
| Different objects, 8mm gap | .159549 | .033362 | 0 |
| Same-object fold, 8mm | .257465 | .070176 | 0 |
| Same-object oval, 5mm | .295125 | .062134 | .003082 |
| Same-object near contact, .1mm | .159549 | .135890 | .159549 |
| Coplanar different object | .159549 | .141513 | 0 |
| Narrow mask slit | .058500 | .033389 | 0 |
| Constant field | 0 | ≤7e−16 | 0 |

The oval worst-case error is 98.96% lower than existing filter; corresponding mean RMSE across nine cases drops .020067 → .00011687 (99.42%). Continuous curved/slanted profiles remain unchanged for the proposed selector, unlike fixed depth threshold. Normal+depth threshold tuning across .25, .5, 1.25, 2.5, 4, 8, 16mm demonstrates trade-off (see `depth-threshold-sweep.json`): at 16mm, sloped-control max error drops to .00104, but same-object fold and oval errors rise to .23870 and .28733; at 2.5mm, slope still .05078 and fold/oval .02121/.03555. This is not exhaustive bilateral parameter optimization. Near-contact identical-normal same-object visibility is fundamentally ambiguous with these GBuffer observables; the candidate fails the case and cannot certify it. Different profile/material and temporal/depth precision remain untested.

## Concrete Claude GPU acceptance plan

1. Implement as optional research toggle with no default change. Instrument exact channels: keep existing full SSS source, depth and per-pass profiles; separate specular or confirm existing buffer already excludes it. Trace each accepted/rejected texel. Test real baseline sampler configuration and per-pass order. If no source of geometric normals and stable ownership/profiles exists, pause integration rather than silently substitute normal map or interpolate object IDs.
2. Render paired actual close-up character (existing stylized hero with skin/ears/hair/clothing) under hard rim and soft frontal lights; same camera and animation; moving hand near cheek; two characters cross; touching lips or folded skin near occlusion, painted freckles and cheek highlights. Use exposure-locked captures and masks. Add continuous face rotated at grazing angles; split subpixel contour motion with TAA off/on. Add no-SSS skin-adjacent material, transparent hair, eyes and cloth negative controls.
3. Thin ears/nose and wax-like materials: **separate** intended transmission/backscattering from unintended cross-screen diffuse bleed. Existing model treats distinct visible charts as non-mixing; it is not a valid oracle for genuine through-thickness transport. A thin ear may legitimately transmit red light between opposing surfaces; preserve existing authored transmittance, compare against offline path-traced or artist-approved thickness reference, and never infer through-skin transport from screen adjacency. Preserve specular intensity/shape, alpha, eye reflections and all non-SSS pixels.
4. Compare to stock, tuned normal/depth-only and selector+ID variants at same resolution, profile and exposure. Before promotion, baseline-normalized linear RGB leakage metric over known subject masks, legitimate diffusion profile width, edge color discontinuity, temporal variation under motion, ear silhouette/backlight appearance. Audit GPU timestamps, VRAM, dynamic SSS pixel coverage and heavy scene (many characters). No universal automatic mode from these synthetic data.
5. Cost: existing filter nominal 25 color samples per pass + center depth (early mask breaks), two passes. Explicit membership of the two 1D bilinear texels can mean up to 48 constituent texel taps + center per pass, plus depth/geometric normal/provenance reads; do not hide that cost. Use tile regions whose original IDs/depth intervals and curvature envelopes are certified wholly compatible for existing inexpensive filter, selective explicit masking only near potential discontinuities. That optimization is an untested hypothesis. Qualitative benefit must justify cost; use actual GPU timestamps rather than counting conceptual operations as milliseconds.

No source patch, no PC use, no automatic decision about runtime. 
