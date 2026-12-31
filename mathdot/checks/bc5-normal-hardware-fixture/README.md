# Native BC5 normal map quality hardware fixture

**Research fixture, no engine changes.** Four large heldout 128² CC0 OpenGL normal-map crops (wood_floor, fabric_leather_01, denim_fabric, rock_04), same explicit box-rounded RG8 mip chain, actual official Godot 4.8 CPU native BC5 vs exact independent per-channel encoder from prior 32² study. This is a normal-map quality setting at equal native compressed format and mip count, not a new decompressor, geometry feature, or guaranteed FPS gain. All assets are actual packed binary files in this repo. Godot source pinned bf41ec6f404134866689e719403b9dfd13d73247; board 0609fff900b3248dff0a9f7833708931435fbbd1. Prior exact palette validation: review/filtered-bc5-normal-encoding @5bf4b0aee9228e8d3161ff64f20e997a34c5ebd5. No joint-angle default.

## CPU evidence, recovered rerun

Each source crop at (576,800) is nonoverlapping with prior 32² development and heldout crops. Original CC0 1k map URL, SHA256 and API MD5 are checked by fetch_sources.py; sources.json records provenance and author consent is not needed for CC0. Exact source RG8 + 8 mips **43,690 B**, each BC5 **21,872 B**; all actual source, CPU-native and exhaustive payloads total 349,736 B across four cases. Native Godot Image.compress(S3TC,NORMAL) invoked once on actual full chain, GPU compression explicitly disabled for baseline. Actual CPU-compressed bytes independently decoded by Pillow 13; previous exact audit covered all 524,288 integer palette entries and actual Pillow agreement. Shader reconstructs Z from sampled XY (Godot scene_forward_clustered.glsl:1503–1508). Actual GPU interpolation precision may differ. Reference normals use source XY and ordinary z reconstruction, not raw supplied Z, not actual Godot importer-generated mips. All 16,384 random query positions each material measured after mip interpolation, plus independent fractional phases and 8-tap elongated proxy. Actual full pipeline lighting and hardware filtering remain unproven.

| material | CPU native point RMS° | exhaustive | CPU native trilinear RMS° | exhaustive | native elongated proxy° | exhaustive |
|---|---:|---:|---:|---:|---:|---:|
|wood|.9464|.1737|.6640|.03155|.7751|.02053|
|leather|.9207|.5247|.6574|.1062|.7663|.07123|
|denim|.7506|.3948|.7530|.1239|.6633|.1150|
|rock|2.4145|1.5520|.8617|.4253|.7467|.3278|

Arithmetic mean across four materials: point 1.2581→.6613° (−47.4%), random trilinear .7340→.17175° (−76.6%), heldout phase .7285→.16965° (−76.7%), elongated proxy .7379→.13365° (−81.9%); motion vector residual .0020306→.0012828 (−36.8%). Equal BC5 bytes, same native hardware decode and same material. These are CPU modeled full-chain texture/shading errors, not screenshots, GPU timing or guarantee. Raw cpu-metrics.json includes point/tail/angle/diffuse/GGX-shaped and temporal controls. Compare actual Godot CPU baseline, not a claim of beating GPU Betsy. Native source module core/io/image.cpp:3292–3343 attempts GPU compressor when configured then falls back; modules/betsy/image_compress_betsy.cpp:833–841 emits verbose receipt after successful route.

## Offline exact search improvement

For integer decoded values, channel SSE depends only on histogram of 16 texels. Feasible incumbent from small min/max neighborhoods; each of all legal endpoint pairs is examined unless a nonnegative partial cost already exceeds the incumbent, or equals it with an endpoint not lexicographically earlier. An exact zero incumbent permits stopping only after earlier pairs are examined. This preserves the exact exhaustive endpoint/tie; indices independently recomputed in original order with first-index tie. Histogram cache key is sorted 16 source bytes, collision checked by string equality; no collision approximation. Cache local to mip, shared between channel blocks. All 10,936 actual channel blocks plus 80 random/constant/adversary and 32 permuted-histogram channel blocks: identical serialized bytes in all three algorithms. Permutation control 31/32 cache hits, wood base 184/2048 hits, other real base crops zero. Both full scan and pruned methods independently construct palettes; independent prior Pillow exhaustive audit validated the integer palette. No guarantee exact GPU reconstruction or global angular optimum.

Recovered isolated aggregate timings, single cloud run (alternated mode order per mip, noisy and not target PC): full scan 22.10 s, pruned 13.46 s (1.64×), pruned+local cache 12.09 s (1.83×); base 128² wood 3.16→1.42→1.29 s, leather 3.22→2.73→1.89, denim 3.13→3.12→3.48 (cache harms), rock 7.45→3.44→2.85. Score term count 11,467,227,136 →806,782,799 (−92.96%) →795,009,801; weighted histogram terms cost more than simple source-pixel terms, this is not equal operations or guaranteed wall reduction. Precomputed table ~32 MiB plus palette, setup .089 s in this run, no runtime table. Strong candidate is pruned exact offline quality mode, cache conditional if repeated histogram prevalence; do not default costly whole-material encode yet. First run also completed but cloud scratch reset before raw archive: these are the independently recovered rerun's complete receipts. Native four BC5 hashes and rounded CPU figures match first observed result. No claim lost raw logs recovered.

## Hardware-ready fixture

- rd_probe.gd: explicit native R8G8_UNORM or BC5_UNORM_BLOCK texture, identical shader and sampler state across all three formats/tier choices, real format support guard, exact full mip data/hashes. 34,133 query rows per mode: all 21,845 point centers in all mips via texelFetch, 4,096 randomized trilinear, 4,096 block seam phase, 2,048 out-of-range clamp/wrap, 2,048 around half-texel phase; actual native textureGrad 8× anisotropic sampler and motion sample at every row. Output separate binary receipts per mode, GPU analyzer compares exact query headers and rejects nonfinite. Native sampler's anisotropic filter is the target; no CPU substitute claim. shaderc offline opt0/opt2 compiled both (7,692 / 5,416 B SPIR-V, 4 native sample sites plus 1 texel fetch, same shader in every mode). Actual RenderingDevice runtime compile/backend and readback not yet executed.
- scene.gd: ordinary **StandardMaterial3D**, normal_scale=1, normal_enabled native texture, no custom decompression or user shader. PlaneMesh tangent basis, same material albedo/roughness/lighting/mesh in each tier. Roughness .25/.6, linear and anisotropic, one panel or 576 repeated panels. Fixed camera path ranging 8–62° elevation and lateral/subpixel motion. Disable temporal/MSAA/LOD for isolated visual reference; target per-frame CPU/GPU/wall and draw counter; require ≥90% nonzero GPU timing. Screenshots after timing: overhead, ordinary, grazing, grazing_next. Real game layer needed to validate on complex moving textured objects under actual lighting. Resource checks passed 24 manifest/hash and native Image mip/byte checks; 24 recovered actual headless standard-material scene constructions (all four cases × all three tiers × close and dense); all three headless hardware/Betsy/display paths intentionally exit2. No actual GPU pictures, FPS, real driver/RD compilation, or PC activity.
- native.gd --gpu-betsy and PowerShell -TryBetsy are future optional real native importer-compressor comparison. Requested flag and output bytes alone cannot establish Betsy path. Matrix includes the tier ONLY if verbose log contains four exact successful 128×128, 7 mip Betsy route receipts; otherwise labels possible fallback and excludes it. Native CPU already measured. Software driver GPU route was not run here. PC GPU test includes actual native BC5 hardware decoding and actual native GPU compression, rather than an emulated format. Do not label output Betsy simply because the project setting is true.

## Run

Actual payloads already included, no external download required for hardware acceptance. CPU validation:
```sh
godot --headless --path . -s rd_probe.gd -- --validate-only=1
godot --headless --path . -s scene.gd -- --scene-check=1 --case=rock_04 --tier=exhaustive.bc5 --grid=24 --filter=aniso --roughness=.6
```

Optional regenerate offline full source from CC0 hashes:
```sh
python fetch_sources.py
c++ -O3 -std=c++17 -shared -fPIC search.cpp -o search.so
OPENBLAS_NUM_THREADS=1 python prepare.py
godot --headless --path . -s native.gd
OPENBLAS_NUM_THREADS=1 python analyze.py
python compile.py > compile-results.json
```

PC Claude (actual display and Vulkan/D3D12 build, serial; engine console path real):
```powershell
.\run_matrix.ps1 -Engine C:\Path\To\Mathdot.console.exe -Driver vulkan -Out .\results-vulkan -TryBetsy
.\run_matrix.ps1 -Engine C:\Path\To\Mathdot.console.exe -Driver d3d12 -Out .\results-d3d12 -TryBetsy
# Add -Scenes for the full long optional visual/timing matrix (ABBA native/exhaustive plus source; 4 materials, 2 filters, 2 roughness, 2 grids).
```

For a short visual check run scene.gd individually with matching arguments across source.rg8, godot_cpu.bc5, exhaustive.bc5, --screens=1 and --grid=1 or24. Compare same phase screenshots against actual native RG8, normal and specular texture details, motion, seams and anisotropic behavior. Reject if angular/tail/temporal advantages disappear on hardware; match actual wider native importer GPU route if available. CPU metrics indicate a promising *offline quality improvement at unchanged native layout*, not faster frame rendering. Keep quality choice explicit and native fallback. License: CC0 Poly Haven sources https://polyhaven.com/license, original project images not accessed; Python Pillow MIT-CMU and NumPy BSD used via installed packages; independent code and public Microsoft BC5 block specification linked prior study. No engine, board, main or PC edits.
