# Quality-first adaptive actual-ray antialiasing — promising optional research

**Actual rendered synthetic scene and measured CPU image quality, not a Mathdot game GPU result.** The owner wants more visible detail, even at an adjustable quality cost. This is a different direction from arithmetic-only speed optimization, color-gamut rectification, jitter reordering or attempts to reconstruct missing texture information.

[**Large compact actual comparison**](images/compact-frame-11.jpg) — native-shaped TAA1, direct4 rays, adaptive8.25 mean, reference64. 
![Actual rendered comparison](images/compact-frame-11.jpg)
[Full frame](images/frame-07-comparison.jpg), [magnified detail](images/frame-07-detail.jpg), [moving detail strip](images/temporal-strip.jpg), [high-quality 16+64 comparison](images/hq-10-detail.jpg), [high-quality moving strip](images/hq-temporal-strip.jpg).
Original authored scene; actual JPEG bytes generated from the numerical render arrays, no image generator, external artwork, invented missing pixels, or post-sharpening. Display uses Reinhard then sRGB; enlargement is nearest neighbor so pixel detail can be compared. All 11 committed image byte counts, SHA256 and JPEG dimensions independently fetched/reverified in image-verification.json. Cloud workspace read-only; no Library upload or PC use.

## Coordination and literature
Board0609fff9/f76a70a3, main bf41ec6f; prior to testing read main [research ledger](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/mathdot/RESEARCH_LEDGER.md) blob f67696bf5, [failed results](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/mathdot/research/FAILED_RESULTS.md) c7d37281. Existing Character Focus/opaque crop and prior exact cutout/microvisibility/VRS controls are distinct: in-world crop/provenance and actual GPU parity not resolved by these ideal intersections. Actual applied branches show many accurate formulas had no visually relevant or measured speed improvement; hence this study targets genuine extra shading samples and reports actual visible differences. No claimed shader paths edited.
Primary [Marrs et al., Adaptive Temporal Antialiasing HPG2018](https://research.nvidia.com/publication/2018-08_Adaptive-Temporal-Antialiasing), [2019 Ray Tracing Gems chapter](https://research.nvidia.com/publication/2019-03_improving-temporal-antialiasing): preserve TAA where reliable, add real primary visibility/shading rays in uncertain areas. Authors used an established UE4/DXR hybrid renderer with actual material evaluation, not an available Mathdot API. [Yang et al., TAA survey](https://www.leiy.cc/publications/TAA/TemporalAA.pdf) distinguishes history uncertainty, reprojection, clipping and true extra observations. No proprietary engine source, no FSR4 claim.
Mathdot native-shaped baseline uses current [taa_resolve.glsl](https://github.com/kasherdata/Mathdot/blob/bf41ec6f404134866689e719403b9dfd13d73247/servers/rendering/renderer_rd/shaders/effects/taa_resolve.glsl) (0e87154f):16 Halton phases, Catmull–Rom, RGB variance, componentwise Reinhard, 1/16 current blend with luminance factor/velocity. Our model uses direct center-sample material velocities, not native nearest-depth selection, and explicit offscreen reset. It is a source-shaped reference, not actual native invocation.

## Original scene and actual rays
192×128 orthographic primary rays hitting:
- embossed solid gold/enamel medallion with analytic height and gradient/real normals; high-frequency authored petal and fine ring variation,
- 42 individually rounded beads, each exact sphere intersection;
- 12 rounded metallic circular-arc filigree tubes (radius .22–.62 output pixels), with independent translations and overlapping z layers;
- foreground moving glossy sphere, physically occluding detail;
- patterned backing with fine normal relief, independent moving direct light, explicit approximate GGX/Smith/Fresnel shading and smooth environment term. No actual shadow rays, GI, AO, transparency, refraction, perspective or real character asset. Physically plausible synthetic shading, not claimed photorealism or full engine realism.

The arc intersection is real orthographic visibility math for exactly authored planar circular arcs: compute nearest point on centerline arc (interior or endpoint), squared planar distance d². If d²≤r², surface depth z=z0+sqrt(r²−d²) and normal from closest centerline to hit. Select frontmost z among opaque hits. This is exact geometry in the ideal analytic representation, finite precision modeled F32/F64 as NumPy evaluates, not exact arbitrary meshes or real native rasterization.

### Two quality tiers
A. One actual jittered ray is the TAA input. Strong reactive path raises current contribution for sampled-ID change and current/history difference. Screen risk uses 3×3 ID/depth, normal/luminance variation and temporal residual. Dilate and hold one previous frame. Author guide independently marks projected thin arc tube bounds r+sqrt(.5²+.5²) plus conservative .6 pixel motion padding, disk rim/beads/gem, medium embossed disk material. Projected bounds do not infer hidden radiance; they only identify places to cast rays. Cast 16 actual additional centered-grid samples at risk pixels, 4 actual samples at medium, keep reactive history elsewhere. **Total rays includes initial 1**, not just output samples. Direct supersampled selected colors replace TAA, no temporal texture invention. Both actual sparse calls and full dense same-grid sampling run independently; validate every selected color exact equality in numerical model.
B. Quality-first higher tier casts full16 actual rays on all pixels, calculates measured RMS tonemapped per-sample shading variation at each output pixel. Mark risk if >.018 or authored geometry guide, one-pixel dilation. Cast **64 additional actual rays** at selected pixels, combine 16+64 uniformly weighted sample means (both independently uniform grids), retain full16 elsewhere. This uses actual extra observations rather than confidence predicting missing content. No temporal accumulation in this tier; consecutive direct shaded frames test motion stability. Uniform32 and three independent 48-point patterns, uniform64 and independent reference144 are stronger comparators. A single reference256 convergence check retained.

## Measured actual CPU render-image comparisons

16-frame deterministic sequence; mean metrics after first four frames, Reinhard RGB RMS, RMS of temporal change in error relative to each frame's supersampled reference, worst1% pixel-time RMS (average per-frame tail), detail ROI. Reference8×8 direct actual rays (64). One metrics row lost in large image-output transport; reran same source without images through frame13, all13 retained overlapping metric rows and sample count matched exactly; recovered frame13. Corrupt transport candidate was not committed. Final branch comparison to main only adds research files.

| method | actual primary-ray count per pixel | RMS | temporal residual | worst1% |
|---|---:|---:|---:|---:|
| source-shaped TAA1 | 1 | .071069 | .050688 | .484085 |
| reactive | 1 | .057083 | .070669 | .406659 |
| uniform 2×2 direct | 4 | .034139 | .044073 | .300538 |
| uniform ranked8 direct | 8 | .032806 | .046044 | .287280 |
| uniform 4×4 direct | 16 | .021503 | .031061 | .206998 |
| full16 + reactive history |16| .025842 | .031742 | .201098 |
| screen adaptive |8.323 mean| .022089| .031256| .207010 |
| authored adaptive |8.329 mean| .022085| .031252| .206998 |
| reference64 |64|0|0|0|

Authored adaptive lowers RMS **68.9%** vs native-like TAA1, **38.3%** temporal error, **57.2%** tail, **32.7%** RMS vs near-matched uniform8. Near full16 quality at 8.329 actual mean primary-ray count including first ray, detail ROI RMS .032661 vs full16 .032661. All 16 frames selected sparse samples equal dense result exactly. High-risk45.70% mean, medium0.44%. In this particular scene screen detector already captured nearly all authored geometry, so author guide adds negligible global quality; not proof of general author-bound advantage. Actual image shows native TAA erases/softens engraved glints and wire edges, reactive alone shimmers, uniform4 has strong stepped glints, adaptive retains detailed shape close to full16/ref64. See compact figure above. Native-like baseline is not actual Godot GPU. 

### Quality tier B: 4 adjacent frames10–13, independent reference144
| direct quality method | actual primary rays/pixel | RMS | temporal residual | worst1% |
|---|---:|---:|---:|---:|
| full16 |16|.019140|.026101|.185042|
| full32 |32|.017162|.022561|.167218|
| uniform48 6×8 |48|.010783|.014816|.106498|
| uniform48 8×6 |48|.013859|.016684|.137861|
| uniform ranked48 |48|.015545|.021684|.151120|
| actual adaptive 16+64 |43.946 mean|.009457|.012974|.093513|
| full64 |64|.009578|.013286|.095072|
| reference144 |144|0|0|0|

High tier RMS −50.6% and temporal −50.3% vs full16, vs strongest tested near-matched uniform48 −12.3% RMS and −12.4% temporal. Slightly better mean than full64 on this scene because chosen pixels receive80 observations; not universal. Outside-risk RMS .0000674 vs strong uniform48 .0000207, i.e. some smooth-region quality sacrificed, tiny here. Frame13 full6×8 slightly wins total RMS, so do not claim every frame. Selected extra64 equals full same-grid reference64 exactly for selected points. Risk43.67% mean. Reference144 still differs from independent uniform256 at frame11 RMS .004497; compared directly to256 adaptive .008028 vs strongest48 .011019 (−27.1%). Strong reference isn't mathematically converged in all fine highlights, ranking robust on tested convergence frame only. No claim that 44 rays equals arbitrary true photorealism.

## Practical applicability / cost boundary
The actual positive result concerns **real subpixel geometry and real material evaluation**. Applicable if Mathdot can request extra correctly shaded primary visibility observations, including thin geometry, high-frequency textures and moving speculars. Current forward native TAA doesn't expose an actual primary ray/material pipeline for this; existing SDFGI/reflection rays are not equivalent. Two engine implementation routes to explore with Claude:
1. existing ordinary full high-resolution supersampling as immediate global optional quality baseline (compare render scale 1.5/2 and native downsample), no new algorithm;
2. optional primary-ray selective shading if supported backend/acceleration/material graph/texture derivative/visibility consistency can be proven, or guard-banded local tile rerasterization with correct color/depth/shadow/transparency compositing. Prior Character Focus in-world crop and alpha guards remain separate, do not assume they solve this. Need per-material actual shader correctness and source-backed ray/triangle parity. Existing raster depth/normal motion available only if bound, history and IDs not free.

Calculated logical primary-ray counts are from actual sample calls; CPU wall measured in receipts (~4–6s/frame here) only reflects NumPy toy renderer, not GPU performance. Real GPU added cost includes primary intersection, BVH/update, full shader/light/shadow/texture, material filtering and synchronization; can be high. User explicitly accepts adjustable quality premium, no frame-rate promises. No claim this can fit 6.25ms target. Test actual realistic RPG ornate metals, hair/foliage, jewelry, facial relief and character animation versus native high-quality supersampling, same scene camera/exposure, D3D12 and Vulkan independently, report image/motion crops plus GPU p95. Do not initiate heavy PC tests without owner's current permission.

**No finite sampler can guarantee discovery of arbitrarily thin feature.** If a small primitive lies between all sampled rays and no author bound marks it, observed colors/IDs identical to absent primitive; no screen detector can distinguish it. Even a conservative author guide only asks for more real samples, it does not guarantee a hit or exact coverage. Need full-sample fallback and negative thin/hidden geometry controls. This is not a texture generator, AA magic, or proprietary DLSS/FSR.

**Recommendation: positive visual quality research candidate, not ship-ready**. Favor actual richer subpixel observations instead of more aggressive history heuristics. First validate full quality on real game, then selective tier. Preserve native/default and explicit refusal/fallback. No production code, PC or hardware test in this branch.

Reproducible: `python experiment.py 16`, `python high_quality.py`, `python compact.py`, `python budget_controls.py` (NumPy/Pillow). Images/JSON emitted as base64 JSON lines; contact images are actual decoded bytes in images/. Receipt JSON and SHA verification here. 
