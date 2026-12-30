# Clustered decals: skip exactly zero-weight companion texture samples

**Research only, actual GPU parity and performance HOLD.** Parent `80acbce3de5f80060be41e9946275293a84d410a`. No engine edits, defaults, PC use or GPU execution. This preserves ordered decal compositing and actual texture masks. Not a threshold or opacity approximation.

## Active source
* [scene_forward_clustered.glsl L1582–1678](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1582-L1678), blob d001bd4c55423da97066524ae892c890f3f6e7e7. Current clustered decal loop filters layer mask and local box, computes fade (including normal fade), calculates projected gradient from previous vertex gradients. For albedo-present decals, samples actual albedo RGBA, modulates, multiplies alpha by fade, mixes albedo by alpha*albedo_mix, then optional normal and ORM maps mix by **alpha**, not albedo_mix. Emission is independent of albedo alpha. Actual shader always samples present companion maps inside accepted decal. Both textureGrad and explicit LOD0 variants.
* [decal_data_inc.glsl](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/decal_data_inc.glsl), blob b1b2e04dc1eb64078167d2bfc2836fae68d78dcb. [texture_storage.cpp L4080–4091](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/texture_storage.cpp#L4080-L4091), blob a5157cbe50aadbb2d6c21d586346056a20323619: R8G8B8A8_UNORM atlas with SRGB view. Valid atlas sample values nonnegative finite. [L4350–4398](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/texture_storage.cpp#L4350-L4398): normal matrix from camera inverse basis and orthonormalized decal transform; modulation srgb_to_linear and distance fade applied to alpha and emission energy. User setters do not validate finite ranges ([decal.cpp](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/scene/3d/decal.cpp)).
* Public [Godot Using decals](https://docs.godotengine.org/en/stable/tutorials/3d/using_decals.html), [Decal class](https://docs.godotengine.org/en/latest/classes/class_decal.html): alpha drives normal/ORM, Albedo Mix 0 is deliberately useful for normal/ORM-only decals (not a skip), emission independent. Public [GLSL textureGrad](https://docs.vulkan.org/glsl/latest/chapters/builtinfunctions.html) uses explicit derivatives; candidate keeps existing projected gradients outside new branches, no implicit-derivative texture added.

## Mathematical guard and candidate alternatives

After original albedo sample, let a=the actual represented modulated and faded decal alpha. If a==0 (only exact zero, either sign), finite normal/ORM sampled values have exactly zero coefficient. Do not infer a==0 from source base texture alpha, because mips/filtering/modulation/fade affect it. **Albedo continues original**, no change to masks, order, source texture sampling, RGB/sRGB handling, LOD, ddx/ddy. Don't use albedo_mix or alpha epsilon.

* **ORM-only**: replace unused sampled ORM RGB by vec3(0), run exact same three mix calls. Source ORM samples nonnegative finite; multiplication by signed zero contributes the same signed zero as dummy positive zero, retaining mix operation/rounding and source pre-existing AO/roughness/metallic. Requires verified finite bounded incoming material fields and source format/sampler; unsupported paths use original sample. Simple candidate `candidate-orm.glsl.txt`, preferred first A/B (least branch cost).
* **Normal**: cannot omit call to normalize. Original normalize(mix(normal,decal_normal,a)) still renormalizes when a==0, even if a normal is slightly nonunit. Instead zero dummy decal normal only when a==0, incoming normal finite and all its abs components≥2^-20 (prefer also normal bounded by valid material contract), nondegenerate finite bounded normal_xform and valid source atlas path certified. Run same mix+normalize. Exact ±0 or tiny components fall back to original fetch/transform to avoid changing signed-zero choices. The value guard avoids sign bit variation at zero and underflow; no normalization behavior change intended. Arbitrary custom shader normals must not be assumed valid/certified.
* **Emission** separate optional experiment: only skip if fade==0 or emission_energy==0, **never albedo alpha alone**. Source samples nonnegative finite RGB. Substitute vec3(0) then preserve original modulate.rgb * energy * fade and additive update so signed-zero behavior stays in expression. Require finite fade/modulation/energy/emission and bounds |modulate|,|energy|≤65536 to prevent prior multiplication overflow in the legacy expression even before a final zero. Negative finite factors are allowed within the validated domain. No fast path on uncertified data. Not skipping addition.

`candidate.glsl.txt` is all three exploratory changes; certification flag p.certified is an isolated fixture placeholder, **not an existing engine uniform or a proposed complete integration**. Need a real validated material/transform/format contract or explicit finite-range tests. Actual setters and custom shader execution can yield out-of-contract values; use original behavior for unknown/unvalidated paths. Additional guard overhead can negate savings. Stated mathematical parity assumes finite bounded actual intermediate values, ideal or separated IEEE F32 arithmetic; compiler/driver may differ. No universal GPU bit claim.

## Host witness and adverse controls

`node witness.mjs`: 200,000 represented source arithmetic cases each under weighted-sum mix and difference-style mix models. Random normalized/slightly nonunit incoming normals, fully signed texture normal transform from finite rotations, random finite ORM and modulate, signed zero and near-transparent alphas. Per mode, 80,000 alpha0, 72,727 normal skips after strict guard, all 80,000 ORM skips, 57,778 independent emission skips; 120,000 nonzero alpha cases unchanged. Across 400,000 cases zero normal/ORM/emission component bit mismatches between candidate and source model. This is CPU source-shaped arithmetic; not actual GPU sampled color.

Deliberately incorrect whole-normal skip (leave prior normal without normalize) differed in 74,285/80,000 zero-alpha cases per model when input length intentionally varies; even nominally normalized F32 values may change under repeated normalize. Additional explicit signed-zero mix controls show 12 cases with two component sign-bit differences when dummy zero used without nonzero-component guard; these are finite arithmetic mix controls, not claims that those synthetic normal vectors were engine-generated. Thus do not replace entire zero-alpha branch by continue.

Synthetic 128×128 authored alpha fields and box-footprint proxy (sizes 1,4,16 via mip proxy0,2,4); 8×4 contiguous blocks estimate coherent subgroup-like skip, no actual GPU wave mapping. For all four maps present, mip2 proxy with valid non-axis normals:

| field | logical sample reduction | fully-skippable block sample reduction |
|---|---:|---:|
| opaque |0%|0%|
| transparent disc |34.46%|32.71%|
| soft disc |27.91%|25.39%|
| checker averaged by mip |0%|0%|
| normal-fade split |37.50%|37.50%|
| depth-fade ramp |25.20%|23.44%|

Logical count baseline four samples per covered decal fragment; emission never skipped merely for transparent disc alpha. Axis-normal stratum refuses normal skips; ORM still eligible where a==0. `results.json` includes all fields, axis flags, mip levels and per-map counts. These mask/box-footprint proxies are **not actual atlas LOD generation, texture hardware sampling, scene prevalence or postprocess timing**. Benefit expected for sparse transparent decals with additional texture maps and coherent zero masks; none for opaque or softened nonzero alpha, and dynamic branching could cost more. A decal with only albedo saves nothing.

## Offline shaderc and next gate

`compile.py` extracts pinned native actual block L1630–1677 and data struct into a fragment wrapper; compiles native, ORM-only and full skip with both explicit LOD and mip gradient variants, opt0 and2. Twelve successful offline compiles. Optimized static results:

| variant | native bytes | ORM-only bytes | full bytes |
|---|---:|---:|---:|
| LOD0 |5260|5568|6852|
| gradients |5468|5776|7060|

Static image sample operations 4 in all versions, dynamic conditional taps skipped only on admitted branch; branch instructions 4→6 (ORM-only) or14 (full). Larger code/branches are adverse cost. Full normal+emission guards may not be worthwhile versus the simpler ORM-only experiment. GPU may hoist or mask reads; actual ISA, registers, wave coherence and render timings needed. Not a complete native renderer compile.

If testing, first native unchanged vs ORM-only actual Forward+ shader and valid authored decals. Real R8/SRGB atlas, transparent vs soft alpha masks, alpha sign, tiny nonzero alpha, Albedo Mix 0, multiple overlapping decals, normal/ORM-only, emission-only behavior, actual mip gradients and nearest/linear project settings, camera movement and normal/depth fade. Compare material outputs and final images bit exact where appropriate. Test full candidate independently with per-fragment finite bound contract and zero/near-zero component fallback, preserve normal renormalization, emission independent. Capture normal vectors and downstream normal encoding, roughness/specular, AO/metallic, emission; signed-zero and hardware contraction may break equality. Instrument candidate admission and shader timestamps under dense real decal scenes, compare actual texture and ALU metrics. Keep original if no verified meaningful GPU savings. No default or engine changes.
