# Oblique vector displacement native fixture (review only)

Companion to [certified oblique vector displacement](https://github.com/kasherdata/Mathdot/tree/3db4299611f2bb3ba0bb899276cbf3d4c4d073db/mathdot/research/certified-oblique-vector-displacement). Fresh 0609fff board / f76a70a3 blob checked; no production engine or Cloud Claude relief files touched. This is an isolated synthetic asset comparison, **not an engine patch and not GPU-runtime decoding**. Native GPU execution deferred until Claude has access to the PC.

## Art and exact physical scope

Two deterministic original 0.44×0.38m raised ornament panels, 16,641 vertices / 32,768 triangles, generated with known vector displacement and genuine overhangs. Dense geometry is authoritative; no invisible invented detail. The global director has 12-bit height with 0/4-bit tangential residual, and 9×2 binary32 polynomial coefficients. The per-chart older q16 height director has canonical q16 boundaries and 0/4-bit tangential interior residual. Both actual bit-packed files (base64 for text-only GitHub transport) are included, with original exact decoder/regenerator; each field round-trip verified. File size below is decoded binary, not base64 text length.

| fixture | global bytes | global zlib predictor model | per-chart bytes | global max triangle normal error vs dense |
|---|---:|---:|---:|---:|
| ornate | 25,046 | 18,848 | 36,674 | 1.3775° |
| ornate_chip | 41,687 | 27,116 | 52,550 | 1.8911° |

Global source bit stream SHA256:
- ornate: acff0bf96db34b48a36b91235ba492423f6ec1abb5440961812a328595107e89
- ornate_chip: 0d1a7f07e7f54159225068d465d3e3b707977dd51c3179ad8b313e04cfabbd41

Per-chart streams:
- ornate: 3c817203101422f3e98e1637fbb65633425ab514ea71b2ec346db735a135fe08
- ornate_chip: 5ce975bb408e99f0b98d0e1fe7bb5a01d31d77025e3d2bf12b6c0d50d103b4d6

Both exact original positional/normal and oblique projection guards apply again after actual unpacking. Global decoder explicitly uses F32 separate arithmetic. Its geometric normal/position pass does not imply GPU compiler precision. For reproducibility, regenerated fits may differ at last bits on another BLAS; retain the checked streams and hashes if asserting bit equality. Source generator here currently re-fits and checks real packed roundtrip; the included streams are reference fixtures, not external input to the program.

## Source packing vs full engine resource vs actual render cost

**Every dense version has the same 32,768 real triangles.** Explicit binary expanded float32 position+normal+uint32 index file is 792,608 bytes including 8-byte header. Godot native serialized .res for each dense variant is 530,041 bytes; all variants construct identical counts and array format. Neither source bit savings nor zlib model is resident VRAM savings. Godot may use its own runtime buffer encoding and sharing; only actual GPU memory counters can settle footprint. A native compressed mesh with fewer triangles should win vertex cost. Our native lower-density mesh budget chooses actual meshopt triangles on an *explicit proxy of 16 B vertex + 6 B triangle*, not the actual full .res size, and uses resident geometry normal. For ornate proxy 24,384 B, 1,448 triangles, actual .res 28,921 B; ornate_chip 41,604 B proxy, 2,678 triangles, .res 48,601 B. Actual native vertex codec q16 position stream sizes 71,034 and 71,037 B (position only scales included; indices implicit) plus separate normals and actual GPU buffers, not same-format end-to-end compression. Uniform vector12 is 74,897 B; strongest channel-specific prior ornate_chip vector had 70,738 B. The earlier exhaustive study documents ordinary equal-eligible conventional SVD and channel controls; here SVD rank is chosen by compact raw byte budget (24,768 B and 41,280 B), and ordinary direct uniform vector fits 24,974 B and 37,455 B. Neither budget fit passes exact triangle-normal guards. These are explicit comparator configurations, not exhaustive strongest commercial codec. Full geometry + rich texture/material would have additional costs.

## Verified tests

Official cloud Godot 4.8.0 (6b1d9928d) headless validates **16/16** native ArrayMesh constructs, finite position/normal and index range, AABB encloses all points, surface counts, actual .res write/reload. `native-validation.log` reports measured resource bytes and explicit expanded proxy, not real driver VRAM. No native GPU rendering in this run.
224 independent original CPU raster comparisons: 2 assets × 4 cameras including grazing × 4 moving poses × 7 alternatives. Moving transforms and lighting proxy are pinned to the preceding study. Means over 16:
| Asset / method | mask error % | motion error % | mean depth RMS mm | mean smooth normal p95 deg | shade RMS |
|---|---:|---:|---:|---:|---:|
| ornate global | 0 | 0 | .221 | .151 | .00650 |
| ornate q16 per-chart | 0 | 0 | .033 | .010 | .00029 |
| ornate vector12 | 0 | 0 | .266 | .182 | .00766 |
| ornate native meshopt q16 position | 0 | 0 | .082 | .042 | .00269 |
| ornate equal-byte SVD | .394 | .303 | 4.792 | 21.742 | .10740 |
| ornate equal-byte direct vector | 1.034 | .737 | 10.369 | 58.405 | .19781 |
| ornate lower-triangle meshopt | 1.106 | .770 | 11.053 | 94.052 | .29157 |
| ornate_chip global | .00081 | .00053 | .479 | .307 | .01341 |
| ornate_chip q16 per-chart | .00161 | .00131 | .401 | .276 | .01356 |
| ornate_chip vector12 | .00081 | .00053 | .405 | .183 | .00895 |
| ornate_chip native meshopt q16 position | 0 | 0 | .102 | .043 | .00262 |
| ornate_chip equal-byte SVD | .148 | .113 | 3.128 | 7.119 | .06344 |
| ornate_chip equal-byte direct vector | .211 | .143 | 4.929 | 15.630 | .08990 |
| ornate_chip lower-triangle meshopt | .682 | .485 | 8.637 | 75.076 | .24143 |

Software raster computes mask/motion union discrepancy and common visible depth/normal/shade, not a perceptual score. Exact geometric guard only bounds affine geometry points/triangle normals; pixel visibility discontinuity near a fold can amplify depth errors. Results are strictly original synthetic, no real art survey, no GPU gain. The chipped global direction sacrifices a little normal fidelity vs a larger conventional vector, but strong total quality under tighter authored storage.

## Reproduce locally on disposable checkout

1. Copy only source files (study.py, guard.py, globaldir.py, render.py, native.cpp, codec.cpp, top.cpp, raster.cpp) from previous pinned branch to an empty scratch directory. Obtain exact public MIT Godot meshoptimizer files from pin 6b1d9928daae3867beddb1110a99468b4b09cf34 in scratch `meshopt/` (see previous study README for blob IDs).
2. Compile with C++17 and -O3: native.cpp + meshopt/simplifier.cpp + meshopt/allocator.cpp to native; codec.cpp + meshopt/vertexcodec.cpp + meshopt/allocator.cpp to codec; raster.cpp to raster. top.cpp is optional for this fixture. Copy this prepare.py into the same scratch directory. Run `python prepare.py fixture-assets` with NumPy/SciPy (deterministic author source, actual meshopt wrappers). It emits 16 .meshbin files, four true packed streams, 32 camera raster text inputs, manifest. Source unpack uses fixed known 129×129 dimensions; not a generic external-file decoder.
3. Put this branch project.godot and scene.gd into an isolated project directory. With Godot/Mathdot official or matched branch executable, create an empty output directory, then run on cloud or PC:
```
godot --headless --path fixture-godot -s scene.gd -- assets=ABSOLUTE_ASSET_DIR mode=validate out=ABSOLUTE_OUTPUT_DIR
```
4. PC Claude only, when authorized, run actual graphics shots (not headless) with same engine build/backend, resolution and renderer selection, e.g. `godot --path fixture-godot --rendering-method forward_plus --rendering-driver vulkan --disable-vsync -s scene.gd -- assets=ABSOLUTE_ASSET_DIR mode=shot kind=ornate method=global camera=0 pose=0.333333 frames=1 out=ABSOLUTE_OUTPUT_DIR`. Sweep 2 kinds, 8 methods, 4 cameras, poses 0, 1/3, 2/3,1. Repeat on D3D12 only on matched supporting Windows build. This fixture's Godot camera and light are intentionally independent of CPU raster light; compare each native variant vs its native reference, not exact CPU pixels. `mode=bench copies=1/64/576 frames=120` shares the same mesh for repeated instances and moves view; record GPU timestamps with native profiler, frame-time p50/p95 across multiple randomized runs and VRAM/primitive counters. Logs report basic native FPS/primitives/video/buffer memory only; actual GPU pass timestamps require profiler. Full panel scene camera expands approximately with grid count, not a fixed pixel-work microbenchmark; include same fixed visual coverage controls before performance claims. Actual scene draw loop has not been GPU exercised, so verify shot completion once before matrix. No tests run on user's PC.
5. Keep global q12 if strict actual visual tolerance + complete asset disk savings merit coding the production import path. A live GPU reconstruction variant would need integer sample stream, actual shader decode, geometric normal reconstruction and conservative authored bounds, with strong native vertex fetch comparison; no such shader or producer is implemented here. On expanded .res builds, the primary benefit is transport/asset representation only and can vanish on disk/resident expansion. Do not deploy to default engine. 
