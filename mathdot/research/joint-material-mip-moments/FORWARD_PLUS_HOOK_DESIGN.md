# Authored binary material coverage in Forward+ — HOLD design

**Research design only, not an implementation or a full-pipeline result.** Audited Mathdot base: `aa6cc2832665e24c6793a1aba6980add43378853`. The accepted coverage helper and standalone Radeon experiments establish fractional-mask sampling and material-coefficient arithmetic, not an end-to-end native material improvement. No verified eligible authored production workload has established a benefit from a new renderer hook. Keep the existing coverage helper; do not implement or merge the full pipeline until an authored binary palette is available and independently validated. No private workload details are included here.

This is an application of established nonlinear filtering and moment ideas using Mathdot's native shader formulas, not a claim of a new BRDF. See the companion [joint-material-mip-moments research](README.md), its primary references, reproducible mathematical fixtures and counterexamples. Preserve their prior R8 and sRGB negative controls; the sampling helper is optional and does not alter general texture import.

## 1. Why a custom light shader alone does not solve the full pipeline

- `servers/rendering/shader_types.cpp:151–157,195–196,208–235` exposes ordinary material outputs and custom-light inputs, but no actual native DFG, energy compensation, or getter for the sampled scene reflection radiance.
- Custom `light()` replaces native direct evaluation: `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:122–176`. Its diffuse output is still multiplied later by ALBEDO and (1−METALLIC): `servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl:3193–3201`.
- A custom light shader can reproduce direct lighting using its own LUT, palette and premultiplied diffuse, but built-in environment shading remains mismatched. Fragment RADIANCE/IRRADIANCE are overrides blended before native DFG (`scene_forward_clustered.glsl:1770,1795`), not readable scene-probe values or bypasses of native Fresnel.
- An unshaded, self-contained material can own its lighting and cubemap data, but that is not equivalent to preserving native scene lights/probes/environment behavior.

Therefore a small, explicitly authored Forward+ hook is the design candidate, rather than promising correctness with a custom light shader alone.

## 2. Proposed interface (not implemented)

One opt-in fragment output `MATHDOT_BINARY_MATERIAL`, conceptually mat4:

- Column 0: palette 0 linear RGB and metallic.
- Column 1: palette 1 linear RGB and metallic.
- Column 2: fractional coverage p, specular 0, specular 1, activation marker=1.
- Column 3: reserved zero.

Default mat4(0) means no hook. Author explicitly assigns the output and writes ordinary averaged ALBEDO/METALLIC/SPECULAR and shared ROUGHNESS as the portable fallback. This uses one existing linear mask, optionally sampled with MathdotCoverageMask's precise helper; no added texture channels, global setting or default material edits. All palette RGB, metallic, specular and mask values in [0,1], linear color space.

Parser builtin near `servers/rendering/shader_types.cpp:151–157`; compiler rename/one usage define near `servers/rendering/renderer_rd/forward_clustered/scene_shader_forward_clustered.cpp:765–771,826–846`; conditional local variable near `scene_forward_clustered.glsl:1204–1232`. A single matrix output keeps a common local default even in ordinary capture/depth variants. Cross-backend parse/compile needs explicit attention: Mobile and GLES would need identifier mappings and an unused local matrix so the same authored shader compiles and uses its ordinary fallback, rather than an unknown GLSL identifier. Existing METAL_F82 precedent: `servers/rendering/renderer_rd/forward_mobile/scene_shader_forward_mobile.cpp:694,755`; `servers/rendering/renderer_rd/shaders/forward_mobile/scene_forward_mobile.glsl:1118–1119`; `drivers/gles3/storage/material_storage.cpp:1319,1380`; `drivers/gles3/shaders/scene.glsl:2281–2282`. This proposal does not add mixture shading to other backends.

Fallback parity means the same authored shader with the hook inactive under the same render modes. It does **not** mean the new authored material automatically equals any arbitrary old material. In particular, an authored shader's explicit specular-occlusion render mode is part of its fallback semantics. This interface does not automatically prove material parameter constancy across a footprint.

## 3. Common-roughness coefficients and required native shader sites

For two known materials with a linear coverage p, E denotes (1−p) times material 0 plus p times material 1. Let Df=E[(1−metallic)albedo], M1=E[F0], M2=E[F0²], fd/fe=E[F90direct/environment], Cd/Ce=E[F0*F90direct/environment]. All vector products componentwise.

Native F0 is defined in `scene_forward_lights_inc.glsl:83–88`; direct F90 at :290 and environment F90 at `scene_forward_clustered.glsl:2382` differ. Derive each class with the same native conventions, accumulate moments high precision. For actual native DFG coefficients A/B and K=1/B−1 (K=0 when ambient is disabled), precompute:

- E0=M1+K*M2.
- Ed=fd+K*Cd.
- Ee=fe+K*Ce.

The same geometry, normal, roughness, visibility and illumination factors must be shared. Only material-coefficient arithmetic changes.

**Activation point.** Fragment user code at `scene_forward_clustered.glsl:1334`. Decals processed :1565–1684, common geometric roughness limiter :1690–1705. Validate marker, all finite bounds and roughness >=.06 after limiter and before lighting. Keep ordinary ALBEDO/metallic/specular untouched for fallback/capture/GBuffer. On eligible ambient-enabled pixels sample actual native DFG early after limiter, validate finite 0<=A<=B and B>0 before any diffuse/ambient substitution, cache to reuse at :2377. Same normal/view/roughness thereafter; no extra DFG sample on accepted path. Rejected pixels retain ordinary evaluation; do not decide fallback after ambient diffuse has been recolored.

**Direct.** In `scene_forward_lights_inc.glsl:295`, active direct coefficient becomes mix(E0, Ed, t) where t is native Schlick Fresnel, replacing only energy_compensation*F. Preserve D/G/NdotL and existing light intensity/visibility/shadow attenuation. Pass a conditionally compiled moment/endpoint payload through light_compute :102, omni :470/:736, spot :771/:938, area :962 and clustered call sites :1949/:2816/:2880/:2941/:3002. Early lightmap fake specular :1949 runs before DFG and ordinarily has K=0; the MVP rejects GI/lightmaps anyway. No extra register payload in non-opt-in variants if compile guards are correctly applied.

**Area.** Native LTC at `scene_forward_lights_inc.glsl:1151–1155,1315–1316` is separately linear in F0/F90 without the energy_compensation used by ordinary direct light. Its active area coefficient is ltcx*M1+ltcy*(fd−M1), no K. Same roughness/LTC shading, light color and attenuation. This is not the mixed-roughness case.

**Environment.** At `scene_forward_clustered.glsl:2377–2392`, replace native F0-dependent coefficient only, using A*Ee+(B−A)*E0. Native shared reflection sky/probe radiance lookup remains unchanged. Common roughness is essential; distinct roughness needs per-class radiance samples and independent lobes.

**Diffuse.** Keep ordinary material variables for other consumers. Use Df at ambient albedo multiplication :2308 and final diffuse albedo multiplication :3193, skipping final (1−metallic) multipliers :3199–3201 only when active. SSIL albedo :2317 would need the same treatment if explicitly supported later; MVP rejects it. Native diffuse branch metallic<1 in `scene_forward_lights_inc.glsl:221,1280` must permit active moment diffuse (both-metal Df=0). Do not globally repurpose albedo/metallic or premultiply twice. Exact mathematical coefficients do not imply bitwise RGB identity under native half/float arithmetic.

## 4. Fail-closed minimum scope

First implementation candidate would be lit opaque Forward+ normal color pass only; explicit specular_schlick_ggx, diffuse_lambert, specular_occlusion_disabled. Native specular occlusion is metallic-dependent at `scene_forward_clustered.glsl:2301–2305`; forcing it off is an author requirement, not a silent engine-wide change. Lambert has no distinct macro in the existing compiler, so require absence of DIFFUSE_BURLEY/LAMBERT_WRAP/TOON; see `scene_shader_forward_clustered.cpp:897–911`.

Reject MODE_RENDER_DEPTH, MODE_UNSHADED, MODE_SEPARATE_SPECULAR, USE_VERTEX_LIGHTING, LIGHT_CODE_USED, alpha/transparency/alpha-scissor/discard, clearcoat, F82, anisotropy, SSS/transmittance, rim/backlight, AO, normal/bent-normal map, custom RADIANCE/IRRADIANCE. ShaderData metadata `scene_shader_forward_clustered.cpp:125–147,201–210,247,254–259` tracks opacity/blend/read-screen flags; conditional eligibility define can be derived before version_set_code :234 for shaders explicitly using the new output. Blend flags are calculated later in existing code; derive the correct blend mode safely, do not assume alpha=1 proves opaque variant. Do not alter ordinary shaders' defines. F82 explicit usage precedent in `servers/rendering/storage/metal_f82_inc.glsl:5–6`.

Runtime fallback if invalid marker/ranges, shared roughness below the minimum, actual overlapping decal (`scene_forward_clustered.glsl:1611–1640`), relevant screen-space SSAO/SSIL/SSR flags, instance GI/lightmap flags (`servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered_inc.glsl:196–212`). Conservative first scope excludes decal-affected pixels; hard fallback at a decal fade can produce a visible transition, so select assets with no decals. Require no GI contribution/GI_MODE_DISABLED by author contract; captures use ordinary fallback and this design makes no claim of exact secondary light transport. No SSR/SSIL/SSAO, GI/lightmap/capture, separate specular buffer, per-class AO, clearcoat/F82, normals/horizon effects, or variable roughness in this minimum scope. Unsupported backend or shader uses ordinary material outputs.

Do not use this mode with arbitrary material blend maps, layered coatings or heterogeneous geometry. Separate roughness authored classes can later use two independent BRDF/DFG/radiance evaluations; a single averaged roughness is not the model. Precise RH sampling remains an optional asset helper, not auto-applied to general texture imports.

## 5. Required independent native validation before promotion

1. Controlled HDR scene, same geometry and visibility with two ordinary palette reference quads, candidate quads at p=0,1,0.25,0.5,0.75 and an authored binary pattern. Independent oracle is linear outgoing radiance (1−p)*reference0+p*reference1 before tonemapping, not arithmetic mean of gamma-encoded screenshot pixels. Use linear HDR data or calibrated unclipped test controls.
2. Dark low-F90 and bright colored metal/dielectric palettes, roughness .06/.15/.4/.9, normal/grazing angles. Separate tests directional, omni, spot, area, white and nonuniform sky/reflection probe, combined lights/environment and shadow attenuation.
3. Endpoint parity and ordinary-off unchanged. Native safe-radial vs warped DFG options, invalid input guards, excluded features, alpha/vertex/unlit/depth/capture variants, Mobile/GLES fallback and shader-cache variants. Confirm with test instrumentation that actual native branch is active; merely setting a shader parameter is not proof. Compare in declared numeric tolerance and record worst cases.
4. Eligible real authored binary palette against supersampled per-class radiance reference, camera motion, minification, same workload. Record GPU time, shader/register pressure, texture memory, startup/compilation, no validation warnings. A standalone compute pass or one taste screenshot is not a frame-level win.
5. Keep the design HOLD unless a genuine authored workload and independent native GPU validation justify the added renderer API and complexity.
