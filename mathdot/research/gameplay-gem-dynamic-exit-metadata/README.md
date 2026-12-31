# Two baked optical exit directions: fixed close-up specialist

Owner requested fake gemstone interior, not live tracing, at most four texture reads; third study after DoF and tinted clear-layer gates, judge actual 128/256px close-up. Original cheap live internal exit and fixed-color arbitrary-view atlas were HOLD for ordinary 1–5px gameplay. Here a **single exact authored orthographic camera anchor**, fixed cut/IOR and reusable directional transfer instead of static baked radiance. No engine/PC/device tests; native fixture separate. Cloud board72c831ab643da6919679bbe01db3dde4cf391f62, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 and owner ring failure659f6470ddb8b0f92d0d2f01b2ded1ce0d285afd checked.

Same exact synthetic 66-plane convex cut/IOR2.42 from [prior gameplay optical study](https://github.com/kasherdata/Mathdot/tree/4f6c7780aac30d4ef75abf987f0fb598ebfe2ff7/mathdot/research/gameplay-gemstone-cheap-exit), no measured gemstone. Known distant synthetic HDR environment (two lobe sets, original and changed). No local backing, thickness/scattering/absorption, spectral dispersion or arbitrary unseen geometry. Offline finite64-interface exact facet oracle only; **never compute those facet intersections live**. Folds many total internal reflections before exiting. Record only two largest exit throughput directions by energy, *not chosen for either light environment*, so can re-evaluate distant environment at runtime. Finite reference has unclosed residual tail; not full infinite-path optics.

## Visible actual pixel-scale sheets

[128 initial](anchor-original-128.png), [128 changed light](anchor-changed-128.png), [.5° changed 128](half-degree-changed-128.png), [4° changed 128 negative](four-degree-changed-128.png). Seven equal 128×128 literal panels (gem silhouette about100px, no enlargement): ordinary mean fill / ordinary bright fixed minimum Fresnel .35 / artist-fit ordinary / fixed-color anchor image / packed dynamic 2-exit metadata256 / unquantized *current* top2 oracle / actual finite64 reference. [256 changed](anchor-changed-256.png), [.5° changed 256](half-degree-changed-256.png) four literal 256×256 panels: ordinary artist-fit / fixed-color stale / dynamic metadata / actual reference. CPU synthetic virtual gem; not a native screenshot. At exact anchor and changed environment, ordinary even tuned bright still looks flat compared with convincingly rich, crisp internal facets of dynamic metadata and reference. Clearly visibly better at close-up, unlike previous microscopic equipment. At .5° individual frames still look jewel-like, but correct view-motion glints are not preserved. At 4° the static metadata can still look sparkling but misplaced and lower accuracy; strictly refuse arbitrary moving view. Exact authored camera mode only recommended default; no inference based on image RMS alone.

## Cheap live model and actual payload

For actual current entrance reflection F and reflected direction d0 (computed using flat facet), two internal exit directions d1,d2 and relative **internal entrance-throughput** weights w1,w2, sum≤1, use

    F·E(d0) + (1−F)[w1·E(d1)+w2·E(d2)+max(0,1−w1−w2)·meanE].

One metadata texel (nearest, no filtering unordered modes), three directional environment reads total four. meanE known per-environment uniform parameter (not extra read). No per-pixel facet tests or additional lighting calls. Physical nonnegative energy partition on represented exact weights; broad mean for all omitted paths including unclosed finite tail is approximate, so narrow light in a missed path can differ drastically. Environment itself must be represented as distant direction function. Current-view unquantized oracle isolates compression vs fixed anchor. Entry Fresnel use actual exact dielectric in CPU reference, shader approximations need separate A/B.

Portable actual [metadata-rgba32f.raw](metadata-rgba32f.raw) 256² RGBAF / little-endian float32 row-major top-down, exactly1,048,576 bytes per cut/anchor. [Header](metadata-header.json) exact basis and asset parameters; [export](export-metadata.cjs) rebuild from independent witness. Four values [packedOct16 direction1 as exact float, floor-quantized UNORM16 weight1/65535, packedOct16 direction2, normalized weight2]. Negative first channel means invalid/non-hit, ordinary fallback. Numeric texture, no sRGB conversion, no mips or interpolating labels. Possible RGBA16UI direct 512KiB but not claimed supported Godot ordinary ImageTexture; shipping format separate. Oct low8=x, high8=y, sign(0)=+; standard L1 fold negative z; reconstruct and normalize. Exact camera cam/r/u in header, view-space source XYZ (phi−.78, theta.48 radians, ortho span2.6), surface p projected to UV=(dot(p,r)/2.6+.5,.5−dot(p,u)/2.6). Strict actual anchor camera and known cut geometry, reject n·cam≤1e-5, out of range or invalid texel to ordinary; for other perspective/camera directions need purpose-baked model and actual tests. No ordinary auto mode change or guessed hidden image.

## Actual finite CPU values

256² source center ray lattice, per-panel output16/32/64/128/256 via true pixel-area box resolve; 256 uses one center ray per output, not antialiased full physical pixel ground truth. Anchor26,334 hit pixels, largest two internal transmissions mean94.996% relative internal ingress throughput, rare fully trapped samples; finite64 mean unclosed incident energy .00720. 26,200/.5°,25,832/2°,25,300/4° heldout. Nearby polar tilt only, not exhaustive sphere or arbitrary perspective. No baked radiance interpolation; metadata256 nearest; metadata128 control center-nearest subsample from same 256 data, not separately baked. Actual ordinary artist-fit base trained linear reflected-env slope/intercept on entire original anchor (per-channel bounded0..1); no heldout refits. Strongest ordinary chosen among fixed/mean/bright/fit at given evaluation case, a stronger oracle selection than one artist knob. Direct single-interface refraction separate. Results exact recorded [JSON](results.json).

|output + camera|style|best ordinary display RMS|dynamic256|current unquantized top2|
|---|---|---:|---:|---:|
|128 exact|original|.07073|.01071|.01052|
|128 exact|changed|.08091|.01148|.01139|
|256 exact|original|.07298|.01726|.01714|
|256 exact|changed|.08479|.01900|.01893|
|128 .5°|original|.07084|.03406|.01049|
|128 .5°|changed|.08057|.03648|.01153|
|256 .5°|original|.07322|.04341|.01799|
|256 .5°|changed|.08474|.04888|.02043|
|256 2°|original|.07328|.06839|.02032|
|256 2°|changed|.08560|.07880|.02285|
|256 4°|original|.07383|.07715|.01946|
|256 4°|changed|.08644|.08975|.02211|

Changed exact 256 stale fixed-color .08870, dynamic .01900. Source128 metadata control .05076 original and .05874 changed at256. Direction quantization oct8 and throughput UNORM16 close to unquantized oracle at exact anchor. Motion-delta on identical screen samples (8-bit displayed, no flow) from0→.5°: at128 original dynamic .03433 vs ordinary .03448; 256 .04464 vs ordinary .04488; changed .03684/.05000 vs ordinary .03710/.05028. Thus actual motion fidelity not meaningfully improved despite much richer per-frame look; true-current unquantized top2 .01116/.02167 original. Frozen angular metadata is the bottleneck; more camera anchors would add memory and not proven interpolatable. Do not tune densities or build generic moving camera from this result. Exact fixed anchor gate only default; .5° appearance-only optional demonstrated, not a correct motion claim.

Decision: **PASS narrow creative fixed close-up** under known authored cut/camera and distant environment, genuine visible rich gemstone internal facets at128–256 under both original and changed light. Ordinary glossy for actual tiny gameplay, arbitrary perspective/moving view, local backing or unsupported lights. 1MiB portable test payload exists, no runtime facet scan; native actual rendering/device performance/quality separate. No broad release or photoreal guarantee.
