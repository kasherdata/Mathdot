# Close-up faceted gem — four-read authored directional material

**PASS narrow CPU aesthetic gate, REVIEW native device only.** Owner requested a small precomputed texture for the gem interior with at most four reads per pixel, judged in close-ups. Keep ordinary glossy for normal gameplay, arbitrary view, different cut, local backing/lights, and unsupported lighting. This isolated public Godot 4.8 Forward+ ShaderMaterial is not production, not a native default, not physically exact or dynamic-general. No live facet intersection or optical path search. No owner PC, no engine files, no Cloud-reserved source. Cloud headless native only; earlier cloud display socket failure not worked around.

## Evidence: ordinary first, actual CPU close-up

Peer math source [29a87a4998b0586bb652d460c6cf37105b760887](https://github.com/kasherdata/Mathdot/tree/29a87a4998b0586bb652d460c6cf37105b760887/mathdot/research/gameplay-gem-dynamic-exit-metadata). Actual CPU literal [128 original](https://github.com/kasherdata/Mathdot/blob/29a87a4998b0586bb652d460c6cf37105b760887/mathdot/research/gameplay-gem-dynamic-exit-metadata/anchor-original-128.png) and [256 changed-light](https://github.com/kasherdata/Mathdot/blob/29a87a4998b0586bb652d460c6cf37105b760887/mathdot/research/gameplay-gem-dynamic-exit-metadata/anchor-changed-256.png) compared native-shaped ordinary fixed, bright, artist-fit glossy and direct refraction with finite64 exact-path optical reference. Actual fixed-anchor 128px patch original/changed strongest ordinary RMS .07073/.08091 versus baked direction .01071/.01148; 256px patch .07298/.08479 versus .01726/.01900. The ordinary strongest fit is trained on original anchor (not refit changed environment), oracle picks best ordinary preset per condition. Rich, crisp interior visibly preferable at closeup in independently inspected actual CPU images. **These are square image patch dimensions, not true gem width:** actual native geometry bounds below. Reference finite64, not infinite-path, ideal CPU color/display law not native tone mapping. Distant HDR environment only, no local backing geometry, dispersion, absorption, scattering or actual measured stone. Offline finite64 oracle uses actual 66 supporting planes, one known cut/IOR2.42. Two largest true exits carry mean94.996% of internal entry throughput; mean finite64 unclosed incident energy .00720. Frozen optical directions fail moving view: 4° worse than ordinary; 0.5° closeup appearance remains good but motion-delta error ordinary-like. **Strict exact camera only in this fixture, including refusal at .5° experimental request.**

Independent fixed RGB alternative [191bcbbf](https://github.com/kasherdata/Mathdot/tree/191bcbbf88428df436136a4101aec8fe6989f950/mathdot/research/closeup-gem-static-art-baseline) and literal [closeup](https://github.com/kasherdata/Mathdot/blob/191bcbbf88428df436136a4101aec8fe6989f950/mathdot/research/closeup-gem-static-art-baseline/out/close.jpg) also improves fixed 256px closeup, but glints look glued at18° and stale in changed environment. Prior four-read blended directional atlas and two/three shifted layers remain HOLD ordinary game size (microscopic benefit and temporal/light failures). Selected transferable direction route responds to new *distant direction environment*, not static baked RGB, at four reads.

## Actual payload and material

Exact metadata already tracked in peer branch: [metadata-rgba32f.raw](https://github.com/kasherdata/Mathdot/blob/29a87a4998b0586bb652d460c6cf37105b760887/mathdot/research/gameplay-gem-dynamic-exit-metadata/metadata-rgba32f.raw), 1,048,576 B (1 MiB) **per cut and anchor**, RGBAF little-endian, 256×256, row-major top-down. Git blob `272b293e80468e509445dc21c74ed9a21856e084`, SHA256 `df0eabed65113cb2d9aa195c79b7ff426be01b3b5f9b6aea2fc2fe1989d25492`. Not duplicated in this branch; prepare_payload.py verifies local Git blob and exact file before materializing it. Header copied exactly from peer. Independently regenerated from exact peer witness.cjs/export-metadata.cjs in cloud Node v24.24, matching both SHA values. No local setup needed from owner; device agent can fetch peer branch before testing. Portable ordinary Godot numeric float32 texture (not sRGB), nearest, no mipmaps, unordered exit labels never bilinearly filtered. Proposed RGBA16UI 512 KiB not claimed supported by public ordinary ImageTexture path. One known shared HDR environment RGBF1024×512 plus its mips, separate from per-cut metadata; actual device allocation/resource costs pending.

Shader uses local position and flat facet normal of existing 76 real mesh triangles (no hidden triangle trick). For actual entry dielectric Fresnel F, one reflected environment read and, if valid, one metadata read plus two weighted exit environment reads:

    F*E(reflect) + (1-F)*(w1*E(dir1) + w2*E(dir2) + (1-w1-w2)*meanE)

max four logical texture reads, environment filtering hardware taps not counted separately; no facet loops, no secondary lighting pass, no lookup of unknown local lights. Packed oct8 pair exact float integer, w1,w2 normalized UNORM16 floor; clamp them to nonnegative sum≤1. Branches skip exit sample for zero weight. Invalid/back-facing/outside atlas sample uses mean-fill ordinary directional proxy (not extra samples); unsupported *object* uses actual native StandardMaterial3D glossy. Environment mean is uniform, supplied from actual known style analytic mean, no extra read. Angular texel directions don't rotate dynamically relative to the cut view; correct only exact known orthographic camera. Unknown sky/local light geometry, arbitrary object/camera transform, perspective and unknown cut must refuse. Fixture selection runs on CPU and explicitly labels two approved generated distant environment styles; this is not automatic classification or proof that arbitrary gameplay room lights are represented. In-game adaptation requires immutable asset identity and camera/cut/environment contract. The environment atlas itself may change between supported styles; re-evaluate exit directions against that map.

Actual Godot native panorama orientation from `servers/rendering/renderer_rd/shaders/environment/sky.glsl` blob8114b643eae0500b84f0fc230a62d5123931db39 L226–232: atan(x,-z) wrapped [0,2pi), acos(y). All custom samplers and generated texture use same convention; clamp vertical half-texel to avoid north/south wrap, horizontal repeats. Native sky uses approximate angle and prefiltered environment; actual native device parity must be measured, not claimed. Native ordinary StandardMaterial3D glossy, metal-glossy, screen refraction; separate simple screen+one environment refraction control; actual one-read fitted glossy reproduces the peer's stronger ordinary linear reflected-environment slope/intercept. Mask control. Fixed virtual background/no local backing as peer directional study; screen refraction not exact optical reference.

## Actual Godot verification

Official Godot4.8.stable.official.6b1d9928d cloud headless dummy: GDScript check-only exits0; native resource scene construction16 final configurations exit0 without errors. This includes exact native CPU Image readback byte-identical to all 1,048,576 original bytes, format RGBAF (11), no mipmaps, 26,334 valid metadata pixels / zero bad weight or integer checks. Initial artist-fit shader front-end found reserved name E even with exit0; retained failure then fixed name and reran, final logs clean. This confirms shader-language front-end catches some errors in headless, **not a real Forward+ backend driver shader compilation or rendered image**. Actual device strings empty despite method label. No GPU timing, memory residency, hardware texture interpolation/nearest coordinate parity, or actual image capture. Cloud display remains blocked; no further workaround.

Actual native camera unprojection for exact orthographic anchor, 1280×720 viewport and same 76 triangles:
|Nominal square patch|Actual mesh projected bounds|
|---|---|
|8|6.154×5.458 px, ordinary fallback|
|64|49.230×43.667 px, ordinary fallback|
|128|98.460×87.334 px, candidate eligible|
|256|196.920×174.667 px, candidate eligible|
Both authored HDR styles admitted at exact anchor; .5° default and experimental flag,2° experimental, unapproved sky, 64 and8 patches all selected native glossy. The CPU peer also evaluated smaller patches where ordinary is preferred. Literal source output and actual camera geometry clearly distinguished from raster coverage. `headless-native.log` actual final logs. No production claims.

## Device acceptance (Claude PC agent later; do not run while owner is using computer)

From repository root, fetch peer branch for local Git object, check out this review branch, then:
```
git fetch origin review/gameplay-gem-dynamic-exit-metadata
cd mathdot/research/closeup-gem-dynamic-exit-native
python prepare_payload.py
godot --headless --path . --check-only --script fixture.gd
```

Graphical test on actual Windows target in both Vulkan and D3D12 (replace godot with exact build executable, do not use --headless):
```
godot --rendering-driver vulkan --path . --script fixture.gd -- glossy 256 0 0 strict approved captures
godot --rendering-driver vulkan --path . --script fixture.gd -- artist-fit 256 0 0 strict approved captures
godot --rendering-driver vulkan --path . --script fixture.gd -- dynamic 256 0 0 strict approved captures
godot --rendering-driver vulkan --path . --script fixture.gd -- dynamic 256 0 1 strict approved captures
```
Repeat both styles 0/1, sizes128/256, native glossy, metal-glossy, artist-fit, native-refract, simple-refract, dynamic and mask. Repeat driver `d3d12`, separate capture directories and exact device strings; actual native graphical shader compile must be error-free. Controls dynamic 64/8, off-angle .5/2, unapproved sky and mask. Compare literal unzoomed patch/captured bounds alongside exact CPU peer sheet, exposure matched and check ordinary native artist material can be made equally pretty first. Accept only genuinely preferred closeup and acceptable actual cost, not numerical CPU gain alone. Four reads are a count, not GPU speed. No broad new game shader or automatic switch; ordinary by default. If native visually fails or numerical texture sampling/panorama misaligns, HOLD.

Fresh board receipt: main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failed c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, Cloud72c831ab643da6919679bbe01db3dde4cf391f62, SWARM166528b06d233a172ccf77c65566c048a87c9843; owner ring FAILED659f6470ddb8b0f92d0d2f01b2ded1ce0d285afd reread, no relief work. Own standalone research only.
