# Standard distance + height fog: one exponential rather than two

**Review-only per-fragment optimization; native GPU parity/performance HOLD.** Pinned `80acbce3de5f80060be41e9946275293a84d410a`. Not volumetric fog, not new atmospheric physics. No engine/default/PC changes.

## Actual source

* [Forward+ scene_forward_clustered.glsl L1068–1129](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1068-L1129), blob d001bd4c55423da97066524ae892c890f3f6e7e7: opacity tail L1104–1129 calculates distance term via authored depth curve or exponential, then height term if abs(height_density)≥.0001, takes max. [Caller L1516–1544](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1516-L1544) gates standard fog, premultiplies, converts opacity to transmittance, blends standard/volumetric; untouched.
* [Mobile scene_forward_mobile.glsl L1062–1087](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_mobile/scene_forward_mobile.glsl#L1062-L1087), blob a4f1016fbffb0e964599c95cf7642702a58f7f09: same high-precision opacity, returns hvec4. [Mobile C++ L1211–1217](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/forward_mobile/render_forward_mobile.cpp#L1211-L1217) specialization height flag abs(environment height density)≥.0001.
* Packed specialization depth bit6 in [forward_clustered_inc L101–103](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered_inc.glsl#L101-L103) and [forward_mobile_inc L100–114](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/forward_mobile/scene_forward_mobile_inc.glsl#L100-L114); mobile height bit9. Specialized pipeline constants vs ubershader draw-call constants.
* [environment.h L183–189](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/scene/resources/environment.h#L183-L189) exponential mode default, height density0 default, signed height density supported. [Godot Environment docs](https://docs.godotengine.org/en/4.8/classes/class_environment.html), [standard vs volumetric fog docs](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html). [GLSL.std.450 Exp](https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.pdf) and [Khronos GLSL spec](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.html) describe mathematical exp and finite precision; ideal monotonicity is not every backend's bit guarantee.

## Exact ideal identity

Let d=min(0,-length(vertex)*density), h=min(0,((inverse_view*vec4(vertex,1)).y−height)*height_density), exactly source represented arguments. G(x)=1−exp(x) is decreasing. With exponential distance and enabled height:

    max(1−exp(d),1−exp(h)) = 1−exp(min(d,h)).

One exp rather than two. Shared-height variant sets h=0 when height disabled; d≤0 and exp(±0)=1, so no change. Depth mode original smoothstep/pow followed by optional max stays original; negative density and disabled height preserved. No additive optical depth model, no changed density, color, sun/sky, half cast, premultiply, fog gates or volumetric blending. Only finite valid inputs and source arithmetic domain; no unsupported nonfinite equivalence claim.

Three candidate source snippets: candidate retains mode branches and accumulates exponent; split separates depth/exp top-level with repeated height transform source; shared computes optional height_arg once before mode selection, compact unspecialized path. Compare independently. Source-tail snippets only, not engine integration.

## CPU witness and adverse

Run `node witness.mjs`. 200,000 source-shaped F32 scene/depth/height inputs, positive and inverted density; 114,322 exponential+height eligible, 40,000 depth mode. Zero highp opacity, half-converted opacity or premultiplied color mismatches (600,000 color components). Additionally 100,000 adjacent F32 exponent pairs and 256 signed-zero/near-zero/saturation/large finite cases, all match under host Math.exp rounded F32 model. Host model, not SFU.

Deliberate nonmonotone approximate exp perturbation ±1 represented float ULP (not hardware): 12,918 nonmonotone pairs of 100,000 adjacent tests, 9,606 changed opacity values, max1.19209e−7. Exact ideal math does not establish GPU bit parity. Preserve original if backend monotonicity/equivalence cannot be supported.

Optional proof under validated device-specific positive relative error bound ε<1 for actual same arithmetic path, a=min(d,h), b=max(d,h): E(a)≤E(b) if exp(a)*(1+ε)≤exp(b)*(1−ε), i.e. b−a≥log((1+ε)/(1−ε)). Then same selected exp value dominates original. Must use conservative separation arithmetic, fall back near ties and underflow/unvalidated regimes, account for subtraction and same backend operation lowering. This is conditional proof, no claim an actual device has specified ε. No invented epsilon. Five synthetic 128×128 ratio fields (sea, valley, hill, indoor, mixed) show both fog dominance patterns, no near ties in those particular fields; deliberately adjacent controls separate. No scene prevalence claim.

## Work and actual offline source-tail compiles

One exp removed per eligible fog fragment (and one subtraction/max replaced by min), original transform and lengths unchanged. 1920×1080 fully covered layer could remove 2,073,600 source exp evaluations/frame; overdraw/multiview may increase, height-off default and actual fog coverage reduce. No reduction depth/noheight mode, no SFU/ISA time/FPS claim.

`compile.py` extracts exact pinned opacity tails and wraps matching fields; actual shaderc compile source/candidate/split/shared under fixed flags, specialization constants, dynamic push flags. **160 successful isolated source-tail compiles** opt0/2. Not full renderer, Mobile cast handled in CPU comparison not wrapper. Receipts `compile-results.json`. Opt2 notable static Exp counts/module bytes:

| wrapper | native | candidate | split | shared |
|---|---|---|---|---|
| Forward+ fixed exponential, dynamic height |2 Exp,1784B|1,1740B|1,1740B|1,1756B|
| Forward+ fixed depth, dynamic height |1 Exp,1876B|1,1876B|1,1876B|1,1972B|
| Forward+ spec depth, dynamic height |2 Exp,2204B|2,2508B|2,2792B|2,2312B|
| Mobile fixed exp+height |2 Exp,1636B|1,1592B|1,1592B|1,1592B|
| Mobile fixed depth+height |1 Exp,1728B|1,1728B|1,1728B|1,1728B|
| Mobile spec depth, fixed height on |2 Exp,2064B|2,2340B|2,2528B|2,2060B|

In dynamic/spec modules two static Exp sites in mutually exclusive depth and exponential mode; only one executed for exp+height. Forward+ dynamic bool baseline2364B and2 branch sites, shared2472B and3; other two +304/+588B and4/3 sites. Mobile dynamic both flags similar. Fully specialized modes may remove branches; actual GPU specialization/ubershader overhead unknown. No actual timing, extra dynamic code may outweigh one SFU.

## Native acceptance

A/B actual Forward+/Mobile on AMD/NVIDIA and supported backend variants: opacity pre-cast, half return, premult and final image bytes. Both modes/height flags, positive/inverted/zero density, threshold toggles, near ties and saturation, camera motion, sky and dense scenes, HDR fog, combined volumetric fog; preserve unrelated effects and source shader precision. Device exp monotonicity or validated bound and backend operation parity necessary for exactness claim. Profile warmed GPU timestamps with eligible coverage, no-height and depth controls, actual pipeline specialization and ubershader. Keep original if no verified useful saving or if device equality not supported. Review only, no engine/default/PC changes.
