# Lanczos image filter traversal and coefficient reuse (research only, HOLD)

The mathematical separability of the current image resampler makes two apparent optimizations possible: hoist the tap-weight sum (same per destination coordinate), and change the loop traversal to walk contiguous rows, keeping each pixel's tap order and division. The experiment **rejects both as general exact substitutions** because ordinary fused compiler modes change represented outputs and measured time gains are not universal. No engine changes, no user PC, no GPU claims, no new proof claim.

## Pinned implementation

[Image::_scale_lanczos source](https://github.com/kasherdata/Mathdot/blob/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/core/io/image.cpp#L1143-L1265), blob 70951cc540bf81ae262bcbcf82ecf0f5cc0a8daf, verified in both current Mathdot 4.8 and edf98d6e8 native build. The source computes one kernel per horizontal destination x, then loops over y (strided writes), repeatedly accumulates sum of kernel weights, divides each channel; vertical pass computes kernel per destination y, loops over x, then repeats the sum. Image source already filters separably; this is loop traversal and invariant reuse, not a new resampling kernel. Source handles edge clipping by first/last source coordinate and normalization of remaining taps; no change to support radius, float center arithmetic, alpha, raw sRGB-coded channel behavior, final clamp/rint, conversion to half, or other interpolation modes.

Modes in `probe.cpp`: 0 extracted existing source with allocation stand-ins, 1 exact same loop nesting with float weight sum hoisted in increasing tap order, 2 horizontal row-major with precomputed clipped axis offsets/tap values and sums, vertical contiguous channel row accumulation; final divide same sum, each per-scalar accumulation in source order. 3 negative control dividing weights by sum before accumulation (mathematically equivalent real formula, not equivalent float code). `extract.py` reads original kernels and half conversions from the inspected engine checkout; no modified production file is stored. All channels treated independently as source; no newly introduced linear-light/premultiplied-alpha semantics.

## Actual native controls

`generate.py` seed 82391, 288 native Image.interpolate Lanczos resizing cases, 72 each U8, float32, half, U16, 1–4 channels; 18 sizes per type/channel (one-pixel axes, odd dimensions, severe reduction, enlargement, mixed axes, constant and edge impulses, alternating samples, random, ramps, negative/HDR float). Output 2,444,680 scalars (611,170 per storage) /5,500,530 bytes. Official Godot 4.8 stable 6b1d9928d and Mathdot custom build edf98d6e8 outputs byte-identical SHA256 4bca25e0bc839adc98006ac18a2dc8c326d2edf5a6b4f520bdd8089cb36f1ed3. Input SHA256 f983e263436438b7305a2b4b5011f9ebc2a42bf1d38f2f150ef578d5f9a937e4. This is actual native baseline only, not candidate linked into native.

GCC14.2 -O3 -fno-math-errno -ffp-contract=off extracted source matches native exactly. All 2,444,680 mode 1 and 2 outputs exactly agree with this compiler mode's source. Negative normalized-kernel mode 3 disagrees U8 21, F32 463,853, F16 4,104, U16 1,135.

**Disproof in strong compiler mode**: -O3 -march=native -fno-math-errno -ffp-contract=fast extracted source differs from prior native (itself compiled differently). Compare each candidate to ITS OWN current source baseline:

| storage | source-vs-native | hoist-vs-source | row cache-vs-source | normalized-vs-source |
|---|---:|---:|---:|---:|
| U8 |0|0|0|21|
| F32 |192739|76220|132974|450554|
| F16 |316|31|15|4133|
| U16 |417|274|333|1192|

Additional large RGBA8 bench images row cache differs 65 bytes (8 workloads); both alternatives differ extensive F32 outputs. With -fno-tree-vectorize, hoist agrees source, row cache still differs 18,861 F32,15 F16,35 U16. Exact source operations do not imply compiler-level bit invariance when loop shape changes fused operations and vectorization. Do not disable vectorization or fusion globally.

Separate raw exceptional input `special.py`, 48 images/11,880 F32 outputs (±0, smallest denormals, max finite, ±inf, NaN payloads). No-FMA modes 1,2 have differing NaN payload words from source (4,210 and 4,514), no classification or non-NaN pair bit differences; actual native vs source also 450 payload differences. Mode3 has one classification and four non-NaN bit differences. These are not blanket support for exceptional values; no promise payload parity. `probe_special.cpp` adds classification counters.

## Timing and memory

Full standalone output buffers, allocations, source kernel loops, setup, all channels and both passes included; excludes Image wrappers/format conversion/import, GPU upload, multithread scheduling. Five alternating runs each, median ms below. Rows are ordinary synthetic RGBA workloads, not traces of actual game. No-FMA row caching faster in 15/16 groups, one F32 half-downscale regression. FMA strong source differs by compiler and often faster already; cache can regress substantially. Do not use selected timing groups as promotion rule.

| input→output | U8 no-FMA source/hoist/cache | F32 no-FMA | U8 FMA | F32 FMA |
|---|---:|---:|---:|---:|
|64²→128²|.515/.519/.464|.245/.331/.226|.254/.270/.199|.102/.126/.110|
|512²→1024²|39.394/35.003/29.456|19.459/23.093/16.506|12.205/14.328/10.612|13.144/17.109/13.278|
|1024²→512²|35.279/37.672/29.036|23.017/21.076/27.085|15.816/13.252/14.723|19.530/16.672/14.426|
|1024²→1031×1023|49.958/52.048/47.783|36.810/39.916/34.702|19.427/23.937/22.581|33.925/34.622/27.525|
|1024×256→333×768|12.871/14.293/9.837|5.300/6.253/4.693|5.078/3.985/7.155|4.491/4.426/4.304|
|256×1024→768×333|31.998/34.437/25.362|27.201/27.063/18.674|30.678/25.051/14.633|18.654/23.112/12.497|
|2048²→257²|98.195/96.657/73.941|79.444/66.012/47.695|46.592/42.256/57.328|70.320/59.634/39.924|
|2048×32→17×1024|1.561/1.599/1.522|1.120/1.042/.918|.567/.603/.797|.842/.753/.673|

Shared cloud noise; no engine FPS improvement claimed. Existing full horizontal float buffer remains 4*src_height*dst_width*channels bytes. New row cache adds an extra full float destination row, per-axis first/offset/sum metadata ~12 bytes per output coordinate, and kernels preallocated up to 4*d*min(s,2*half_kernel) bytes per axis plus metadata (actual clipped support can be smaller). Hoist mode has no persistent added buffer. Need memory budget and limits in any future larger design.

## Reproduce
```
python generate.py
godot --headless --path . --script run.gd -- cases.bin official.bin
python extract.py /path/to/Mathdot
g++ -std=c++20 -O3 -fno-math-errno -ffp-contract=off probe.cpp -o probe
./probe cases.bin official.bin
g++ -std=c++20 -O3 -march=native -fno-math-errno -ffp-contract=fast probe.cpp -o probe_fma
./probe_fma cases.bin official.bin
g++ -std=c++20 -O3 -march=native -fno-math-errno -ffp-contract=fast -fno-tree-vectorize probe.cpp -o probe_novec
./probe_novec cases.bin official.bin parity
python special.py
godot --headless --path . --script run.gd -- special.bin special-native.bin
g++ -std=c++20 -O3 -fno-math-errno -ffp-contract=off probe_special.cpp -o probe_special
./probe_special special.bin special-native.bin parity
```

HOLD. No exact source patch recommended. Future measured image-processing priority may justify opt-in explicitly tolerance-based method against full color/reference metrics, but current engineering evidence does not demonstrate enough robust benefit to push a different output. 
