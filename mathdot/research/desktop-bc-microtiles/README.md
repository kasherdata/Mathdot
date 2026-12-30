# Compact authored stochastic microtiles: actual desktop BC/BPTC parity

Source-first d52d9aba75df5e58b12380e75f14dc59243a771e. Fresh Cloud Claude board 1bc273310c0130646c247db9d1ce4b4614e8f5a5 includes TOGETHER-TEST (renderer test integration; texture compression unclaimed). Prior [baked spectral microtiles](https://github.com/kasherdata/Mathdot/tree/bf4f1b0a855c3276a67b5f48e823ac4fbddbd770/mathdot/research/baked-spectral-microtiles) used native ASTC low mip base even in raw/BC5 detail variants. This is the actual desktop-format gap test; **BC7/BPTC-only qualified visual-appearance candidate for leather. No BC-only candidate survives all heldout checks.** No engine integration, native GPU timing/readback, PC, proprietary sources or main edits.

## Actual native CPU codecs and material inputs

Public Poly Haven CC0 1K maps wood_floor, fabric_leather_01, rock_04 (diffuse sRGB, OpenGL normal XY, ARM), exact manifest SHA256/MD5 verified by fetch_desktop.py. Four train 128² crops (0,0),(512,0),(0,512),(512,512) same as prior; stage1 original heldouts (256,256),(768,768), stage2 independent disjoint heldouts (256,768),(768,256), no refitting or changing gates after selection. Opaque materials only; no silhouette, displacement, hero/unique authored detail substitution. ASTC reference is **actual prior archived same-source/same-stage1 crop** output and pinned native low/full metrics, not a new ASTC run; no independent stage2 ASTC data/claim. Strong actual desktop native full/half/quarter mip-chain and native normal-only detail controls recorded. 

Pillow13.0 actual DXT1/BC1, DXT5/BC3, BC5 encoding and CPU decode. Installed Pillow BC7 writer unavailable (documented formats and direct failed writer check); built actual licensed [Richard Geldreich bc7enc_rdo](https://github.com/richgel999/bc7enc_rdo/tree/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0) CPU encoder/decoder, pinned Git blob SHA verification before compile. Non-ISPC single-block encoder, default mode mask, uber2, filterbank disabled, perceptual color plane/linear other planes. Not best possible BC7 search; no claim optimal compression. Independent Pillow DX10 BC7 CPU decode on each actual encoded mip compared byte-for-byte. Across three asset processes (cumulative stage2 counts deduplicated) **492,865 decoded pixel instances zero component differences**, incl packed normal/AO/roughness/metal and all tiny mips. Actual GPU texture format payload, not device sampler parity. See NOTICE.md for licensed external dependency provenance; no vendor code/compiled binary stored.

Compare three-plane native BC base: BC1 sRGB RGB, BC5 normal XY, BC1 ORM; two-plane BPTC or BC3 pair packed RGB+AO sRGB RGB/linear A and normalXY+rough+metal UNORM linear. Same logical opaque payload2B/texel incl compressed tiny mip padding. Actual BC7 pair chosen; must query BPTC format/features on target, no ASTC on unsupported desktop. Base mip2 (32² to1) cost2784B, full 128² native chain43,744B, half mip1 chain10,976B. Four-channel rank1 decoded height/p/q/z detail tile: native BC7, BC3 with each of four alpha channel permutations, raw RGBA8, BC5x2 (height/z and p/q planes), normal-only BC5 no correlated scalar detail. Rock direct8 two planes, BC3/BC7/raw. Actual block payload bytes, all mips, padding counted, actual stage1/2 selected fixtures saved as base64 with SHA. No assumption compressed tile layout equals actual GPU allocation alignment. 

From prior method, train Fourier band covariance physically motivated approx slopes and low-rank scalar reconstruction h/p/q/z, 128-wave spectral 32² field (wood/leather), periodized exemplar32² rock. Baked once, same reused tile for all heldout patches. Native repeat tile, normalized sparse C2 overlap width .25 cell with q and derivative correction; F32/FP16 scale/correction metadata, all actual mips. Source high frequencies *not recovered exactly*; evaluate distribution/stationarity and nonlinear shading statistics, not invented authored pixels. Strict appearance-only author consent. Original prior gate anchored to actual prior ASTC low/native diagnostics plus additional actual desktop low and shader-shaped gate. Same exploratory prior stationarity, peak, RMS/correlation/spectral distribution, shade quantile criterion, elongated 8× metrics, motion ratio .6..1.4; source curl prerequisite, separate actual decoded curl diagnostic. Additional shader-shaped 4/8× quantile error <=1.10x actual desktop low direct native corresponding ratio (frozen overlap weights + native mip samples vs fully composed mip ideal). During stage1 select by lower logical material samples then bytes then distribution error, evaluate full shader-shaped guard; separate BC-only/BPTC eligible set. Stage2 only selected fixed candidate on two new patches; fail if either, no post-hoc reselect. Stage2 stationarity and source/desktop baselines recomputed, no ASTC anchor on unseen new crops. Added strong seam ±1e-4 coordinate sampled residual at cell boundaries, physical slopes versus finite-difference decoded height, source-normal and roughness RMS. Detailed full matched metrics retained.

## Results

| material | first two heldouts | two new independent heldouts |
|---|---|---|
| wood_floor | BC7 pair + BC7 rank1 4248B and BC7 pair+raw8316B pass composed/desktop gates but fail stricter shader-shaped 4/8× gate on second crop | not advanced |
| fabric_leather_01 | BC7 pair + BC7 rank1 4248B only selected BPTC; non-BC7 alternatives refuse prior anchored/desktop gates | both pass all declared appearance/shader-shaped tests |
| rock_04 | BC planes+raw direct8 13,752B, BC7 pair+BC3 direct8 5616B selected independently, both initial crops pass | both refuse third crop stationarity .277647 > .25 (other .141623); no substitute |

Wood BC7 candidate second crop actual shader-shaped4× quantile .0006655 vs low direct .0005179 (1.285× >1.10); 8× .0004025 vs .0003776. Even raw rank1 second crop shader-shaped4× .000611 vs .000518. Stronger desktop native base raises bar. Prior ASTC selected stage1 wood3128B quantile .001269/.001778, prior stage1 leather3128B .000436/.001027 and rock3376B .003338/.005068; actual new desktop base produces different statistics. Do not pretend passing older ASTC result means desktop passes. The continuously height-derived wood variant is conditional on selected wood rank1 and was **not reached** in this experiment; separate future review if needed.

### Qualified leather BPTC appearance-only tier

Actual payload: base32² mip chain two BPTC planes2784B, one BC7 rank1 detail32² chain1392B, measured packed descriptor72B including40 FP16 matrix, total **4248B**. This is 9.7% of native full BC7 chain43,744 or38.7% of native half chain10,976; native quarter base alone2784B. Prior ASTC corresponding tier3128B; desktop BPTC adds1120B. Bytes are logical compressed payload, not whole engine allocations, extra metadata UBO staging may grow (std140 register storage and sampler descriptors), query actual memory. High-resolution appearance beyond low-res base but intentionally not equivalent to source detail coordinates.

| heldout | full composed shade-distribution quantile MAE | shader-shaped 4/8 | direct native low 4/8 | motion RMS ratio |
|---|---:|---|---|---:|
| original0 |.000388|.000190/.000156|.000257/.000192|.9506|
| original1 |.000973|.000290/.000191|.000390/.000251|.8623|
| unseen2 |.000682|.000219/.000230|.000344/.000255|.8942|
| unseen3 |.000482|.000112/.000088|.000208/.000146|.9276|

All four gates/shader-shaped low reference pass; exact source point identity not claimed. Trilinear source pointwise normal p99 5.79–6.88°, roughness RMS .02407–.02522, alpha class0 (opaque). Actual decoded detail curl .1840–.1848 (fails physical-curl screen vs source), height derivative relative RMS1.278/.979 for x/y, AO rank model relative residual fit .928: **not physical coherent height/normal or exact roughness-AO texture**, only stochastic material appearance. Never use height for displacement/collision. Seam raw residual jump max4.10e-5 on ±1e-4 microtile boundary, not guarantee of derivative continuity for quantized bilinear texture. Per-source region stationarity guard needed before author-enabled use. Direct native full/half exact-detail texture and strong normal-only controls archived; no claim microtiles superior for same authored pixel error. 

### Shader-shaped cost

Standalone desktop_microtile.frag base pair or three-plane BC, BC3 channel swizzles, two BC5 plane rank1 reorder, normalBC5, direct8. 28 offline shaderc opt0/2 variants all pass. For selected leather shader pair + rank1 opt2 SPIR-V8144B; 2 static native base samples and 1 textureGrad site in four-slot loop. Average active slots1.48535, one tile texture each =**3.485 logical material sample calls/pixel** (two base +1.485 detail), worst 6 if all four slots, no trig waves; predecessor 128-wave much greater arithmetic. BC3/BC7 decode native hardware texture unit if format supported, actual internal anisotropic taps, branching/cache/VRAM/descriptor/renderer cost unknown. Four-slot hash and normalized derivative correction arithmetic present. No D3D/Vulkan execution or shader timing.

## Practical decision

Add only to future **explicitly authored appearance-only BPTC leather-like candidate shortlist**, after inspecting actual material stationarity, intended lighting/normal/roughness and GPU feature check/visual captures. Not global codec; BC-only parity still HOLD, wood desktop strict gate HOLD and rock out-of-domain HOLD. If full source texture memory fits and user wants exact detail, prefer native authored texture. For broader validation require native BC7 hardware sampler/filter/normal/roughness/motion and actual game scene, independent new actual leather materials not only four patches of one material, memory and draw timing. Source/actual bitstreams/test results preserved. No production changes.

## Reproduce
Python3.12.16, numpy2.3.5, Pillow13.0.0, g++14.2 Debian, libshaderc.so.1. Reviewed pinned MIT source fetch and blob hash, actual build.
```sh
python fetch_desktop.py wood_floor fabric_leather_01 rock_04
g++ -std=c++17 -O3 -fPIC -shared -Ivendor-bc7 bc7_wrapper.cpp vendor-bc7/bc7enc.cpp vendor-bc7/bc7decomp.cpp -o bc7-wrapper.so
OPENBLAS_NUM_THREADS=1 python desktop.py wood_floor
OPENBLAS_NUM_THREADS=1 python desktop.py fabric_leather_01
OPENBLAS_NUM_THREADS=1 python desktop.py rock_04
python compile.py
```
If BC7 dependency unavailable, desktop script still attempts BC-only and records no BC7; do not call such result BPTC parity. No astcenc download/execute necessary for desktop test. Prior ASTC receipts copied from pinned branch. Results JSON split by asset/stage/hold and candidate groups for archival; stage1 full sets and selected stage2 branches, actual packed bytes. Codec wrapper binary not distributed; source/fetch manifest/license witness specified. Timings host scratch only.
