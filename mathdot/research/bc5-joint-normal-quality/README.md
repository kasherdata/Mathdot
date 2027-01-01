# Joint angular BC5 normal-map compression (research only)

Actual native CPU Godot 4.8.stable.official.6b1d9928d, plus source-identical current Mathdot etcpak SSE code. No engine/default/importer/wrapper/runtime changes, GPU, private textures or real materials used. Explicit authored linear RG8 positive-Z tangent-space normal maps only, 4×4 aligned BC5 block, no mip chain yet. Not for arbitrary RG data, negative-Z maps, normal-depth !=1, transformed/interpolated TBN, object-space or bent normals unless separately validated.

Source anchors current Mathdot:
* etcpak ProcessDxtc.cpp blob ad456ae39840efc1db132064232b5d719b49f2a7, CompressBc5 line1024.
* modules/etcpak/image_compress_etcpak.cpp blob 0d5a484185d11050f18a8c51d8033e2a9c0692f3, target RGTC_RG and invocation around290.
* thirdparty/misc/bcdec.h blob 553c3ec5a8b99082956f6b2118d508ae384feb23.
* scene_forward_clustered.glsl blob d001bd4c55423da97066524ae892c890f3f6e7e7 lines1466–1473: RG expansion, positive Z reconstruction, TBN transform normalize. Local source blob hashes verified against current GitHub. CPU baseline actual official Godot and local SSE native bytes match on every tested block.

Prior art: [High Quality Normal Map Compression](https://diglib.eg.org/items/05ca254e-aca0-4377-895b-46636917ca52) studies 3Dc variations and angular quality; [Real-Time Normal Map DXT Compression](https://developer.download.nvidia.com/whitepapers/2008/real-time-normal-map-dxt-compression.pdf) discusses 3Dc/BC5. Our narrow adaptation preserves ordinary BC5 format and decoder, does not claim new compression format or world-first algorithm. Includes exact earlier Mathdot BC4 research kernel as a standalone local-search baseline, not unrelated code generation.

## Mathematics and choices

Actual shader reconstructs normal from positive-Z x,y: after remapping UNORM to [-1,1], n=normalize(x,y,sqrt(max(0,1-x²-y²))). Since z couples x,y, independent per-channel squared error need not minimize normal-direction error, especially near horizon. Chord squared error ||n−n_ref||²=2(1−cos angle) monotonic with angle. Degree-equivalent values are chord*180/pi, not exact angle. Treat original quantized RG8 as reference, not inaccessible prequantized geometry.

Native two BC4 channels compressed independently. Strong scalar baseline optimizes each endpoint pair in both BC4 endpoint modes within ±8 codes of channel extrema using exact rational scalar SSE. Then for fixed paired endpoint sets, joint candidate searches all 64 palette pairs per texel, selecting minimum normal chord error under ideal rational decoder, actual floor decoder or their sum. Three objective variants applied to native and scalar endpoint pairs. Follow with bounded endpoint coordinate perturbations ±1/±2, reassigning joint indices. 24 total visits/block; no global endpoint optimum. Strict conditional candidate requires both ideal and actual decoded angular SSE and worst texel no worse than native, and strictly better sum objective, else preserves native. Same 16 bytes. All actual decoded outputs verified against palette formula; actual GPU decompression precision can differ.

## Actual CPU results

Two authored synthetic corpora, each 8 families ×48 blocks: near-flat, smooth ridges, near-horizon, material-like angle edge, grooves, fine noise, difficult steep noise, constant. First uses independently randomized block phases, second fresh seed and coherent periodic analytic field across block boundaries. Both 384/384 actual Godot native compress bytes match C++ SSE, every 4-option decode format correct, CPU floor palette outputs match exactly; totals 768 blocks, 3072 actual decoded blocks and 49,152 normals. Native and candidate bytes identical after changing local output buffer to aligned uint64 storage.

| corpus | native RMS deg-equiv | strong scalar | joint strict | native max | scalar max | strict max |
|---|---:|---:|---:|---:|---:|---:|
| independent phases |6.36185|3.62610|3.08849|37.8442|24.6421|15.6380|
| coherent field |5.83093|3.35947|2.91322|38.1624|23.0005|14.6553|

Strict choice reduces actual angular RMS by 51.45% / 50.04% vs native, 14.82% / 13.28% vs strong scalar; zero observed per-block angular SSE/max regressions in either decoder. Unrestricted joint and scalar candidates can regress max; independent scalar not automatically safe. Near-horizon family first 12.44→7.36→5.83, second10.87→6.41→5.24. Constant stays native. Actual native CPU pure block encoder around .05–.1µs here, scalar ~33–66µs and joint additional ~97–178µs (instrumented passes under varying cloud load, not robust timing). A 4K image with ~1M blocks would take ~130–244s serial at these approximate kernel costs, plus asset overhead. Clearly offline quality tier only, not default import or realtime.

## Filtered image and motion

Bilinear sample linear RG first, then reconstruct direction as shader. Periodic 32×24 textures, 8192 UVs/family; first standalone strict joint reduces total actual filter SSE 348.46→65.41 and motion error108.52→30.05, but strong scalar filter max .135 is better than joint .182 and some families favor scalar. Pointwise texel guards cannot certify filtered normals. These counterexamples are preserved.

Hybrid starts raw, tries scalar per block in fixed order, then joint. Requires both ideal and actual decoder per-block SSE/max no worse than raw or current selection; 4096 fixed sample UVs across image plus fixed translation (.317,-.213) and both-decoder image filtered SSE/max/motion no worse than current. Independent different seed 16,384 UVs per image holdout. No fit to holdout. First 307 accepted scalar and69 later joint choices, second244 scalar and41 later joint. No held-out family regression vs baseline or guarded scalar in measured metrics, exact finite sample only. Repeated use of pairwise comparisons not a continuum guarantee.

| heldout actual CPU | native | guarded scalar | hybrid |
|---|---:|---:|---:|
| independent filter SSE |710.39|150.57|129.25|
| independent peak squared |.388|.158|.130|
| independent motion SSE |218.16|72.72|61.18|
| coherent filter SSE |651.72|188.91|130.53|
| coherent peak squared |.418|.196|.104|
| coherent motion SSE |160.26|73.41|57.56|

Hybrid quality evaluation is a Python research reference (whole image re-evaluation per block, not scalable as-is). Future practical implementation should limit recomputation to affected bilinear cells and local motion footprints, aggregate sums incrementally, maintain peak via priority queue or local max; independent actual GPU and real asset/shader quality gates needed. Preserve native fallback. No automatic normal-map detection, no importer change, no GPU time/cost claim. Current research does not promise no regression for arbitrary UV, LOD, anisotropy, normal-depth, TBN, lighting, hardware decode or game.

## Reproduce

With source files from current Mathdot (relative paths here illustrative):
```sh
g++ -O3 -msse4.1 -std=c++17 -I$MATHDOT/thirdparty/etcpak -I$MATHDOT/thirdparty/misc -I. witness.cpp $MATHDOT/thirdparty/etcpak/ProcessDxtc.cpp $MATHDOT/thirdparty/etcpak/Dither.cpp -o witness
./witness > native.json
godot --headless --path . -s probe.gd
python analyze.py
python hybrid.py
```
For coherent corpus compile coherent.cpp instead; run in coherent-case directory with same project/probe/analyze/hybrid copied. NumPy required. Deterministic compressed rows and decoded outputs archived gzip, data.sha256 hashes uncompressed JSON. Timings omitted from archived rows since nondeterministic, raw timing remains analysis logs. No final engine change.
