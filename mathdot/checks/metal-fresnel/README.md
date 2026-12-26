# Metal Fresnel correction: opt-in renderer review (brief 119)

This review branch implements the optional metal F82 lobe and preserves the independently runnable original numerical reference. It is not a release or a claim of end-to-end GPU parity. Run `python3 mathdot/checks/metal-fresnel/check.py` with NumPy.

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

## Original design notes

1. **Material and shader API**: Add a new opt-in flag and actual near-grazing color on BaseMaterial3D. Preserve all existing flag numbers/serialization, include the flag in the material key, bind setters, document inspector visibility and color-space conversion. Set a new spatial fragment output and a usage define in all three shader compilers. Without that define, existing shader source/compiled branch must remain unchanged. An ordinary material or old resource must never turn it on implicitly.
2. **Direct punctual lights**: Use the same half-vector cosine as existing GGX in `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` (shared by Forward+ and Mobile) and `drivers/gles3/shaders/scene.glsl` (Compatibility). Pass correction through all omnidirectional, spot and directional wrappers, including separate reflection or contact paths where applicable. Compute the correction from metal base albedo, blend by metallic rather than changing the dielectric lobe. Do not apply to toon/disabled specular, vertex lighting, or the clearcoat lobe. Clearcoated metal base interfacial Fresnel needs a separately stated limitation or model.
3. **Forward+ environment/reflection probes/SSR**: The existing DFG LUT integrates Schlick basis terms A = average(m^5 * visibility) and B = average(visibility). Add C = average(c * m^6 * visibility) using exactly the existing accepted GGX sample weights in `forward_clustered/integrate_dfg.glsl`. The corrected integrated base term is F0 * B + (F90 - F0) * A - a * C. Review multiscattering energy compensation separately; keep existing A/B sampling unchanged for legacy materials. A fourth-channel format such as RGBA16F costs another 64 KiB for a 128x128 image, or use a separate texture only when needed; check format support and old output parity.
4. **Mobile and Compatibility environment**: The two use an analytic environment BRDF fit, not the Forward+ LUT. Add a sufficiently accurate approximation or small 2D texture for C. Preserve the pre-existing analytic A/B path when off. Determine whether the full corrected A/B/C lookup on enabled materials is simpler or more accurate than a hybrid fit. Do not just apply the direct formula at NdotV.
5. **Area lights**: The RD and Compatibility area-light includes use the LTC split-sum table. Their existing two Fresnel weights are not sufficient to reconstruct the new correction moment from arbitrary reflectance. The second LTC image is RGBA32F and the shader currently reads three components: a candidate fourth component could store the additional lobe integral, using the existing table generation convention and parameterization. Validate the LTC approximation and the effects of textured area lights. A simple midpoint-light or view-angle correction is not equivalent.
6. **Vertex path**: Vertex lighting deliberately uses simplified Blinn shading and cannot represent the correct per-pixel GGX Fresnel term. Explicitly document that the new feature requires per-pixel GGX unless a separately validated vertex model is supplied.

The numerical test also integrates the exact same weighting used by Forward+'s current split-sum formula, over 16,384 Hammersley GGX samples at 300 combinations of roughness and view cosine. Replacing the integral C with B * NdotV * (1 - NdotV)^6 (a tempting cheap view-direction approximation) makes the iron reflected coefficient differ by up to 8.9018 Delta E76 from the integrated coefficient (roughness 1, NdotV 0.14). It is not accurate enough to use as a replacement. This is a comparison of single-scattering weights only, not complete environment light or multi-scattering.

## Implemented review branch

- Enable **Metallic → F82 Enabled** on a StandardMaterial3D or ORMMaterial3D and set **F82 Color**. Existing resources default to off. For a measured bare metal, set metallic to 1.0, use the measured F0 as the albedo and F82 as the edge color. Both material colors are sRGB-encoded inspector colors: for iron, `Color(0.529, 0.513, 0.494).linear_to_srgb()` and `Color(0.572, 0.567, 0.584).linear_to_srgb()` are approximate measured inputs. In a spatial ShaderMaterial, write `METAL_F82` in fragment code in the same color space as ALBEDO (linear in RD; sRGB in Compatibility). If not assigned to a nonnegative RGB color, it uses the legacy result.
- The punctual-light path changes the existing half-vector Fresnel term, not the view cosine. A conservative analytic clamp on the polynomial coefficient bounds the entire angular curve to [0,1] without making the integrated approximation inconsistent. Metalness weights the correction; dielectric F0 remains the old value. Values of zero metalness leave the original path unchanged. No default material shader uniform or usage define is generated unless enabled.
- Per-pixel GGX only. Clearcoat, custom light(), unshaded, toon diffuse/specular, disabled specular and vertex lighting intentionally keep the old model. Clearcoated surfaces need a separate interfacial model.
- Environment: a generated 128×128 lookup integrates all three moments (A, B, C) independently using the weighting and Hammersley GGX sampling of the existing Forward+ integration. A and B blend from the legacy result as metalness increases; C is the actual integrated F82 basis. Forward+ retains its F0-based approximate multiscattering correction with the blended B weight. This does **not** implement exact F82 multiscattering or a new rough reflection prefilter.
- Area: the original LTC1 lobe shape and LTC2 RGB values are unchanged; a separately integrated C amplitude uses the original Heitz/Hill correlated-Smith fit grid, A/B preservation and conservative C bounds. Original engine sampling coordinates (including its approximate acos parameterization) are unchanged. This is an LTC amplitude approximation; it is not a new Fresnel-dependent lobe fit nor an exact finite-area integral.
- All three renderers use the existing LTC2 texture binding. The atlas is 128×256 RGBA32F, with the exact old 64×64 RGB block at its original scale and C in its formerly unused fourth component. The environment grid occupies rows 128–255. Extra cost is 448 KiB per resident atlas, even when no material opts in; no extra texture unit is required. The old RGB block is preserved byte for byte, and coordinate rescaling clamps at the original texel centers.

### Reproducible checks

`python3 mathdot/checks/metal-fresnel/make_f82_lut.py --old-ltc servers/rendering/storage/ltc/ltc_lut2.dds --output /tmp/metal_f82_moments.bin.zlib` regenerates the compressed moments (NumPy). The independent 65,536-sample integration validation over 802 roughness/view combinations measured max environment iron coefficient Delta E76 0.5716 and 95th percentile 0.0828. Absolute max A/B/C errors were 0.010981/0.010961/0.000191. The area A/B reference agrees with the old fitted moments with mean errors 0.000051/0.001705; this is only a consistency check, not a measured finite-area-lobe error. Inspect the script options before replacing the committed table.

`python3 mathdot/checks/metal-fresnel/check_integration_egl.py` executes the actual shared engine GLSL and packed atlas against an independent CPU comparison. Mesa llvmpipe read back 10,240 RGBA32F pixels: old/new LTC RGB sampling matched exactly in the 1,024 sampled UVs, the original 49,152 RGB bytes were identical, and direct/environment/area RGB errors were below 3e-7. Zero-metal and negative-sentinel outputs were identical; the fractional-metalness, non-unit legacy F90 checks also agreed with the CPU formula. This does not run the Godot renderer.

`python3 mathdot/checks/metal-fresnel/check_renderer_glsl.py /path/to/glslangValidator` uses the engine's own shader include builders; SCons must be on the Python path. glslang 15.2 linked 38 representative actual scene vertex/fragment variants: default on and off, clearcoat/vertex/toon/unshaded/specular-disabled fallback modes, depth/material, lightmap, motion vectors, mobile explicit FP16, Forward+ separate specular and Compatibility additive/environment-only configurations. RD variants compile Vulkan SPIR-V; GLES variants link GLSL ES 3.00. This is offline compilation, not GPU driver rendering or exhaustive specialization coverage.

Run the native API/resource/ShaderCompiler tests with a Mathdot editor build: `godot --headless --test --test-case="*MetalF82*"`. The GDScript-facing API regression is `godot --headless --path mathdot/checks/metal-fresnel/render_probe --script api_probe.gd`. Official Godot 4.8 stable 6b1d9928d correctly failed that regression with exit 2 (missing opt-in API); that API red test is separate from the measured Schlick accuracy defect above.

### Native build and regression outcome

A complete Linux editor/test build of the renderer integration succeeded in 21m06s with SCons `platform=linuxbsd target=editor tests=yes optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=yes opengl3=yes -j5`. Both renderer backends were compiled; tests use the dummy renderer because this environment has no working graphical display. Focused F82 C++ cases were 3/3 (36 assertions), and the GDScript API regression was 10/10. The complete fork/Mathdot set was 162/162 (1,032,184 assertions); remaining selected engine tests were 1,447/1,447 (531,722 assertions). Combined: 1,609 passes and 1,563,906 assertions, excluding six Unix-domain-socket tests unavailable in the environment and three tests skipped by the suite.

An initial non-fork run with noncanonical XDG paths (containing `..`) caused three cache/log/scene test failures. The same seven failed assertions reproduced on the preceding build; both builds passed all three cases after canonicalizing the paths, and the new full non-fork rerun then passed. No unrelated engine changes were needed. Set XDG cache/data/config to existing absolute canonical directories when running these tests. These results verify compilation and native API behavior, not physical-device rendering.

### Real-engine visual fixture (requires a graphical build and display)

The self-contained project in `render_probe/` draws an iron sphere at roughness 0.15 and 0.65 under each of directional, omni, spot, area, and environment light. It captures off, off-with-a-changed-edge-color, and on, saving PNGs and reporting max RGB difference and number of changed pixels. It rejects dummy/headless rendering rather than mistaking an empty screenshot for success. Example, from repository root:

```sh
godot --path mathdot/checks/metal-fresnel/render_probe --script probe.gd --rendering-method forward_plus
godot --path mathdot/checks/metal-fresnel/render_probe --script probe.gd --rendering-method mobile
godot --path mathdot/checks/metal-fresnel/render_probe --script probe.gd --rendering-method gl_compatibility
```

Set `MATHDOT_F82_OUTPUT` to an output directory if desired. The default-off tolerance is one SDR quantization step, and an enabled effect must be visible in each scene. This is a smoke fixture, not the measured-reflectance accuracy test; a comparison against an official Godot 4.8 build and HDR linear image truth, reflection probe/SSR and textured area cases are still required. This script passed GDScript parsing and explicitly rejected the dummy renderer; the actual graphical run has not been performed.

## Release gates

- Reproduce the wrong Schlick curve against the measured data (done numerically above).
- Add engine-level tests for API/serialization, shader compile in Forward+, Mobile and Compatibility, default-off equivalence, and metalness interpolation. Use point, spot, directional and area lamps, plus a uniform environment, reflection probe and SSR. Exercise mirror/smooth and medium/rough metal, texture modulation, and disabled/toon/clearcoat cases. Render with fixed exposure and neutral light, measure linear render readback, and compare to the reference including the Fresnel-only scalar test.
- Verify default-off old projects are unchanged before merging; benchmark shader cost and memory separately. Include real GPU tests for all three renderers on available hardware.
- Remaining: actual engine rendered output, physical-device and old-project image parity, textured area-light scenes, and runtime performance. Software-helper readbacks and offline shader linking cannot establish those results.
