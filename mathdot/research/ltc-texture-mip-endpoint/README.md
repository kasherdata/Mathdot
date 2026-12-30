# Textured area-light LTC mip endpoints: selected integer-LOD fetch only

**Review-only candidate, GPU equality/timing HOLD.** Pinned main `80acbce3de5f80060be41e9946275293a84d410a`. No renderer code/default change. This does not modify LTC integral, Fresnel, light visibility, clearcoat or area-light geometry.

## Source
* [area_lights_inc.glsl L13–23](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/area_lights_inc.glsl#L13-L23), blob 208ebf2a28ab99db108344ea113e20bbc57b5300. fetch_ltc_lod samples same UV at two nominal integer LODs, mixes all RGBA then premultiplies. [L96–134](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/area_lights_inc.glsl#L96-L134) builds approximate form-factor UV and LOD, clamps to maximum mip on degenerate-small form factor.
* [scene_forward_lights_inc.glsl L1132–1153](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl#L1132-L1153), actual per-fragment textured diffuse and specular LOD calls (also other features reuse helper; not necessary to alter them).
* [texture_storage.cpp L3621–3631](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/texture_storage.cpp#L3621-L3631), blob a5157cbe50aadbb2d6c21d586346056a20323619: atlas R8G8B8A8_UNORM, thus finite nonnegative sampled values for valid texture coordinates/sampler. [texture_storage.h L257–281](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/texture_storage.h#L257-L281) default atlas 8 levels. [light_storage.cpp L1159](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/light_storage.cpp#L1159), blob c03644f24ff3d729179e580ac640a9be3b9fbe69: M=min(floor(log2(max(min(texture width,height),1))),atlas level count)-1. Actual M may be -1 or zero for small textures; do not change the existing low/high expressions or infer a new clamp.
* [material_storage.cpp L2701–2735](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/storage_rd/material_storage.cpp#L2701-L2735), blob 05f9d8841ad3cca42a6566d535a2dff897c4f528: linear mag/min, mip filter selected from project nearest setting; sampler bias configured. Explicit LOD's effective bias semantics must be checked per backend. Endpoint candidate keeps the same sampler and selected original requested LOD under every setting. No full single-trilinear assumption.
* Public foundational technique: [Heitz, Dupuy, Hill and Neubelt, Real-Time Polygonal-Light Shading with Linearly Transformed Cosines, 2016](https://eheitzresearch.wordpress.com/415-2/). Public [Vulkan sampling spec](https://docs.vulkan.org/spec/latest/chapters/textures.html): hardware linear mip fraction can be quantized to mipmap precision, nearest mode picks one level. We retain the existing manual interpolation in non-endpoint cases.

## Candidate

Original computes lo, hi and t=hi-clamp(lod,hi−1,hi), then C=mix(C_hi,C_lo,t), return C.rgb*C.a. At t=0 or t=1, one of the two finite sampled values has coefficient exactly zero. Therefore mathematically the chosen original sample alone produces same RGBA; preserve original premultiplication. In the slow path, retain exact original sample arguments and mix. `candidate.glsl.txt` has one unconditional fetch at (t==0?hi:lo), plus second original high fetch/mix only if t!=0 and t!=1. Endpoint high/low conditions share a single dynamically selected LOD, so waves with mixed endpoint types need not take separate branches. Same original UV, sampler, LODs, low/high calculation, mip clamping, atlas texel values, alpha treatment, and all nonendpoint math. Unsupported invalid inputs not claimed; no silent clamping.

Exact-real result follows because (1−t)C_hi+t C_lo at t=0/1 reduces to a single finite RGBA value. Separate rounded F32 product/add model likewise because adding zero and multiplying by one are exact here. **Not universal driver bit equality**: if lowered as C_hi+(C_lo−C_hi)t with intermediate rounding, the t=1 endpoint may differ by tiny rounding, see adverse witness. Native GPU image validation is mandatory.

## Why endpoint saturation can be common

For the transformed planar quadrilateral L in source L115–131, let n=(L1−L0)×(L3−L0), A=||n||>0 (area of adjacent edge parallelogram), D=|L0⋅n|/A (distance of its plane from origin). Then

    |L0⋅n| / (n⋅n)^0.75 = D / sqrt(A),
    lod = log_3(2048 D/sqrt(A)).

This is a real-arithmetic geometric identity for the *transformed* light; not a proposed replacement expression (rounding/degenerate guards would differ). 50,000 finite nondegenerate random planar witnesses agreed within ~4.96e−16 relative F64 and LOD ~1.78e−15. For diffuse orthonormal frame, this ratio is actual distance over sqrt(light area); specular LTC transformed plane may differ. Source small-form-factor branch sets lod=M explicitly. For positive integer M, high endpoint saturates when lod≥M, i.e. D/sqrt(A)≥3^M/2048. Examples M=3: 0.0132; M=5: 0.1187; M=7: 1.0679. Many small/distant light textures plausibly saturate; prevalence depends on actual scene and transformed geometry.

Synthetic 128×128 ratio fields, logical fetch count decrease from 2→1 only at endpoints; proxy coherent block of 8×4 pixels (not asserted GPU wave arrangement):

| ratio field, M=7 | logical fetch decrease | fully endpoint blocks / 512 |
|---|---:|---:|
| close panel .01–.10 |0%|0|
| room-plane ramp .2–2.5|31.25%|320|
| distant wall 1.5–5.5|50%|512|
| alternating .03/2 checker|25%|0|
| oblique plane .02–~1.82|20.08%|172|

M3 and M5 reach 50% in room/distant examples; full grid and proxy counts in results.json. These are hand-authored ratio strata, not measured engine scene distributions or frame-time. Coherent high/low endpoint waves ideal. Mixed waves may still issue second instruction under sparse mask; no bandwidth or FPS claim. Close panel may pay extra branch without saving anything.

## Host witness and adverse

`node witness.mjs`: 200,000 modeled source LOD/pair cases, max mip -1..7, fractional/boundary/integer/extreme finite LODs, random RGBA-channel values at scale including UNORM and very dark samples. 158,393 endpoint cases, zero mismatches to source weighted-sum F32 mix. Deliberate alternative difference-style mix lowering (C_hi+(C_lo−C_hi)t) shows 2,794 endpoint mismatches, max 5.96e−8; cannot infer GPU bit equality from mathematical identity. Another 50,000 RGBA cases model effective sampler bias, nearest and fractional mip modes, 34,040 endpoints; all 150,000 premultiplied components exact relative same model.

**Reject universal fractional hardware trilinear replacement.** Unbiased ideal linear mip interpolation matches two original integer samples in CPU model. But 100,000 random UNORM mip pairs/queries each show not exact under quantized hardware fraction, nearest mode, or modeled effective fractional LOD offset:

| hypothetical sampling model | mean abs scalar diff | max abs scalar diff |
|---|---:|---:|
| ideal linear |0|0|
| 8-bit quantized fraction |0.000326|0.001886|
| 4-bit quantized fraction |0.005185|0.03016|
| nearest mip |0.08343|0.49129|
| linear effective +.375 LOD bias |0.06415|0.42716|

Last row is an adverse model, not proof a particular Vulkan implementation applies sampler bias to explicit LOD. It demonstrates that *if* effective per-fetch LOD offset is fractional, composing manual and hardware interpolation does not commute with direct fractional sample. No fractional shortcut is proposed, even on linear samplers.

## Offline compiler and native gate

`python3 compile.py` extracts exact pinned fetch_ltc_lod from repo, builds isolated fragment wrapper (not complete Forward+ shader), compiles via libshaderc.so.1 at opt0/2. Both native and endpoint compiled; optimized module bytes 1676→1868, explicit-LOD static sample operations 2→2, candidate exactly one extra conditional branch and selection. Static count unchanged because both original taps required in interior; dynamic endpoint fetch path one. No PC/device execution.

1. Compile actual Forward+ and Mobile variants with unchanged full source apart from candidate; check relevant shader variants (textured diffuse/specular, anisotropy, custom shaders, half/float path). Audit all callers for valid RGBA8_UNORM and sampler semantics, no use on unsupported formats/invalid coordinates.
2. GPU fixtures on AMD/NVIDIA: exact known mip/color/alpha atlas, transparent edges, near-zero UNORM-filtered values, all endpoint cases vs interior, tiny textures M=-1,0,1, huge LOD, integer boundary ±several ULPs, atlas borders, nearest/linear mip, default and differing render-buffer bias, hardware sampler settings. Compare pre-premult RGBA and premult vector, ensure endpoint output exactly matches native or explicitly reject as not bit-preserving. Alternate mix witness demonstrates why this check matters. Capture final radiance/color across actual scenes, test whether differences cause temporal flicker.
3. Instrument actual shader endpoint admission and spatial coherence separately per diffuse/specular; near giant panels, distant small fixtures, mixed depth checker, moving normal and roughness, many textured lights. Alternate native GPU timestamps on same workload, inspect ISA branching/register pressure and texture-unit/wave utilization. If poor admission or texture bandwidth not bottleneck, keep original. No unconditional performance claims.

No engine patch, PC use, production or defaults changed.
