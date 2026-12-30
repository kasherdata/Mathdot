# Joint low-rank texture tiles with certified latent filtering (review only)

## Decision
A small random-access, jointly encoded material tile can be a useful specialist when several texture channels share one or two spatial signals. It does **not** replace BCn/ASTC, and the comparison with the official thorough ASTC encoder makes that especially clear. No engine/default/PC changes; no native GPU timing, real game result, or general photorealism claim. The mathematical extension is a cheap exact certificate for filtering *latent coordinates before decoding* on eligible footprints. PCA, endpoint palettes, and linear interpolation are established techniques; this is their independently tested combination, not a claim to invent those techniques.

## Relation to Mathdot and primary work
Pinned main `80acbce3de5f80060be41e9946275293a84d410a`: `editor/import/resource_importer_texture.cpp` blob `a2f78ba6d97165fd8016a3f93b48baeb552e1f18` lines 921–1001 chooses S3TC/BPTC or ETC2/ASTC compressed variants, with BPTC/ASTC high quality paths; no change to that importer. Hardware BCn/ASTC have fixed-size blocks, random access and filtering without running the software shader here. Compare:
- [Vaidyanathan et al., Random-Access Neural Compression of Material Textures (SIGGRAPH 2023)](https://research.nvidia.com/publication/2023-08_random-access-neural-compression-material-textures). Joint material and mip learning provides a powerful much larger baseline. Their 16× texel claim at matched compressed budget is **their** method, not this one.
- [Arm ASTC format overview](https://github.com/ARM-software/astc-encoder/blob/main/Docs/FormatOverview.md); [official astcenc 5.7.1 release](https://github.com/ARM-software/astc-encoder/releases/tag/5.7.1). Tested actual CPU reference codec for valid ASTC blocks, not GPU native interpolation.
- [Filtering after shading (2024)](https://research.nvidia.com/index.php/publication/2024-05_filtering-after-shading-stochastic-texture-filtering). Here filtering is of encoded *material inputs*, before nonlinear shading, not an estimator for filtering shaded radiance.
- [Khronos glTF ToyCar sample](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/ToyCar), textures CC0 per [license](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/ToyCar/LICENSE.md). No source PNGs or third-party binaries redistributed.

## Representation and storage
Seven co-registered linear components are RGB, encoded tangent normal X/Y in [0,1], roughness and alpha. No metallic, AO, emissive, displacement or clearcoat yet. Per independently addressable s×s square tile, fit a 7-vector mean m and r=1 or 2 basis vectors by weighted PCA then four rounds of quantized-code assignment / least-squares refit. Weights (1,1,1,2,2,1,2) are heuristic. Mean is seven UNORM8 values, each basis has seven signed 8-bit values divided by 127; each latent per texel is b=3 or 4 bits, signed centered code q in [-K,K], K=2^(b-1)-1 (one code unused). Decode each component:

`M_i(q)=clamp(a_i/255 + sum_j (B_ji/127)*(q_j/K),0,1)`.

Per tile header is 7(r+1) bytes rounded up to 4. Spare byte stores the certificate below; code bit-plane is a contiguous little-endian fixed-size word-rounded payload. No entropy decode, dictionary dependency, prior-row/tile state, or training inference. Stored tile offset = level base + tile index × fixed tile stride; random texel offset = local pixel × r × b; 32-bit cross-word load only when field crosses boundary. Rank 2 tail 1×1 uses rank 1 derived by dimension. Mip levels separately encoded, explicit level metadata 4 u32 = 16 B per level. Intended fixed power-of-two material dimensions only; production non-power-of-two padding, sampler/address modes, compressed import, streaming, validation, allocation/alignment, channel semantics and cache budgets remain to be implemented. The packed fixture counts 128 B metadata for eight mips; global material descriptors/allocation/header overhead beyond this is not counted. BC/ASTC comparator bytes count compressed blocks including padded tail, not their device descriptors, so the estimate errs against the prototype on the explicit level metadata.

Full 128² + mip chain:
| mode | stored bytes (payload + 128 B candidate metadata) | full-resolution bpt (payload) |
|---|---:|---:|
| BC3 RGBA + BC5 normalXY + BC4 rough, full | 54,680 | 20 |
| same BC, half resolution | 13,720 | 20 |
| 2 ASTC 4×4 textures, full | 43,744 | 16 |
| 2 ASTC 6×6 textures, full | 21,024 | 7.11 nominal |
| 2 ASTC 8×8 textures, full | 11,008 | 4 |
| 16×16 rank1 4-bit, full | 12,480 | 4.5 |
| 8×8 rank1 3-bit, full | 13,832 | 5 |
| 8×8 rank2 4-bit, full | 30,224 | 11 |

Thus rank1 16×16 is ~9% smaller than half-resolution BC while representing 4× the *authored* texels (not inventing pixels); but ~13% bigger than full-resolution ASTC8. Rank2 is ~45% smaller than full BC, ~31% smaller than full ASTC4, ~44% larger than ASTC6. No magic compressor or universal 4× win.

## Exact filtering certificate
For actual stored texels and each channel, compute integer numerator
`N_i(q)=127 K a_i+255 sum_j B_ji q_j`
with denominator 255×127×K. All terms fit signed 32-bit for rank≤2, b≤4. Cert bit is true iff every numerator lies in [0,255×127×K]. This proves encoded point reconstruction never requires clamping. For four texels of the *same certified tile* and nonnegative weights summing to one, affine decoder and interpolation commute: `sum w_i M(q_i)=M(sum w_i q_i)`. No invented detail; only the decoded representation. Different headers, clamped codes, other mips or unsupported inputs use manual per-point decode + weighted blend; trilinear combines two independent level blends. Certificate covers actual stored code tuples, not the entire latent box; convex combinations stay in interval. RGB explicitly linear here (not sRGB code space); normals reconstruct Z and normalize **after** filtering XY, never interpolate already-normalized normals as if affine. Nonlinear GGX, alpha test, coverage preservation, normal variance/Toksvig, nonlinear color transforms and radiance filtering are separate.

`guard_exact.py`: 121,632 certified same-tile bilinears, max binary64 difference 3.33e-16, separately modeled FP32 arithmetic max difference 1.1921e-7; 26,303 wrong (>1e-9) unguarded clamped comparisons prove the guard matters. All 86 rank1 16×16 tiles in each of the correlated / wood / weave / stone fixture levels tested are certified. Only 1/86 leaf tiles, 4/86 independent. Geometric same-tile uniform footprint share (s−1)^2/s² is 87.9% for s=16 and 76.6% for s=8, not a measured game percentage.

`packed_fixture.py`: for each of seven materials, both rank1/rank2 mip chains serialized and independently decoded using actual packed bytes; 28,672 randomized repeat-wrapped trilinears (57,344 bilinear levels), 47,085 used the fast same-header path, 4,689 crossed tiles. Maximum material component discrepancy from explicit decoded-array trilinear 2.22e-16, reconstructed normal-vector discrepancy 6.28e-16, zero alpha-class differences in this binary64 witness. Floating-point threshold ties and exact GPU parity remain HOLD; alpha-test threshold guard or exact fallback needed if small numeric change can alter classification. GPU sampler fraction quantization/hardware semantics not assumed.

## Strong baselines, actual image controls
`witness.py` actual Pillow 13 DDS BC3/BC5 compression/decode, duplicate roughness BC5 channels verified equal (one BC4 payload counted); `strong_bc.py` separately searches BC4 endpoints including both 6/8-entry modes and BC1 quantized endpoint/palette fits, encodes valid block bytes and uses actual Pillow decode, selects better channel/block SSE against Pillow's original. This is stronger but not global optimum or BC7. `astc_fixture.py` runs official Arm astcenc 5.7.1 SSE2 `-tl -thorough -j 1` with two packed RGBA/RGB textures; actual encoded/decompressed image, dimensions and padded block bytes. Official release zip SHA256 f1d576f0801e7701548da78d782f4bf70dfde3673a238d1a2ac0ebd3511b2f37 verified against published release-sha256.txt. Each test includes all mips; packed ASTC normalXY+rough is an ordinary RGB target rather than a specialized normal map flag, and alternate ASTC packing/BC7/NTC can do better. No GPU sampler timing.

Seven deterministic 128² synthetic materials (correlated control, wood, weave, stone, leaf cutout, painted metal with independent normal/color/roughness, independent random). Metrics reference authored 8-bit linear component texels: RGB RMSE, mean/P99 normal angle after reconstructing Z, roughness/alpha RMSE, alpha class errors, shaded RMSE/P99 across eight rotating directional lights and a bounded GGX-like nonlinear diffuse/specular proxy. This is not photoreal ray tracing, true metallic shading, tone mapping, derivative anisotropy or screen-space rasterization. 4096 repeat-wrapped random trilinear footprint queries per material, LOD 0–4. Independent mip chain derived by averaging common source values and quantizing to 8-bit for synthetic tests.

Selected point shaded RMSE (lower better):
| material | strong BC full | strong BC half | ASTC8 | ASTC4 | rank1 16×4bit | rank2 8×4bit |
|---|---:|---:|---:|---:|---:|---:|
| correlated | .02342 | .12992 | .0442 | .0058 | .0083 | .0072 |
| wood | .00828 | .03242 | .0116 | .0038 | .0078 | .0029 |
| weave | .01785 | .06187 | .0271 | .0070 | .0216 | .0056 |
| stone | .01266 | .03914 | .0237 | .0110 | .0216 | .0053 |
| leaf | .00664 | .03748 | .0207 | .0041 | .0371 | .0079 |
| painted-metal | .00542 | .10765 | .0298 | .0128 | .0682 | .0415 |
| independent | .09801 | .18985 | .1717 | .1127 | .1743 | .1509 |

Same-resolution strong BC has much better normal accuracy for rank1 wood/weave/stone; rank2 is an optional better tradeoff for these synthetic coherent signals, not automatically better than the strong ASTC rate-quality frontier. Leaf alpha classification can improve vs some BC filtered approximations, but real alpha cutoff/coverage must be explicitly tested. Painted metal and independent signals refuse. Correlated distributions alone do not guarantee joint low rank: phase-shifting normal and roughness relative to the color carrier drives ideal continuous rank1 shaded RMSE to .08543 / 13.46° normal, quantized rank1 .08578 / 13.45°, while rank2 .00802 / .87°. `oracle.py` includes ideal continuous PCA and quantized 7-vector K-means palette (deterministic farthest initialization) as separate stronger controls. Palette quality and rate often beat affine low rank for discontinuous/phase-shifted signals, but lack affine filter-before-decode shortcut. No blanket codec adoption.

## Public real texture witness
Khronos ToyCar PNG blobs (verify git hash-object), from public CC0 model:
- ToyCar_basecolor.png 5b19eb959b4746127593eafd004ec915fd934f44
- ToyCar_normal.png 1e55f7bb6face3bfa07c9a50f6fdcec14277a317
- ToyCar_occlusion_roughness_metallic.png 446e68ee60e4993a5a09816a93db9bba19117a78

`public_fixture.py` and `public_astc.py`: RGB decoded sRGB→linear beforehand, candidate fits linear; BC/ASTC color encodes sRGB then reads each decoded texel into linear before filtering (ASTC `-ts` for color, `-tl` normal/rough). Normal XY, roughness G, alpha direct; metallic/occlusion/clearcoat excluded. Four fixed original-res 128² crops at diagonal (0,0), (256,256), (512,512), (768,768) and full atlas box-reduced to128²; all shown, including flat unused UV. Reference mips independently box-average linear values without unnecessary intermediate quantization. This is a single public material subset, not a rendered game.

| fixture | BC half point/tri | ASTC8 point/tri | ASTC6 point/tri | ASTC4 point/tri | rank1 point/tri | rank2 point/tri |
|---|---|---|---|---|---|---|
| crop0 | .01969/.00704 | .00609/.00597 | .00308/.0021 | .00118/.0007 | .00446/.00223 | .00251/.00129 |
| crop256 | .13784/.04989 | .0786/.0439 | .0569/.0343 | .0340/.0208 | .15451/.06840 | .02659/.01095 |
| crop512 flat | .00113/.00113 | ~0/~0 | ~0/~0 | ~0/~0 | .00047/.00047 | .00047/.00047 |
| crop768 | .03160/.02629 | .0103/.0108 | .0073/.0050 | .0039/.0032 | .02412/.01750 | .00698/.00566 |
| atlas128 | .04117/.03169 | .0163/.0186 | .0101/.0138 | .0037/.0035 | .01534/.04055 | .00488/.00664 |

Consequently rank1 loses on important real textures despite some attractive point metrics; full atlas rank1 filtered loss is a real adverse control. Rank2 improves dense crop over ASTC4 at 31% less storage, but across other regions ASTC4 remains superior, and ASTC6 is much smaller. The full atlas rank2 point .00488 and filtered .00664 are between ASTC4 and 6 rate/quality; rank2 .272° mean normal vs .19 ASTC4, .47 ASTC6. A future importer should restrict to per-material quality bounds across actual surface samples/mips, normal/roughness/alpha limits, memory and GPU timing, otherwise use normal native format. Picking based only one metric is invalid.

## Runtime cost and handoff
`codec.frag` is independent GLSL 450 research fragment, not integrated; `compile.py` shaderc opt0/2 accepted all 24 rank/bits/mode variants. For rank1 4-bit opt2: point 4392 B SPIR-V, 4-point manual bilinear 13252 B, guarded branch 18392 B. Rank2 4-bit: 4444,13364,18568 B. These are modules, not device instructions/time. Parameter words 4 (rank1) or 6 (rank2), latent read 1 or ≤2 words/texel (extra if crossing packed boundary; 4-bit aligned fields never cross). Naive bilinear up to 20/32 logical word requests (rank1/rank2), same-header fast 8/14, before cache/compiler coalescing; trilinear up to double. 7 channel affine operations per point ×r, integer bit shifts/extracts, address and bilinear math, clamp; one decode instead of four on certified same tile. 2 ASTC or 3 BC material texture samples use native hardware decoding/filtering; they are the strong throughput baseline, not 8/12 manual loads. Manual branch divergence and shader registers, SSBO non-texture cache path, descriptor/streaming overhead and anisotropic filtering can erase any memory win; actual GPU timings essential. Consider a second version with hardware-filterable signed latent textures and per-tile guard; 3/4-bit compressed latent packed as R8 or BC4 raises storage or adds lossy quantization, so not automatically faster/cheaper. No claim of native FPS.

For future opt-in integration:
1. Evaluate full original texture sets (including metal/AO) with BC7, BCn, best ASTC and public NTC baseline, same bytes + device-residency accounting, fixed held-out scenes and authored quality targets incl grazing light, alpha silhouettes, mip/anisotropic.
2. Auto-select format per material only if multi-metric quality envelope wins and real pass timings acceptable; fallback native. Reject alpha-near-threshold if changed, independent surface signals, lossy roughness extrema, visibly phase-shifted normals. Avoid texture role conflation/linear-vs-sRGB confusion.
3. If compressed material sampling takes too long, offline decode into native hardware blocks or cache selected pages (memory vs time tradeoff), and independently validate the effect on real assets and crowded scenes. Keep no engine default changes.
4. Examine cross-lane nonlinear filtering after shading: on same certified tile, exact latent moments might give cheap control variates for nonlinear BRDF; independent research, no claim this linear material filter already does correct shaded filtering.

Reproduce CPU: Python 3 + NumPy 2.3.5, Pillow 13.0; run scripts from this folder with OPENBLAS_NUM_THREADS=1; optional official verified ASTC binary `bin/astcenc-sse2` and public PNGs fetched as above. `compile.py` uses libshaderc.so.1. Outputs machine-readable separate JSON files. No third-party binaries/data included. All results here are finite synthetic/one public material experiments, not implementation acceptance.
