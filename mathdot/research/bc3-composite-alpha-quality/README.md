# BC3 straight-alpha compositing-aware compression — HOLD

Research only. No engine/default/format change, GPU, wrapper, production art or source mutation. Native official Godot 4.8.6b1d9928d CPU and exact current Mathdot etcpak source hash parity. Explicit authored straight-alpha, sRGB RGB channels plus linear alpha, standard source-over with opacity blend (not premultiplied blend, alpha test/cutout, alpha-to-coverage, font/glyph optimization guarantee, HDR, data textures, normal maps, mip/filter/aniso modes). RGB is linearized before bilinear filtering and source-over blend. Background is a constant linear RGB in [0,1]^3, not arbitrary HDR or moving backgrounds. The exact algebra is established compositing geometry, not a claim of novel world-first compression.

Actual current source anchors:
* editor/import/resource_importer_texture.cpp blob a2f78ba6d97165fd8016a3f93b48baeb552e1f18 lines890–900: fix alpha border, optional separate premultiply.
* core/io/image.cpp blob 70951cc540bf81ae262bcbcf82ecf0f5cc0a8daf lines4590 onward: ordinary fix_alpha_edges fills low-alpha color from closest nonlow-alpha neighbor, radius4, threshold20.
* modules/etcpak/image_compress_etcpak.cpp blob0d5a484185d11050f18a8c51d8033e2a9c0692f3: RGBA8 source, DXT5.
* thirdparty/etcpak/ProcessDxtc.cpp blob ad456ae39840efc1db132064232b5d719b49f2a7 CompressBc3 line909; thirdparty/misc/bcdec.h blob 553c3ec5a8b99082956f6b2118d508ae384feb23. All local checked against current main.
Ordinary actual native fix_alpha_edges applied to whole image before compression. Reference is postprocessed source, not original hidden RGB. Premultiplied source is a distinct material/import choice deliberately excluded; do not alter native importer or blending.

## Math and strong baselines

For reference straight RGBA (c,a), candidate (c',a'), composite difference against background B equals d+e B, d=a'c'-ac, e=a-a'. Exact mean squared error over independent uniform channels B∈[0,1] is sum(d²+d e+e²/3); exact worst squared RGB error over the cube is sum(max(d²,(d+e)²)). Derivation independent coordinate-wise convex quadratic maxima at endpoints; independent 8-corner enumeration and tensor 2-point Gauss exact degree-two integral matched all actual texel data to <1e-12. Expected uniform background is a declared quality weighting, not human perception. Peak is worst texel worst-background.

Actual native BC3, strong scalar local alpha endpoint search (both BC4 modes ±8 from extrema) plus independently improved linear RGB endpoint coordinate neighborhoods/PCA, strict joint candidate, author-flexible candidate. For fixed BC3 endpoint pairs, search all32 alpha/color palette index combinations per texel, score mean/worst/their sum; exact source 0/255 alpha endpoints preserved if native already exact (2386 texels). Strict actual CPU candidate requires mean/worst/peak plus alpha SSE/max all no worse than native, improves mean. Separate author-flexible relaxes only alpha SSE/max but preserves endpoints and compositing safeguards; does not claim safety. Full adds color endpoint neighborhood, alpha ±1/2 coordinate refinements; cheaper mode uses only nine reassignments from native/strong/weighted-PCA endpoint seeds. Same 16 bytes/block, unchanged runtime decoder, no new storage. Neither globally optimal.

## Actual native CPU test and counterexamples

Eight deterministic authored 32×24 images (fog, leaves, glass/fabric, glyph-like, multicolored sprite edges, glow, constant-alpha color noise, constant-color alpha variation), 384 BC3 blocks, each full image actual Image.fix_alpha_edges, actual Image.compress(S3TC,SOURCE_SRGB) native bytes exactly match SSE C++ every block. For full and cheap, 1536 actual Godot Image.decompress valid, independent metric audit. Total 768 native repeated encoder comparisons and3072 actual decodes. Original fixed source and baseline binary hashes recorded.

| actual CPU texel metric | native | strong scalar | full strict | cheap strict |
|---|---:|---:|---:|---:|
| mean compositing SSE |76.589|45.155|45.531|47.950|
| worst-background summed SSE |82.776|48.207|48.595|51.162|
| peak worst-background texel squared |.62239|.60406|.38757|.39130|
| alpha SSE |2.9984|1.4260|1.6424|1.6554|
| alpha peak squared |.01478|.00615|.00744|.00678|

Both actual strict choices had zero per-block guard regressions; independent strong scalar has 5/6/40 mean/worst/peak regressions and7/4 alpha aggregate/max. Full strict changes366 blocks; separate author-flexible mean44.777, but91 alpha SSE and90 max regressions, not a strict choice. Actual filter across 8192 UVs and fixed motion (linear RGB/linear alpha separately bilinear, then composite) gives native mean528.83/peak.5422/motion94.31, scalar268.58/.49045/64.48, full strict281.05/.29869/70.37, cheap295.13/.31236/71.91. Strong scalar aggregate often better. Glyph-like family strict filter mean2.800 vs native2.577 while scalar .928 — adverse case, do not deploy alpha-cutouts or glyphs. No claim individual UV improvements.

Actual CPU decoder is not GPU. Independent ideal normalized RGB565 endpoint and rational interpolant model also tested; full CPU strict fails ideal guard mean1/worst1/peak5/alpha SSE7/alpha peak9, cheap2/2/4/3/8. This proves a one-decoder strict claim insufficient. Neither model covers arbitrary GPU format/sRGB interpolation precision. Mip generation independent and untested. No hardware execution.

## Dual-domain finite sampled hybrid

Starts native, tries scalar with all actual and ideal per-block metrics no worse (including actual exact alpha endpoints), then strict joint requiring no worse metrics than raw or selected current block. At each step requires actual/ideal full-image sampled mean/worst/peak/motion/alpha SSE/max no worse than current. Fixed 4096 UV training and independent 16384 UV holdout per image, fixed translation (.317,-.213), no retuning. Full189 scalar +104 subsequent joint choices; cheap189 +91. Heldout actual CPU total:

| heldout metric | native | guarded scalar | full hybrid | cheap hybrid |
|---|---:|---:|---:|---:|
| mean SSE |1053.58|708.09|646.81|641.65|
| peak squared |.57748|.37557|.37165|.37557|
| motion SSE |188.43|148.48|139.19|140.12|

Zero family regressions vs guarded scalar in sampled heldout metrics for both hybrids; **but** two family-stage flags vs native: constant semitransparent noisy family peak exceeds native after guarded scalar and after final hybrid (full actual excess .003346/.000453, ideal .003318/.000181). Cheap also fails that family. Do not relabel as all-case no-regression. No continuum guarantee. Preserve negative result.

One cloud instrumented pass (not robust timing): scalar ~52–60us/block, full joint additional608us, cheaper9-visit added27.67us. For ~1M blocks in a 4K texture, ~670s vs ~80s serial kernel estimate respectively; excludes import, threading or filter selection cost. Python hybrid whole-image re-evaluation is deliberately slow reference; potential local incremental footprint implementation would need independent test. Full expensive joint is not worthwhile here; cheap only a possible explicitly authored peak-focused mode after further validation. Current decision **HOLD**, no wrapper/no default. Additional native device decode, continuous/heldout guard and real alpha-blended material appearance required before implementation.

## Reproduce
```sh
python generate.py
godot --headless --path . -s preprocess.gd
g++ -O3 -msse4.1 -std=c++17 -I$MATHDOT/thirdparty/etcpak -I$MATHDOT/thirdparty/misc -I. witness.cpp $MATHDOT/thirdparty/etcpak/ProcessDxtc.cpp $MATHDOT/thirdparty/etcpak/Dither.cpp -o witness
./witness > native.json
godot --headless --path . -s decode.gd
python analyze.py
python hybrid.py
```
NumPy required. Cheap compile cheap.cpp, put fixed.rgba/native.bc3 and project/decode/analyze/hybrid copies in cheap-case directory, run same steps there. Archived deterministic rows and decoded outputs gzip; timings kept separately in analysis logs, raw input/fixed/native checksums in data.sha256. No private assets.
