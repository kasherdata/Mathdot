# BC4 native CPU quality kernel review

Source-only candidate kernel plus reproducible actual cloud native evidence. No class/registration, importer, profile, default, main or PC/GPU modifications. Prior exact rational research: 55bbf9f290832d40cc3dfc8864956034c1caf575. The future editor-only utility must use this kernel only on explicitly requested R8 scalar no-mip images with dimensions multiple of 4 and bounded input size; source untouched, ordinary native Image.compress duplicate as baseline, no player/export API. Never route through default texture imports.

Pinned Mathdot source b331e820161317273ae012b5dbc5ffeaa69bc598, local earlier checkout verified identical exact blobs: etcpak ProcessDxtc.cpp ad456ae39840efc1db132064232b5d719b49f2a7, Dither.cpp 355686f26bc1c6ab9376165364a570de060b9070, ProcessDxtc.hpp 814549387271faa90cdddd6791180516e43669cd, Dither.hpp e43ce5676dbde9fa16e4c1cd4d901636cbd82997, ForceInline.hpp b6f012841ba36a72951c6a13fae9b1503b5de0ad, bcdec.h 553c3ec5a8b99082956f6b2118d508ae384feb23. [etcpak BC4 path](https://github.com/kasherdata/Mathdot/blob/b331e820161317273ae012b5dbc5ffeaa69bc598/thirdparty/etcpak/ProcessDxtc.cpp#L970-L1022), [Godot decoder no precise macro](https://github.com/kasherdata/Mathdot/blob/b331e820161317273ae012b5dbc5ffeaa69bc598/modules/bcdec/image_decompress_bcdec.cpp#L43-L45). Actual cloud official Godot 4.8 stable build 6b1d9928d, binary sha256 in hashes.txt. g++ 14.2.0 Linux x86_64, O3 both -msse4.1 and -mno-sse4.1.

384 heldout blocks across 8 synthetic content families, 48 each: smooth roughness, narrow roughness, noisy roughness, binary metallic, antialiased metallic edge, sparse deposits, constant, random. These are synthetic material-like channels, not real authored assets. Official Image.compress S3TC generic from R8, actual RGTC_R compressed 8 bytes and decompressed R8 16 bytes. All384 actual compressed bytes match exact native SSE source build, 343 match scalar; actual decoder error metrics for 1152 packed blocks (native/local/exact) agree with independently compiled bcdec. Actual CPU SSE baseline/local/exact unguarded RMSE 5.44354/3.33507/3.13636 code. Zero exact decoded-SSE regressions vs native, one max regression; two exact decoded-SSE losses vs local, so rational objective alone is not enough.

Median CPU microseconds per block (5 rotating repetitions, native includes block prep, local and exact include histogram, local seed and packing): SSE .01949/14.6992/676.426 before zero-optimal exit; scalar .06168/30.0784/645.556. Zero-error early exit is exact because nonnegative SSE and max0: 384 endpoint objective and packed byte results unchanged, branch nodes4,837,204→177,149, SSE median .01677/13.5117/40.4177. This is research timing, not engine import latency; cloud shared CPU variability. 4K texture contains ~1M blocks, so default import must not use these modes. Local quality mode and slower exact author mode separate.

Kernel in modules/mathdot/mathdot_bc4_quality_kernel.h is fixed-size/no allocations. Both quality modes begin with byte-identical native block fallback. Candidate must not worsen ideal rational SSE/max or actual Godot CPU floor-decode SSE/max, and strictly improve at least one SSE. Exact compared to already-selected local, not just ordinary native. On zero native error, returns exact same bytes. Exact search cap4096 nodes per block (smaller caller cap allowed); no truncated result promoted, preserve local/native. Exact mode is globally optimal for its ideal endpoint/nearest-index objective only when completed; strict multiobjective guard can reject this optimum, not a constrained global optimizer. CPU decode floor matches current bcdec; actual driver interpolator may differ, so no GPU no-regression guarantee. No cross-block bilinear/trilinear, perceptual semantics, alpha threshold, joint normal, SNORM or sRGB claim. No extra stored bytes.

Native kernel tests include both scalar/SSE actual compressors, bcdec decode bounds, exact endpoint comparison with earlier independent implementation + exhaustive 23-block subset, forced budget=0 with 229 actual truncated cases, raw zero-noop 114 SSE/137 scalar, strict local/exact metrics and raw fallback byte identity. All 384 per backend pass zero failures. SSE local268 selected, exact80 additional strict improvements; decoded SSE sums182060→68378→61821, max30→18→16. Scalar local245, exact80 additional, SSE180268→68378→61821. No default change in any path. Future registration separate after source review.

Reproduce from repository root (g++ Linux):
```sh
p=mathdot/research/bc4-quality-native-kernel
s=thirdparty/etcpak
for mode in sse scalar; do
  flag=-msse4.1; test "$mode" = scalar && flag=-mno-sse4.1
  g++ -std=c++17 -O3 "$flag" -I"$s" -Ithirdparty/misc -Imodules/mathdot "$p/witness.cpp" "$s/ProcessDxtc.cpp" "$s/Dither.cpp" -o /tmp/bc4-witness-$mode
  /tmp/bc4-witness-$mode > /tmp/native_$mode.json
  g++ -std=c++17 -O3 "$flag" -I"$s" -Ithirdparty/misc -Imodules/mathdot "$p/kernel_test.cpp" "$s/ProcessDxtc.cpp" "$s/Dither.cpp" -o /tmp/bc4-kernel-$mode
  /tmp/bc4-kernel-$mode
done
g++ -std=c++17 -O3 -msse4.1 -I"$s" -Ithirdparty/misc "$p/witness_fast.cpp" "$s/ProcessDxtc.cpp" "$s/Dither.cpp" -o /tmp/bc4-witness-fast
/tmp/bc4-witness-fast > /tmp/native_sse_fast.json
godot --headless --path "$p" --script res://probe.gd -- /tmp/native_sse.json /tmp/official.json
python3 "$p/analyze.py" /tmp/
```
Raw native records under evidence/, official decoder captured arrays, five timing runs. Reproducing timings need not byte-match. GPU follow-up: freeze selected guarded bytes (separate local/exact) and actual native packed bytes, create RGTC_R textures on actual GPU, same authored reference R8; read texel centers and inter-block bilinear/fractional mips in HDR, nearest and linear sampler controls, actual hardware normalized decode and unsupported format refusal. Per-block strict metrics on native decoded values mandatory; if any regressions, do not promote to general use. No GPU test performed here.
