# Standard direct-light GGX invariant precomputation

**Review-only per-frame candidate, actual renderer/GPU benefit HOLD.** Pinned `80acbce3de5f80060be41e9946275293a84d410a`. Not a new BRDF or approximation; existing direct-light arithmetic unchanged, only placement. No PC/engine/default changes.

## Actual source

* [scene_forward_lights_inc.glsl L102–315](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl#L102-L315) blob 2449897c99e8b445f24aef0a15e0639c1e0cc0d0. Standard light_compute computes cNdotV at L186–187 and alpha_ggx, f90, Fresnel span L271–298; Burley Lambert alternative view Schlick term L243. Omni wrapper passes fixed material and view L736, spot L938. Light direction, attenuation, size A, light color, specular amount, shadow terms vary per light. D_GGX/V_GGX and Schlick remain unchanged.
* [Forward+ scene shader L2810–2837](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L2810-L2837) blob d001bd4c55423da97066524ae892c890f3f6e7e7; directional uses **normalize(view)**. Local omni and spot calls L2880 and L2941 use view, not that renormalized value; lightmap directional helper L1949 also a separate call. Mobile shader blob a4f1016fbffb0e964599c95cf7642702a58f7f09 ([L2237–2308](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_mobile/scene_forward_mobile.glsl#L2237-L2308)) directional/local use represented view. Confirm exact precision/casts, no blindly shared cache across consumers. [half_inc.glsl](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/half_inc.glsl) blob d1dd3dae7d08c0aacb5f4756e772519ce349265e explicit FP16 vs float macros.
* Scope default GGX direct with Lambert or Burley, standard light code only. Exclude custom LIGHT_CODE_USED, rim/transmission/backlight, clearcoat/anisotropy, F82-active, toon/disabled spec, LTC area, shadow-to-opacity integration until independently reviewed. No change to cluster traversal, shadow and projectors, light masks or additive order. Do not substitute already-computed environmental NdotV (clamp upper1 vs direct max lower only) or environment f90 (50*f0.g vs direct RGB dot). [Forward+ indirect code L2376–2392](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L2376-L2392).
* Public reference [Filament PBR BRDF](https://github.com/google/filament/blob/main/docs/Filament.md.html) cited by existing shader; [SPIRV-Tools LICM documentation](https://github.com/KhronosGroup/SPIRV-Tools/blob/main/include/spirv-tools/optimizer.hpp) supports loop invariant motion, but cannot assume every optimizer applies to these conditional light paths.

## Same typed arithmetic, no reassociation

For fixed material and same actual representation of N,V and f0:
- cNdotV=max(dot(N,V),half(1e-4))
- alpha_ggx=roughness*roughness
- f90=clamp(dot(f0,hvec3(50.0*0.33)),metallic,half(1))
- span=f90−f0
- SchlickFresnel(cNdotV) for Burley view factor

Compute each at exact same half/hvec or float types/order once after material/normal/decal/roughness modifications, before the appropriate accepted standard light loop, pass typed values to helper. Keep original cNdotL, cNdotH, cLdotH, H, D/G/F arithmetic, all light-dependent factors and accumulation order. No algebraic expansion of V_GGX mix denominator, no Fresnel formula change. Use distinct directional view cache where source normalizes view again (could share only view-independent alpha/f90/span); preserve lightmap helper separately. `candidate.glsl.txt` is isolated exact helper replacement used in compile wrapper, not a complete renderer integration.

For accepted standard lights count n with spec active and reused cache, loop operations saved are (n−1) times moved invariant set. One light no source-work reduction; no accepted lights may pay wasted setup. Lambert roughness0, metallic1/Burley diffuse disabled, and attenuation-skipped lights may not need all terms; candidate preheader could run unnecessary operations. Actual cluster ranges and loops often sparse, don't assume dense all lights. Register live ranges may increase. Driver may already perform LICM on final shader despite this offline result.

## Full source-shaped host arithmetic

`node witness.mjs`: direct BRDF modeled separately rounded F32 and explicit half arithmetic (half via Math.f16round), Lambert and Burley. 2,000 finite fragments per precision/diffuse mode, 32 original ordered lights each including normalized directional V vs unmodified local V; random normals, material, light colors/attenuation and A; roughness0 and metallic1 controls. 256,000 lights / 1,536,000 component outputs and ordered accumulated values, zero mismatches between recomputation and correctly separate cached invariants in host model. This is not actual driver dot/normalization/FMA/half behavior or full native lighting.

Adverse one-cache mistake: naive use local-view cNdotV/Schlick for directional even though source renormalizes. In FP32 Lambert, 234/2000 fragments differ in represented NV and 1,805 directional output components differ; Burley260/2000 and2,101. Maximum relative nontrivial output difference ~1.07e−6 (absolute up to .171875 in very large specular contribution, not display-color error). FP16 sample happened to round same local/directional NV (not guarantee). Preserve distinct typed inputs. Environment NdotV/f90 formulas also objectively differ regardless of rounding as noted above.

## Strong compiler control

`compile.py` extracts actual source D_GGX through light_compute (other features disabled) and exact half_inc from pinned repo, adds isolated dynamic loop with storage-buffer light records, attenuation skip, varying material and light input. Local vs normalized directional view, Lambert/Burley, FP32/FP16, native/hoisted, opt0/2: **32 successful isolated shaderc compiles**. Not complete Forward+/Mobile compilation; wrapper no cluster traversal/shadows. `compile-results.json`: SPIR-V parser computes static op counts within structured loop reachable blocks up to merge. At opt2 in all 8 mode pairs **total module bytes/instruction counts same**, but native compiler did not hoist these instructions in wrapper; moved ops found in preheader. Examples loop body:

| path | native→hoisted dots | mul lanes | sub lanes | normalize instructions |
|---|---:|---:|---:|---:|
| FP32 Lambert local |5→3|18→17|5→2|1→1|
| FP32 Lambert directional |5→3|18→17|5→2|2→1|
| FP32 Burley local |5→3|31→27|8→4|1→1|
| FP32 Burley directional |5→3|31→27|8→4|2→1|
| FP16 Lambert local |6→4|17→16|4→1|1→1|
| FP16 Burley local |6→4|30→26|7→3|1→1|

One each max/clamp also moves out of loop. Directional FP16 likewise normalize2→1 where wrapper models full-F32 view normalize then cast (actual Forward+ directional shape; Mobile direct view is local-shape). FP32 Lambert local module bytes3632 both; FP16 Burley local4364 both. Not actual dynamic execution counts inside branches/waves or device ISA; original driver may hoist already, longer live ranges may spill. No actual hardware performance claim.

## Native gate

First measure actual driver baseline including dense local omni/spot lights on same fragment; if optimizer already hoists or negligible, discard. A/B unchanged standard shader and typed per-group cache, actual renderer pipeline variants/FP16/FP32 and specialization/ubershader. Invariant cache creation only for valid material scope; custom/unsupported feature fallback exact source; validate no extra setup cost dominates one-light or zero-light/fully masked cases. Compare GBuffer/material inputs, direct diffuse/specular and final images, tests for directional normalized-view vs local, mixed lights, lightmap branch, roughness0 and near zero, metallic1, extreme grazing, HDR, shade skip, geometric normal vs normal map. Check AMD/NVIDIA ISA counts, spills and registers, timestamps isolated direct-light renderer and full frame on actual dense scene and sparse controls. No user PC request here. Source math exact under same operations, device parity requires actual validation.
