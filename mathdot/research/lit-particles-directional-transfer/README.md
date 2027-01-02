# Six-way baked smoke: directional-transfer baseline, sixth work order #5
**Status: source-only / CPU numerical proxy. HOLD for actual profile + visual comparison and ownership agreement; no renderer change.**

## Ordinary engine methods first
The owner's sixth work-order list specifies six directional bake maps, smooth flipbook motion, soft wall intersections and sun shadows, with a moving torch as the acceptance case. It also treats gas/fire/smoke and shared rendering as claimed. This is not a gas simulation or new implementation.

Current [BaseMaterial3D.xml](https://github.com/kasherdata/Mathdot/blob/mathdot-4.8/doc/classes/BaseMaterial3D.xml) blob c5e6bc99a0093024a87f8b4de5c9b5d62a3401c3, lines 315–338: tangent-space normal maps and particle animation already exist; lines 343–347 provide proximity fade; 114–121 backlight; 195–196 shadow receiving. [GPUParticles3D.xml](https://github.com/kasherdata/Mathdot/blob/mathdot-4.8/doc/classes/GPUParticles3D.xml) blob 028bd8db4b8c1bb28b91f60593bf4eaf764fcf8e, lines 7–8 permits ShaderMaterial and ParticleProcessMaterial. None of these API descriptions establishes a six-way directional baker.

The stronger native Mathdot baseline is not a flat card. [Cloud Claude fire fixture](https://github.com/kasherdata/Mathdot/blob/review/claude-cloud-fire-magic/mathdot/checks/fire/README.md) blob 4ae1c87b686a16779845bb5fe20eb778395add1f lines 3–12 explicitly compares a 17m courtyard gas simulation with ordinary particle sheets baked from the same node. [Fog-smoke-beams](https://github.com/kasherdata/Mathdot/blob/review/claude-cloud-fog-smoke-beams/mathdot/checks/fog-smoke-beams/README.md) blob 6b9156f8a98c3de61b18dad9930819ede4503c85 lines 17–22 already implements gas depth lighting, dynamic smoke shadow, and shadowed flat smoke (optional alpha shadows). Its reported smoke reference error 7.4→6.0/255 (lines 35–37) is **reported existing engine evidence**, not our measurement. CPU rendering was about a third slower (line 46); GPU cost unknown.

Fresh [SWARM_BOARD](https://github.com/kasherdata/Mathdot/blob/mathdot-4.8/mathdot/SWARM_BOARD.md) blob 166528b06d233a172ccf77c65566c048a87c9843 reserves ParticleProcessMaterial CPP/H/XML from an unrelated drag experiment. [CLOUD_CLAUDE_BOARD](https://github.com/kasherdata/Mathdot/blob/review/claude-cloud-board/mathdot/CLOUD_CLAUDE_BOARD.md) blob 36d532aff93ee65972c79919d178b099aa09f8ee lines 537–558 (FIRE-SMOKE-MAGIC: gas module) and 635–669 (FOG-SMOKE-BEAMS) establish ownership. No changes to these paths or shared shaders. File ownership and branch version must be rechecked before any future implementation.

## Method and primary sources
- Mathieu Muller, Unity (2023), [six-way lighting](https://unity.com/blog/engine-platform/realistic-smoke-with-6-way-lighting-in-vfx-graph) lines 85–110: established directional map workflow and fixed-plane limitation. Two RGBA textures store six directional responses, alpha and optional emission. Thus this is not a novel algorithm.
- Sloan, Kautz & Snyder (SIGGRAPH 2002), [Precomputed Radiance Transfer](https://www.microsoft.com/en-us/research/publication/precomputed-radiance-transfer-real-time-rendering-dynamic-low-frequency-lighting-environments/) lines 13–15: low-order spherical harmonics represent low-frequency linear transfer. Our 9-term polynomial spans degree ≤2, not a full PRT transport solver.
- Li et al. (2026), [Real-time Neural Six-way Lightmaps](https://arxiv.org/abs/2604.03748) abstract: addresses changing view and smoke interactions using a coarse ray-marched guiding map and learned prediction. Not evaluated here; no model/training/license assumption.

For original fixed camera and three lumpy Gaussian density fields, extinction is rho(x)=sum_j a_j exp(-||x-c_j||²/(2*s_j²)). Along unit ray d toward light, define t_j=(x-c_j) dot d, r²_j=||x-c_j||²-t_j². Infinite optical depth is

tau(x,d)=sum_j a_j*s_j*sqrt(pi/2)*exp(-r²_j/(2*s_j²))*erfc(t_j/(sqrt(2)*s_j)).

Finite segment to point lamp length h subtracts erfc((t_j+h)/(sqrt(2)*s_j)). Isotropic single-scattered premultiplied radiance uses integral rho*exp(-tau_view-tau_light) dz. At 64x64, 96 z samples over [-2.8,2.8] and xy extent [-2,2], this is a numerical camera integral, analytic optical depth. Unit albedo and unit radiometric convention omit the common phase scale. Add the same dim background and ambient all methods, and apply common sqrt display tone curve. Pixel scores are display-code errors within common alpha support, not actual perceived or GPU quality. Downsample via box filtering to 16/32/64-pixel sprite footprint.

Ordinary baselines: static directional-average card; per-pixel tangent normal inferred with all training directions, nonnegative diffuse scale and constant term individually fit via NNLS. This gives the normal method more information than six directional maps. Candidate interpolation computes positive +/- components, using absolute or squared normalized weights. SH9 fit uses the same training directions as ordinary fit, and clamps negative radiance. Compare held-out directions along torch orbit and elevated/downward tilts, excluding all training directions. Also test actual finite point torch at normalized 2m or 5m radius, including inverse square, versus six-way directional maps evaluated per-texel on flat centre plane with same plane inverse square. Near light/3D depth variation is a known failure mode; no dynamic occluder or inter-particle shadows.

`OPENBLAS_NUM_THREADS=1 python compare.py > result.json`; NumPy 2.3.5, SciPy 1.17.0. Fixed original procedural data, no external asset, no training or random controls. Full volume is reference, not a timed native baseline. No texture quantization, real time animation, temporal interpolation, scattering anisotropy, multiple bounce, scene shadows, camera orbit, or production asset tested. No image/film claim.

## Evidence and next step

Measured 540 held-out lighting directions total (=180 per field; each has 3 output footprint resolutions). Display-code RMS, lower better:

| Field | Sprite px | Static | Fitted normal | Six abs | Six squared | SH9 |
|---|---:|---:|---:|---:|---:|---:|
|Thin|16|8.496|5.826|3.672|3.738|1.694|
|Thin|32|8.898|6.161|3.869|3.939|1.783|
|Thin|64|9.190|6.374|3.998|4.070|1.837|
|Thick|16|24.032|15.362|9.785|9.644|3.013|
|Thick|32|24.874|16.061|10.189|10.037|3.192|
|Thick|64|25.529|16.523|10.470|10.313|3.286|
|Asymmetric|16|22.639|15.103|10.190|10.145|3.533|
|Asymmetric|32|23.671|15.930|10.733|10.685|3.789|
|Asymmetric|64|24.328|16.407|11.049|10.999|3.915|

At 32px, ordinary six-map squared blending reduces the fitted-normal error about 33–38%; the more expensive SH9 reduces six-map error about 55–68%. These are **numerical, not perceptual**, and there is no real GPU timing. The richer fit uses 42 sampled directions versus 6 for six-way and more signed coefficients, so not an equal bake-memory comparison. The finite point-light 2m control at 32px yields RMS 7.44/14.80/14.25 and maximum 43.95/45.35/45.67 display codes respectively, even granting per-texel light direction and plane distance. At 5m, RMS still 4.88/10.78/10.70; no safe claim of accurate closest-light response. Results include P95/max, all resolutions and reference assumptions in result.json.

**Calculated texture budget, not measured:** six response maps + alpha/emission packed into two RGBA8 maps = 8 bytes/texel. At 32 frames ×128² this is 4 MiB before mips and approximately 5.33 MiB with full mips. SH9 + alpha/emission requires three 4-channel maps (6 MiB / 8 MiB if 8-bit, but signed/high-dynamic-range coefficients may require 16-bit = 12/16 MiB). At adjacent frame interpolation the 2-texture six-way path entails 4 samples and SH9 6 samples before applying each scene light; shader cache/reuse and GPU timings unknown. Use authored phase and premultiplied channels to prevent transparent-edge colour bleed; avoid interpolating straight alpha RGB.

**Actionable comparison only:** when ownership and the current combined build permit, take the existing same-smoke native courtyard with actual moving torch. At 14m and close-up, compare (1) normal-map particle cards with native transparency/soft fade/lamp shadows, (2) ordinary six-map baked cards, (3) optional SH9 representation against the existing live gas model, using the same source simulation frames, alpha, phase, lighting units, timeline and fixed exposure. Hold out torch directions and near/far radius, camera orbit, thin wall contact and sun-only shadow. Record identical image crop, temporal light consistency, GPU milliseconds, VRAM, and blind choice at actual game scale, not enlarged stills. If six-way/SH9 cannot match the ordinary live model at cheaper cost or give an ordinary-card visible gain at reasonable cost, reject. Do not substitute a different smoke simulation or weaken the torch test. Preserve existing native gas for close lights, camera orbit, interactive smoke and long rays/shadows. The work order's seven starter effects, native baker and wall/depth controls remain unbuilt, and no claim of completion or generalized superiority is made.
