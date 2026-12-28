# #138 SDFGI directional and normalization gate, actual Radeon

**HOLD combined renderer change; significant physical correctness result and independent sky-cache defect.** This review isolates exactly the engine/doc hunks of a995d71a191eaf611943326c3836c51139c007d9, not parent #136, #137 (prohibited) or child #141. All nine file hashes matched current main before patch, including current LTC include in fog. No production engine code change. Candidate build MSVC incremental 105.74 s, SHA256 43DB74F13B6669332F86FCC316D09BEB040C666EA9980B262ED49BFB1EDDCF3F, original corrected baseline 74658CD7925CBB0F5ED38FE40ACA701550CF2E45BA40654B6F925186F08132C0. See reviewed.patch.

## Source and mathematical acceptance

SDFGI stores corrected π/N SH sums then multiplies by 4, restoring 4π/N instead of 16/N; normalized Lambert band factors 1, 2/3, 1/4, 0. Corrected equal-height sphere sampling, world direction retained despite anisotropic grid, world normal for octahedral lookup, consistent ABI padding replaced by uint, explicit push-constant assignment at update/store/scroll. Fog ambient L0 gets 4/π compensation for constant signal, not a general physical fog fix. The historical shader-check helper imports #136 absent from main; do not merge it to run this isolated review.

`sh-quadrature.cjs` root independently verified 589,824 sampled outputs: 32 phases,256 normals,3 Y scales,2 skies,6 ray/history configs,2 routes. Corrected 8 rays×30 frames white worst .00897, affine sky .00656; 16×30 .00402/.00394; 64×30 .00158/.00222. 5 history can remain up to4.91% white error, so a 1% criterion cannot generalize. Excludes probe interpolation/spatial leaks. `ray-box-reference.cjs` independent cosine-weighted 256×512 and512×1024 ray-box half-space integration, max difference9.35e-5; true visibility at five panel positions [0.76713753,0.30465889,0.70763397,0.98586655,0.68879128].

## Actual GPU

Forward+, Vulkan1.4.367 AMD Radeon RX9060XT, 960×540, 240 frames per fixed scenario (480 for dynamic cache), 92 launches, all exit0 and no error or warning logs. At 8 rays (actual gi.cpp ray-count array index1=8 despite setting hint mismatch) and 30-frame history. 5 static Lambert panels, varied linear colors/normals. Matched ordinary ambient .4*albedo vs unshaded swatches exactly equal for all 15 channels; unshaded ramp matches expected sRGB transfer within .611 of an 8-bit code. Quantization limits any per-channel 1% claim: ordinary ambient decoded mean .00464 with max .01134; corrected white mean .00603, max .02278 and 13/15 actual code values identical to ambient (remaining two by one code), panel mean ratios .989–.999. Matched swatch .99/1.01 brackets recorded; don't claim subquantization accuracy.

Original ambient/candidate disabled/candidate enabled while SDFGI off have byte-identical PNG SHA. Native baseline/candidate off uniform at y-index2 and repeated off all byte-identical. Corrected white and directional outputs across Y multipliers2/1.5/1 have exact same 15 panel codes. Camera sweep x+2m then −2m then return, converged final four screenshots matched static counterpart byte-for-byte, exercising scroll and repopulation. Dark read_sky=false 0/0 panels.

| opaque scenario and normalization scale | legacy mean abs error (full-light units) | corrected |
|---|---:|---:|
| white, y=2 | .29616 | .00603 |
| white, y=1.5 | .27643 | .00603 |
| white, y=1 | .25973 | .00603 |
| blocked, y=2 | .33970 | .10274 |
| blocked, y=1.5 | .33108 | .08297 |
| blocked, y=1 | .33807 | .08356 |

All modes median GPU viewport ~.20–.25ms in SIMPLE fixture, differences small/no universal speedup, no named pass timing. In blocked scene old mean error ~.33–.34→.08–.10; however one up-facing occluded panel at y=2 gets too dark (absolute error .057→.130) and similar at y=1.5, while fifth still substantial light leakage. This precludes broad all-case promotion. Opaque GI_MODE_DISABLED panels receive deferred GI; transparent disabled-GI panels intentionally black (source render_forward_clustered.cpp can_sdfgi requires baked/dynamic flag). Real transparent test uses GI_MODE_DYNAMIC and positive ambient controls; all three uniform scales equal opaque corrected, blocked mean .299–.303→.033–.049, one same upward panel at y=2 regresses .029→.125. Do not interpret first black transparent probe as a new regression.

Constant white fog-injection-only comparison on unlit ramp/refs (not lit surface pixels): at densities .005/.02/.05, GI inject0 exactly 0 code delta, inject1 max 0/1/1 codes. Directional/blocked fog and real game remain unverified. Fixture doesn't isolate named SDFGI GPU pass. See results.json for all per-case measured panel codes, times and hashes; no private game assets.

## New pre-existing sky energy/cache defect

For custom SKY shader emitting a constant linear gray .5, normalized output relative to intended L*energy across fresh energys .25/.5/1/1.5:

- #138 disabled .3157/.6302/1.2659/1.8910.
- #138 enabled .2434/.4936/.9955/1.4927.
- Corrected white BG_COLOR instead .9933/.9955/.9973/.9920, close to linear ratio 1.
- Directional sky corrected .2463/.5019/1.0046/1.5137. Thus the SKY path scales approximately with E², not linear E. This also explains why corrected directional y-invariance improves but physical absolute error at dim energy can be worse than legacy (legacy excess partially cancels separate defect).

Exact source chain: render_forward_clustered.cpp:2274–2278 passes bg_energy_multiplier into sky.update_radiance_buffers; sky.cpp:1360 renders radiance with brightness; sky.glsl:277 multiplies brightness; sdfgi_integrate.glsl:282 multiplies sky radiance by params.sky_energy again; gi.cpp:1340 sets current bg energy. The separate bgcolor path multiplies only once. Nonwhite BG_COLOR currently stored raw versus ordinary ambient converts sRGB to linear; intentionally used white. This is existing behavior, not #138 introduced; preserve default until separate review. First constant sky initial brightness 0 then E=1 after 120 frames stayed **BLACK** for both flags, including after 480 frames and re-increasing; white BG_COLOR control tracks live values. With initial .5 then1 then.25 then1, #138-on first panel linear .030713/.061246/.015209/.061246 versus expected .0625/.125/.03125/.125, demonstrating stale radiance baked brightness .5 multiplied by current E.

**No one-line sky removal yet.** Cache dirty triggers in sky.cpp do not track all brightness/intensity/exposure parameters; baked_exposure currently records only luminance multiplier. Sky radiance mip 2 can be stale under incremental filtering, and shared skies may serve different environments. Simple removing the second multiplier corrects fresh static sky but leaves stale/zero cache and shared/physical exposure cases. A scoped future correction must track the actual sampled mip brightness/exposure, rescale only if scalar separable and known, force fresh valid radiance for baked zero→positive, handle fog/nonlinear half/quarter sky passes and camera exposure, then test shared skies and live updates. Existing candidate #138 remains review-only.

## Reproduce

Fresh project copies with project.off.godot or project.on.godot named project.godot. Use `probe.gd` scenario, y index0/1/2, occlusion0/1, output directory; `probe_transparent.gd` dynamic GI transparent; `probe_scroll.gd` sweep; `probe_fog.gd` thin/thick modes; `probe_energy.gd` extra energy argument; `probe_cache.gd` extra initial0 or.5 then changes. Example:
```
godot --path <project> --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 --audio-driver Dummy --script res://probe.gd -- uniform 2 0 <output>
```
Save log per tag as in results.json. Analyze with `python analyze.py <log-and-output-parent>`. Root source and all scenario summaries recorded. Keep review, independently repair cache if robust, real-world scene/visual gate before promotion. Never combine #137.
