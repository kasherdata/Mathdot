# Auto-exposure spatial coverage arithmetic: source-led CPU witness

**Review only**. This is a visible image/exposure arithmetic investigation, not a renderer patch or a native GPU finding. No game assets, no engine changes, no PC execution. CPU reference deliberately considers only valid allocated output arithmetic with zero padding at incomplete valid groups as an idealization; behavior outside that scope is not tested or characterized. The actual shader/device result requires the isolated native visual fixture.

## Exact source
Commit inspected `06499e6729515a4cde5f71b9d46ec24371b5d7c2`; exact source blobs confirmed on review branch:
- `servers/rendering/renderer_rd/effects/luminance.cpp` 7d83aa1b3d7c2c2fd7763653ce631dd946f6dae2, lines 85–120 allocation, 175–183 raster dimensions/modes, 215–250 compute dispatch and next dimensions.
- `servers/rendering/renderer_rd/shaders/effects/luminance_reduce.glsl` 0ee4cf6e3170a4fb2644ea4499436b272330dc3c, lines 44–80 pairwise max-RGB/mean, final smoothing.
- `servers/rendering/renderer_rd/shaders/effects/luminance_reduce_raster.glsl` 05a84db6b65cb736e6282d51e9c347ed2faa0d67, lines 13–16 interpolated UV and 39–72 sample rectangle, metric, smoothing.
- `servers/rendering/renderer_rd/shaders/effects/tonemap.glsl` 0d6659251056122585ee372f616d282be5848b4c, lines 99–115 filmic and 854–870 auto exposure multiplier.
- `servers/rendering/renderer_rd/renderer_scene_render_rd.cpp` 3fad0b7a1bf122460e142e69f09381dd95ea747c, 554–577 auto-exposure step=speed×time step.
- `doc/classes/CameraAttributes.xml` 917345f1a721738fcbcce251c10e45852faaba55, auto exposure off by default, Forward+ only (not Mobile or Compatibility). Raster arithmetic comparison is a renderer-internal source control, not a claim that Mobile exposes this supported feature.
- `scene/resources/camera_attributes.cpp` c94df3135b3af6fbeb8db6373f22b3e37f07c28b, practical camera sensitivity conversion.

Primary numerical background: N. Higham, [The Accuracy of Floating Point Summation](https://doi.org/10.1137/0914050), SIAM J.Sci.Comput. 14(4), 1993. Pairwise summation is an established parallel technique, not a new algorithm. This study checks support and weighting invariant independently of roundoff.

## Model
The documented camera capability is auto exposure from scene illumination. The current compute input statistic is max(R,G,B), not perceptual luminance; a nearby raster comment indicates weighted RGB historically gave unwanted appearance. Preserve this statistic and do not automatically substitute Rec.709 or logarithmic/median/histogram metering. In grayscale the statistic is unambiguous; a translated grayscale image has the same exact mean.

Compute allocation currently reduces W,H to max(floor(W/8),1) and floor(H/8) at each level. Output i corresponds to source valid indices [8i,min(8i+8,n)); for valid allocated ordinary output groups only, geometric support recursively propagates. Thus a 1920×1080 frame's successive valid allocated extents are (240,135),(30,16),(3,2),(1,1), covering only 1536×1024=75.85% of image in this arithmetic model. The last group has fewer source elements in both axes; we use nominal valid sample weights and assume any padding contributes zero (no actual device claim). A ceiling hierarchy covers the full image, but averaging partial tile means equally gives unequal original-pixel weights. The simple robust alternative: retain sum for all levels, divide once by original W×H, preserving the existing max-RGB input; all valid pixels contribute once. For ordinary finite positive HDR16 input (up to 65504) and normal screen dimensions, float32 sum cannot overflow. A separately tested normalization-by-original-count before pairwise sum bounds accumulation scale, but extremely tiny input may underflow; no change proposed for arbitrary nonfinite/HDR32 data. Resource sizes, valid group guards, first/final behavior and clamping/smoothing need independent native verification if implementation contemplated.

Raster fragment UV interpolated at pixel centers gives start floor((i+1/2)S/D), end max(start+1,floor((i+1)S/D)), so the reference visible arithmetic is a subset, compounded at later levels. Correcting only rectangle starts to floor(iS/D) gives coverage but recursively uneven weights. It also uses max(mean RGB) in first pass instead of mean(max RGB), independently distinct nonlinear metering. Jensen yields max(E[RGB])≤E[max RGB]; preserve this as separate conscious design choice. No raster behavioral fix or unsupported backend claim here. Source mode selection for single-stage/small buffers differs too; tests start 64×64 and do not infer tiny viewport behavior.

## Reproduce CPU
NumPy/Python, `OPENBLAS_NUM_THREADS=1 python test.py > result.json`, seed 9072026. Pairwise FP32 group sums use exact shared-array tree association; current valid-output arithmetic modeled with independent 1D support coefficient product checked against reduction. Float64 full-frame mean is reference. 11 dimensions, 10 synthetic deterministic grayscale patterns per dimension including flat, gradients both directions, mirrored strips, window, corner bright region, fine texture, random HDR log field. 11 separate primary-color stripe metric controls. Filmic reference reproduces current shader constants, fixed white normalization filmic(4), probe radiance .5, meter scale .18; not output color space or native GPU pixels.

| target statistic | mean absolute EV | worst EV | mean filmic probe delta | worst probe delta |
|---|---:|---:|---:|---:|
| Current compute valid allocated arithmetic | .494896 | 2.588090 | .069418 | .364831 |
| Ceiling pairwise sum, divide once | 3.53e−8 | 1.60e−7 | 2.58e−9 | 1.88e−8 |
| Ceiling normalized pairwise sum | 5.93e−8 | 2.44e−7 | 4.80e−9 | 2.66e−8 |
| Current raster subset, grayscale | .859598 | 3.197275 | .082285 | .365844 |
| Raster corrected start only, equal tile means | .016693 | .177308 | .001675 | .030279 |
| Separate raster chromatic statistic, same support | 1.008710 | 1.074001 | .109685 | .119012 |

Nominal support 720p 56.89% compute, 0.868% raster; 1366×768 49.98%, 0.933%; 1080p 75.85%, .556%; 4K 88.49%, .498%. These are exact CPU geometry predictions, not device results.

Temporal control: cyclically translate same bright strip over 121 frames at 1920×1080, exact mean1.2 constant. Existing modeled compute target ranges .2–1.45; raster .2–2.7. At 2/s,60Hz, min/max .05/10 (inactive here), modeled adapted compute luminance .960–1.414 (max .322EV departure), raster .529–1.630 (max1.182EV). Full mean constant. No claim that smoothing should change; preserves actual arithmetic where both clamping variants coincide. No performance or real game data.

## Isolated future native visual fixture
`native_fixture/project.godot`, `probe.gd`, `analyze.py`; GDScript parsed successfully in official Godot 4.8's CPU-only `--check-only`; shader rendering/driver not exercised. No native result yet. Use the exact candidate and stock binaries later with actual Vulkan on isolated scratch, not project saves:

```sh
godot --path native_fixture --rendering-method forward_plus --rendering-driver vulkan --fixed-fps 60 --script res://probe.gd > native.log
python native_fixture/analyze.py native.log
```

Window path needed for actual rendering; do not use headless dummy renderer. Probe uses a synthetic unshaded quad in an isolated 3D SubViewport, full-size constant radiance/left or right 20% bright strip with matching area, centered strip control, center at x=.3 unaffected by either bright strip. Linear tonemapper, manual-disabled controls then auto-enabled transition forcing immediate exposure version update; early and late samples. Native fixture compares RGB output centrally, not hidden GPU buffers. Manual capture verifies bright sides and same neutral probe, auto positive control checks change from constant image, settle check early/late verifies convergence, mirrored strips should match under exact full-image metering. At 64×64 ideal compute coverage full, odd and common resolutions reveal asymmetry if arithmetic reaches display; any failed controls invalidate receipt. Repeat same binary and settings, capture logs; if actual results differ from predictions investigate ordinary visible render behavior only. Two-code tolerance is conservative diagnostic, no performance/native integration. Actual source still unchanged. Before any merge, independently review intended full-frame statistic, source allocation, boundary validity, single-stage/resize and final smoothing, and matched native baseline vs patch. This research is evidence, not an implementation authorization.