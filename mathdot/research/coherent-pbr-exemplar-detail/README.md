# Coherent high-resolution PBR material detail from authorized exemplars

**Quality-first offline art workflow, conditional artist use only.** This is an explicitly authored new material microstructure detail, not a reconstruction of specific missing pixels, universal upscaler, asset codec, shader repair or game-engine feature. If actual high-res native maps exist, they remain the first choice. Applies when a coarse material and a separate coherent representative same-material exemplar are available, and the artist wants realistic fine detail rather than exact original marks. Protect unique grain direction, cracks, knots, seams, logos and authored boundaries. No engine, PC, GPU, main, board or claimed-file changes. Verified public source research and actual CPU shading, no proprietary code.

## See the actual pictures first

[**Compact matched stone/wood close-ups**](results/paired-closeups.jpg), 4×2 actual 256px CPU rendered comparison panels: known 2K high-res source crop, coarse bicubic, strong conventional seamless repeated detail tile, coherent conditioned PBR. Same view and light, no image generator. Full rock, wood and deliberately adverse plaster 7-column ×2-view panels:

- [Weathered rock](results/rock_04/look.jpg) · [albedo/normal preview](results/rock_04/maps.jpg) · [grazing motion](results/rock_04/motion.jpg)
- [Wood floor](results/wood_floor/look.jpg) · [albedo/normal preview](results/wood_floor/maps.jpg) · [grazing motion](results/wood_floor/motion.jpg)
- [Rough plaster](results/white_plaster_rough_01/look.jpg) · [albedo/normal preview](results/white_plaster_rough_01/maps.jpg) · [grazing motion](results/white_plaster_rough_01/motion.jpg)

**Taste judgment:** coarse stone looks smeared; all detail-map alternatives restore believable small granules, conditioned panel subtly more sharply pitted than tile. Wood's grain is visibly back, but the exact narrow plank seam and unique grain of the actual source are not recovered. Conventional tile and conditioned panels look close at this crop scale; a larger surface exposes the repeated tile pattern. Plaster can look convincingly rougher but is too pitted vs the actual reference at full strength, so refuse for source-matched fidelity. Optional artist-intended rougher material is a separate choice, not a fidelity win. These pictures are the CPU render, *not* hardware screenshots. Map previews are JPEG; actual lossless candidate texture PNGs in results/<material>/conditioned_multiscale.

## Source, model and comparisons

Actual 2K CC0 Poly Haven `rock_04`, `wood_floor`, `white_plaster_rough_01` Diffuse/GL normal/Rough maps, original API MD5 verified and SHA256 pinned in sources.json. Three nonoverlapping material source regions: per family 512² trained patch area at (128,128), 256² heldout at (1408,1408), coarse64 by exact block mean. No use of heldout high-frequency detail in candidate selection: only its coarse map. Original source map resolution is 2048²; PIL imported RGBA color/normal at 8-bit, grayscale 16-bit roughness preserved when available. Positive-Z normal represented as slope x=-nx/z, y=ny/z, no near-horizon source normals in these three. Actual high-res reference uses reconstructed positive Z and matched quantized native maps.

Candidate splits the known exemplar into middle and fine residual bands at 2× and 4× scales. Co-index albedo linear RGB, tangent slopes and roughness, preserving their spatial correlation. 961 real 32² exemplar patches per family, stride16, compare 8×8-coarse descriptor alignment and overlapping residual seams, select same patch and blend weights for every channel/band. Variance restoration bounded, patch repeat penalty; no arbitrary image detail claim. Baselines: genuine source; high-quality coarse-only bicubic; high-quality periodic seamless 64² detail tile built from joint exemplar bands, variance matched and repeated; unconditioned overlap quilt same multiscale model; hard per-cell conservation and sampled-smooth conservation; optional residual-only gradient projection. Full native textures generated offline at 256² (16× pixels vs64²), ordinary standard PBR slots, no runtime custom decoder. Actual GPU residency depends on native selected formats; no performance claims. Independent code informed by Efros/Freeman image quilting and Hertzmann Image Analogies, Heitz/Neyret stochastic blending (public paper links PLAN). Read pinned RESEARCH_LEDGER.md and FAILED_RESULTS.md before continuing: prior macro mean hard subtraction seams and stochastic failures on structured marks, explicitly tested here rather than repeating prior spectral/codec work.

### 1. Visible finer surface detail, with actual measured CPU render

All material variants use quantized sRGB albedo, reconstructed normal XY and linear roughness, explicit mip averaging/4-tap elongated CPU sample, same plane/GGX dielectric direct illumination & ambient, 256px close and 55° grazing views, matched subpixel phase (+.37,+.23 texels). No geometry self-shadow, parallax, GI, true anisotropic hardware kernel, GPU or game scene. Render edge RMS measures amount of visible local detail, *not quality by itself*.

| CPU grazing shaded edge RMS | true high-res | coarse only | seamless tile | unconditioned quilt | conditioned smooth |
|---|---:|---:|---:|---:|---:|
|stone|.025155|.010080|.022034|.021079|.022670|
|wood|.004569|.000964|.004585|.004471|.004763|
|plaster|.009471|.001936|.013371|.012125|.013809|

Applies only when coherent representative source detail is artist-approved. Conditioned stone 90.1% of actual grazing edge amount vs coarse40.1%, tile87.6%; wood104.3% vs coarse21.1%, tile100.4%. Stone/wood texture detail restored relative to blurred coarse; standard tile already very strong. Plaster146% of reference, **refuse source-fidelity full strength**, no automatic amplitude detector established. This is a visible quality exhibit not mean error improvement. Actual output per-pixel albedo RMS to known original worsens vs bicubic for stone .08190 vs .06404, wood .03836 vs .02956, plaster .06382 vs .03692, as expected for different plausible texels; normal correspondence likewise worsens. Use real source when available.

### 2. Repeat pattern, coherence and motion (measured CPU material/render)

Applies to larger visually repeating stochastic/coherent surfaces, not unique motif recovery. Measured autocorrelation of high-frequency luminance at 64-pixel repeat displacement:
- seamless detail tile near1 (stone .994/.994, wood .99997/.99997, plaster .99977/.99978); conditioned stone .010/.009, wood −.029/.025, plaster .031/.045, close to true high-res reference near0. Unconditioned quilt also removes repeat; conditioning is not necessary solely for repetition.
- Conditional coarse descriptor mean error vs unconditioned stone 1.841→.788, wood .898→.207, plaster .780→.305. This is actual matching metric, not proof original pixels recovered. Cross-channel residual correlation Frobenius RMS error vs true (luminance/rough/slope magnitude): conditioned stone .024 vs tile .067, unconditioned .059; wood .014 vs tile .0078, unconditioned .0080; plaster .014 vs unconditioned .0097. Conditioning is not uniformly superior.
- CPU grazing temporal RGB RMS true / coarse / tile / conditioned: stone .01885/.00716/.01607/.01669; wood .00529/.000937/.00522/.00508; plaster .00561/.00109/.00790/.00826. Detail motion variation restored vs coarse but plaster overshoots and no exact temporal pixel match. No native interpolation/shimmer/TAA verification.

### 3. Mathematical macro conservation and bounded native map export

Applies to these defined float-domain 4×4 cells and same native slope representation. Prior ledger explicitly warns hard mean subtraction can cause seams. Direct comparison uses exact bounded per-cell mean correction: analytic C1 tensor bubble sampled at texel centers, monotone bisection with clip for legal albedo/roughness; linear slope shift. Exported bilinear texture is **not guaranteed C1**. Float mean max <1.7e−12 across conditioned real crops, randomized bounded projection witness <2e−8 and exact periodic synthetic gradient projection agreement ~1e−15. Hard→smooth measured macro slope boundary ratio stone .9153→.9073, wood .9554→.9511, plaster .8980→.8827. Small changes, not a visible seismic improvement; reference ratios .9088/.9145/.8414 respectively, retain prior seam caution. All methods have limitations in coarse/cross-cell representation. Quantized actual candidate PNG export measured max coarse linear RGB error .001281, roughness .0012255, slope .006125; no invalid XY disk or reconstructed z<.05 in exported candidates across 196,608 candidate pixels. Thus exact float conservation does not give exact native quantized means; audit quantized-coarse-audit.json.

### 4. Optional physically consistent gradient residual, not full relief

Applies only if target microstructure should be derived from a single continuous height potential. Alternating periodic FFT gradient projection with orthogonal zero-mean coarse residual projection, 64 passes. Residual curl RMS stone .11137→.001497, wood .01939→.000338, plaster .02229→.000251; slope energy norm retained 82.7%/91.7%/72.2%. Not exact integrability at finite passes, low base may itself not integrable, no actual displacement, collisions or physical relief, source normal isn't assumed integrable. Actual visual variant softens some fine normal detail; HOLD as universal shortcut, optional artist physical consistency. Do not claim GPU or geometry gain.

## Reproduce and use

```sh
python fetch.py rock_04
OPENBLAS_NUM_THREADS=1 python synth.py rock_04
python fetch.py wood_floor
OPENBLAS_NUM_THREADS=1 python synth.py wood_floor
python fetch.py white_plaster_rough_01
OPENBLAS_NUM_THREADS=1 python synth.py white_plaster_rough_01
python paired_sheet.py
OPENBLAS_NUM_THREADS=1 python quantized_audit.py
```

Python NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0. Each material full synthesis + comparisons + file output 14.8–17.4s measured single cloud CPU run; not GPU, not target PC. Results are actual rendered JPEG panels and actual conditioned native maps (sRGB albedo PNG, GL tangent normal PNG linear/not sRGB, roughness PNG linear). Candidate rough plaster maps are provided as an adverse demonstration, not approved default. Import as regular PBR material under matching source scale; no custom code at runtime. Quantized coarse audit and absolute source-error metrics are included to prevent confusion with recovery. Artifact-manifest.json records exact SHA256. Earlier first rock hard-domain result archived separately before prior ledger smooth comparison; final source and results are the full revised run. CC0 materials explicitly identified in sources.json and original URLs license; no private/protected asset fetched. No actual GPU render/sampler performance, engine implementation, arbitrary upscaling, artist approval or PC testing claimed. Recommendation: keep real high resolution if available, consider this offline artist detail generator for authorized stochastic/coherent material regions; compare ordinary seamless quilting/tile first, conditional route when avoiding repeated marks or preserving coarse descriptor alignment, **never auto-generate all materials**, protect source unique details. Judge at actual game viewing distances and lighting before integration.
