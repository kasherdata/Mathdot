# Metal Fresnel correction: research gate (brief 119)

This is an independently runnable numerical reference and renderer design, **not an engine feature yet**. It checks whether the proposed description of actual metal colours is accurate enough before we change the renderer. Run `python3 mathdot/checks/metal-fresnel/check.py` with NumPy.

## Measured optical constants

The original optical constants are from P. B. Johnson and R. W. Christy, *Optical constants of transition metals: Ti, V, Cr, Mn, Fe, Co, Ni, and Pd*, Physical Review B 9 (1974), 5056–5070, [DOI](https://doi.org/10.1103/PhysRevB.9.5056). The included YAML files (Fe, Cr, Ti, Ni) are unmodified public-domain [refractiveindex.info database](https://github.com/polyanskiy/refractiveindex.info-database/tree/main/database/data/main) records, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). See M. N. Polyanskiy, *Refractiveindex.info database of optical constants*, Scientific Data 11 (2024), 94, [DOI](https://doi.org/10.1038/s41597-023-02898-2).

To get an RGB reference, compute unpolarized spectral Fresnel at each angle, then multiply by a neutral illuminant and integrate. This uses the CIE XYZ analytic fits from C. Wyman, P.-P. Sloan and P. Shirley, *Simple Analytic Approximations to the CIE XYZ Color Matching Functions*, JCGT 2(2) (2013), [paper](https://jcgt.org/published/0002/02/01/). The calculation uses approximate D65 samples ([CIE standard illuminant D65](https://doi.org/10.25039/CIE.DS.hjfjmt59)) and 5 nm sampling from 380 to 730 nm; a full wavelength-table comparison may tighten uncertainty. These are errors in linear-RGB reflectance converted to Lab (Delta E76, not Delta E2000), not errors in a finished rendered picture.

## Formula

István Lazányi and László Szirmay-Kalos, *Fresnel Term Approximations for Metals*, WSCG 2005, [paper](https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content#page=1), proposed adding a correction term to Schlick. Naty Hoffman, *Fresnel Equations Considered Harmful*, Eurographics Workshop on Material Appearance Modeling 2019, [DOI](https://doi.org/10.2312/mam.20191305), found the benefits of working with RGB measured reflectance rather than RGB-compressed optical constants and proposed the near-grazing point parameterization. The [OpenPBR specification](https://academysoftwarefoundation.github.io/OpenPBR/index.html#model/microfacetmodel) gives its F82-tint variant and the same correction basis.

For a bare metal, set c = cos(theta), m = 1 - c:

- S(c) = F0 + (1 - F0) * m^5
- a = (S(1/7) - F82) / ((1/7) * (6/7)^6)
- F(c) = S(c) - a * c * m^6

F0 and F82 are linear-RGB reflectance targets. At normal, exactly the measured F0 is returned; at c = 1/7, exactly F82; and at c = 0, white. Clamp reflectance to the physical range [0, 1]. The numeric factors are 17.651384602194792 and 0.46266436603796024, not hand-tuned coefficients.

The test evaluated all incidence angles in 0.05 degree increments:

| Metal | Worst Schlick error | Worst F82 error |
| --- | ---: | ---: |
| Iron | 9.0386 | 0.9310 |
| Chromium | 10.4425 | 1.4734 |
| Titanium | 8.4269 | 0.6506 |
| Nickel | 6.8733 | 0.7046 |

Iron meets the proposed error limit of 1.0. These measurements reproduce the numerical result independently. The exact reference still has colorimetry approximation and sampling uncertainty; do not interpret 0.9310 as a guaranteed accuracy of the final renderer.

## Software fragment-shader check

Run `python3 mathdot/checks/metal-fresnel/check_egl.py` on Linux with NumPy plus EGL and GLES libraries supporting a surfaceless context and RGBA32F framebuffer. It compiles separate baseline and corrected GLSL ES 3.00 fragment variants and reads back all 7,204 float pixels per variant (four measured metals × 1,801 angles). It independently compares the pixels against the CPU curve and measured spectral reference.

On Mesa llvmpipe (LLVM 19.1.7, OpenGL ES 3.2, Mesa 25.0.7), the maximum shader-vs-CPU linear RGB error was 8.47e-7. Iron remained at 9.0386 vs 0.9310 Delta E76 (baseline/corrected); the other three metals reproduced the table above. Thus the actual shader arithmetic passes the numerical iron requirement, not just a Python approximation.

This executes the bare Fresnel term, not Godot's integrated rendering path or physical GPU. It does not test environment, area lights, material serialization, default-off old scenes, or GPU performance. Those remain release gates.

## Where to change Godot

1. **Material and shader API**: Add a new opt-in flag and actual near-grazing color on BaseMaterial3D. Preserve all existing flag numbers/serialization, include the flag in the material key, bind setters, document inspector visibility and color-space conversion. Set a new spatial fragment output and a usage define in all three shader compilers. Without that define, existing shader source/compiled branch must remain unchanged. An ordinary material or old resource must never turn it on implicitly.
2. **Direct punctual lights**: Use the same half-vector cosine as existing GGX in `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` (shared by Forward+ and Mobile) and `drivers/gles3/shaders/scene.glsl` (Compatibility). Pass correction through all omnidirectional, spot and directional wrappers, including separate reflection or contact paths where applicable. Compute the correction from metal base albedo, blend by metallic rather than changing the dielectric lobe. Do not apply to toon/disabled specular, vertex lighting, or the clearcoat lobe. Clearcoated metal base interfacial Fresnel needs a separately stated limitation or model.
3. **Forward+ environment/reflection probes/SSR**: The existing DFG LUT integrates Schlick basis terms A = average(m^5 * visibility) and B = average(visibility). Add C = average(c * m^6 * visibility) using exactly the existing accepted GGX sample weights in `forward_clustered/integrate_dfg.glsl`. The corrected integrated base term is F0 * B + (F90 - F0) * A - a * C. Review multiscattering energy compensation separately; keep existing A/B sampling unchanged for legacy materials. A fourth-channel format such as RGBA16F costs another 64 KiB for a 128x128 image, or use a separate texture only when needed; check format support and old output parity.
4. **Mobile and Compatibility environment**: The two use an analytic environment BRDF fit, not the Forward+ LUT. Add a sufficiently accurate approximation or small 2D texture for C. Preserve the pre-existing analytic A/B path when off. Determine whether the full corrected A/B/C lookup on enabled materials is simpler or more accurate than a hybrid fit. Do not just apply the direct formula at NdotV.
5. **Area lights**: The RD and Compatibility area-light includes use the LTC split-sum table. Their existing two Fresnel weights are not sufficient to reconstruct the new correction moment from arbitrary reflectance. The second LTC image is RGBA32F and the shader currently reads three components: a candidate fourth component could store the additional lobe integral, using the existing table generation convention and parameterization. Validate the LTC approximation and the effects of textured area lights. A simple midpoint-light or view-angle correction is not equivalent.
6. **Vertex path**: Vertex lighting deliberately uses simplified Blinn shading and cannot represent the correct per-pixel GGX Fresnel term. Explicitly document that the new feature requires per-pixel GGX unless a separately validated vertex model is supplied.

The numerical test also integrates the exact same weighting used by Forward+'s current split-sum formula, over 16,384 Hammersley GGX samples at 300 combinations of roughness and view cosine. Replacing the integral C with B * NdotV * (1 - NdotV)^6 (a tempting cheap view-direction approximation) makes the iron reflected coefficient differ by up to 8.9018 Delta E76 from the integrated coefficient (roughness 1, NdotV 0.14). It is not accurate enough to use as a replacement. This is a comparison of single-scattering weights only, not complete environment light or multi-scattering.

## Release gates

- Reproduce the wrong Schlick curve against the measured data (done numerically above).
- Add engine-level tests for API/serialization, shader compile in Forward+, Mobile and Compatibility, default-off equivalence, and metalness interpolation. Use point, spot, directional and area lamps, plus a uniform environment, reflection probe and SSR. Exercise mirror/smooth and medium/rough metal, texture modulation, and disabled/toon/clearcoat cases. Render with fixed exposure and neutral light, measure linear render readback, and compare to the reference including the Fresnel-only scalar test.
- Verify default-off old projects are unchanged before merging; benchmark shader cost and memory separately. Include real GPU tests for all three renderers on available hardware.
- Headless CPU numbers alone cannot establish rendered image accuracy. No shader changes have been made by this probe.
