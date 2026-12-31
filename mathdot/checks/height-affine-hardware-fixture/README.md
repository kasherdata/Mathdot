# Affine R8 authored height native hardware acceptance fixture

**Hardware-ready test preparation, not a hardware result.** No user PC, real GPU, engine/main/default or Claude RELIEF-SURFACES files touched. Separate project on review branch. Base main bf41ec6f404134866689e719403b9dfd13d73247; board 0609fff900b3248dff0a9f7833708931435fbbd1. Source-first dbecef79e30c0252c224afd7f89258780e19328d; compiler e2f4638486fa2176578fa0d3158b116d1dc70c3d; actual real payloads ca9a32a9627dc1f76348815f59d53ccb93d06931; synthetic clamp negative source 779d49ad5e4c363b6fd9d2e175f55be48739886e; Windows matrix and analysis 8ed19690b408599afca976b542702ba22c38a8dd. Underlying research [certified-height-texture-block-codec ae7723ae...](https://github.com/kasherdata/Mathdot/tree/ae7723ae86c81a9779f5a8fdc73ba83f062a6325/mathdot/research/certified-height-texture-block-codec).

## Actual included source/payload and matched baseline

- Rock 04 heldout 128² from original hash-verified public 16-bit displacement source (x=y=768 crop), fine profile author-assumed amplitude0.10m per1m tile, max normalized height .0005 / slope angle1°.
- Wood Floor heldout same crop, material profile0.02m, .002/2°. Fixed R8/16 refuses fine on wood and accepts material; no silent relaxation.
- Original synthetic `clamp` checker source of counts1 and65534, forces local affine unclamped decoded65536 at some points. All64 base 16×16 blocks have packed clamp flag true, so all base-level bilinear requests should use point fallback. This is a required adversarial diagnostic, not a real material or performance sample.

The actual archived prior affine R8 code and metadata bytes were recovered byte-for-byte from the prior branch despite cloud scratch reset, public PNG SHA256 reverified, source mip averages regenerated (not altered). Native R16_UNORM chain stores nearest original authored16 counts; separate **predecoded candidate R16_UNORM chain** stores exactly the reconstructed affine integer heights, providing true hardware filtering on precisely the same decoded texels. This is key: compare affine native interior/boundary path to identical decoded data in real native sampler, separate representation error from sampler/ALU difference. Also actual Pillow BC5 first-channel BC4, high+low-byte BC5, and independently compiled stronger BC4 endpoint payload chosen per mip (SSE/minimax candidate; actual Pillow decode compared and cert evaluated; no ideal GPU assumption). Each actual block valid native BC format. Per-mip native fallback table selects cheapest actual CPU-qualified format among R16, ordinary BC4, stronger BC4, BC5; **both real selected profiles choose R16 at all eight levels**. That negative outcome is explicit, not an invented hybrid advantage. Direct BC modes still tested, route shader independent comparison; deploy native R16 directly if all route0, not waste route branches. Actual device may differ from Pillow, evaluate route after actual measurements.

Each case files:
- code.r8 21,845 bytes; meta.bin356B (89 packed min16/step9/clamp words); 128B logical per-level descriptor budget => prior affine texture22,329B.
- source.r16 and decoded.r16 each43,690B (actual eight mip chain of little-endian normalized uint16).
- bc4.bin and bc4_opt.bin each10,936B; bc5.bin21,872B actual compressed mip payloads.
- levels.bin64B (eight metadata u32 word offsets then eight route codes). Fixture descriptor buffer shorter than conservative prior budget; no new memory claim. All textures loaded simultaneously for comparison, not a runtime memory measurement.

Three cases × eight binary files =24 actual binary payloads, 460,167B total. SHA256/file bytes and per-level certificate/route in manifest.json, Git blob hashes in asset-hashes.json. Public source [Poly Haven](https://polyhaven.com) CC0 [license](https://polyhaven.com/license), original source PNG not redistributed; derived texture data is from two declared CC0 sources. Synthetic clamp independent original.

## Native RD probe (real Vulkan or D3D12, no software pretend)

`rd_probe.gd` requires actual non-headless local RenderingDevice. Creates actual DATA_FORMAT_R8_UNORM / R16_UNORM / BC4_UNORM_BLOCK / BC5_UNORM_BLOCK textures with all eight real mip byte ranges, refuses unsupported format/sampler instead of replacing with RGBA32. Uses linear min/mag and mip filtering, repeat normalized UV, explicit integer-LOD R8 code sampling and affine reconstruction for interior. Same-block and no packed-clamp flag required; actual boundary fallback wraps four point coordinates, fetches each code/metadata, reconstructs clamp and bilinearly combines. Each mip separately then explicit fractional LOD blend. Shader `textureLod` for true source and predecoded R16 native hardware trilinear. Separate native clamp sampler negative, actual anisotropic max8 sampler `textureGrad`; no claim its taps equal our ribbon.

34,133 deterministic GPU-generated query records, no large query file:
- 21,845 exact UV texel centers across all8 mips, direct reconstructed16 count equality check against native decoded R16.
- 4,096 random UV/trilinear LOD and directions.
- 4,096 block seam/neighbor/wrap boundary with fractional LOD, both sides of footprint crossing, exact/near positions.
- 2,048 UV out-of-range repeat vs native clamp negative; candidate only supports repeat (request clamp/NPOT explicitly returns2). Repeat and clamp are not equivalent.
- 2,048 phase around integer mip levels ±.001 and subtexel .17px motion.
All compare active native R16 source, predecoded R16, affine, ordinary/optimized BC4, BC5 high/low, native per-mip route. Matched explicit8-tap line ratio1/4/8 for affine, decoded/source native and BC4; **true hardware anisotropic textureGrad** for source/decoded recorded separately (not same filter). Finite-difference x/y physical slope from actual height lookups, motion delta, guard interior flags. 1,024 selected random/seam rays common96-step +10 bisection POM, 75° from normal, same actual texture lookups; no analytic first-hit or geometry/depth promise. Shader emits actual sampled heights and gradient values, not CPU supplied results.

`probe.bin` 34,133 ×40 little-endian f32, `receipt.json` actual backend and compile/timing metadata. Row layout (vec4 columns):
0 query(u,v,lod,tag); 1 direction(x,y,ratio,reserved); 2 height(affine,decoded R16,source R16,BC4); 3 other(optBC4,BC5,route,native clamp); 4 matched line8(affine,decoded,source,BC4); 5 actual native anisotropy(source,decoded,0,0); 6 slopes(affine x/y,decoded x/y); 7 source slopes x/y + affine/decoded motion delta; 8 POM t(affine,decoded,source,BC4), −1 if none; 9 flags(interior l0,l1,source motion delta,0). Analysis checks finite rows, actual point uint16 mismatch count, clamp base flags all false, actual filter/normal/motion/POM differences by tag and actual anisotropic vs matched8 distinction.

The shader compiles from runtime RDShaderSource and extracts bindings from actual returned SPIR-V decorations, to avoid supplying unused bindings after native optimizer. GPU backend compilation and D3D12 cross-compilation **still pending**; first smoke must stop on any invalid resource/shader/output and record error, not fabricate. Godot parser CPU accepted runner but RD runtime not executed. Optional `--bench=1` dispatches six codec modes × four specialized operations: height, finite difference, POM24+6, explicit8-tap. Each 65,536 output samples, three warmups, six timed submit/sync trials, output checksum. These are **CPU wall submit/sync**, not GPU frame timings. Optional raw RD timestamp receipt `--rd-timestamps=1` only if device supports local timestamps (verify units/nonzero/order; no automatic GPU-time claim). Separate actual frame metrics below are stronger.

## Real shader cost, offline only

Shaderc26 variants compiled successfully (probe opt0/2, specialized6×4 opt2), actual static SPIR-V bytes/counts/bindings in compile-results.json. Not actual execute counts, especially loops/branches or driver optimization:

| Operation | Native R16 SPIR-V B | Affine B | Native sample/fetch static sites | Affine sample/fetch static sites |
|---|---:|---:|---:|---:|
| height | 2,164 | 10,120 | 1/0 | 2/8 |
| finite-difference normal | 2,904 | 30,872 | 4/0 | 8/32 |
| POM24+6 | 3,692 | 18,832 | 2/0 | 4/16 |
| explicit 8tap | 2,968 | 10,892 | 1/0 | 2/8 |

Even coherent interior uses two separate mip samples/metadata vs a single native trilinear operation, boundary branch additional metadata and code fetches. POM can amplify cost severely; this is **memory/accuracy specialist**, not GPU speedup expectation. Device residency, texture caches and branch/wave coherence need actual test. Native BC4/R16 may be faster even if storage/quality differ.

## Actual scene visual and frame benchmark

`scene.gd` creates a real Godot perspective camera and one or24² repeated authored-height proxy panels (same two-triangle mesh and geometry, material, camera, lights across tiers, no displaced silhouette). Shader has variant defines HEIGHT_MODE and OPERATION, linear R16/BC native samplers and guarded R8 code/meta texture. Godot spatial uses one RGBA8 metadata texel packed word (not sRGB), unlike RD SSBO, so actual renderer cost may differ and is deliberately measured separately. Height tint, finite-difference slope normal, fixed24-step+6 POM, aniso: native true textureGrad vs candidate explicit8tap approximation. Source UV axes fixed to panel; normal derived from same physical height, no independent normal asset. POM is proxy UV only, no real displaced depth/shadow, same geometry so cannot claim real relief silhouette. No Cloud Claude relief feature integration. Directional lit PBR, all shadows off to isolate texture cost, no MSAA/TAA/FXAA/Vsync where driver permits. Fixed identical orbit by frame index, 8–62° elevation close/dense, mip phase and grazing. Frame records actual measured viewport GPU/CPU ms and visible primitives/draws; GPU >0 at least90% frames or no valid GPU timing. Screenshots after independent timing and eight settle frames overhead/ordinary/grazing. Compare appearance and temporal motion to native full data, not just synthetic CPU error. Shader resource constructed/headless parser accepted, actual backend spatial compilation/screenshot pending.

## PC Claude run only when authorized

Separate checkout of this branch, run Godot/Mathdot executable without editor. Driver flag explicit. Start real Vulkan one rock probe; stop on shader/format/output errors and preserve logs:

```powershell
& $Engine --path . --rendering-method forward_plus --rendering-driver vulkan --script rd_probe.gd -- --case=rock --bench=0 "--out=C:/Temp/affine-height-rock-vk"
python analyze.py C:/Temp/affine-height-rock-vk rd > rock-analysis.json
```

Then wood, clamp, and D3D12 only if authorized build supports it. Never substitute Compatibility/CPU or treat wall time as GPU. Validate point count mismatch zero against decoded native, clamp base flags all fallback; compare actual sampler error vs source tolerance and per-level certificate from manifest (allow at most explicit 0.5 source count quantization when judging source averages; if hardware weights cause larger error, report and HOLD, not relax silently). Actual source-repeat/clamp diagnostic difference expected at texture borders. Actual native anisotropic vs explicit8 tap different filtering definitions; only matched taps comparison is expected to be closely equivalent. Inspect near-grazing/mip changes and POM root jumps; small point errors alone don't ensure root continuity. Any candidate source-height/normal budget violation, hard visible seams, unstable or blank screenshots => no integration.

Quick close visual smoke (one setting per process):
```powershell
& $Engine --path . --rendering-method forward_plus --rendering-driver vulkan --resolution 1280x720 --script scene.gd -- --case=rock --tier=affine --operation=pom --grid=1 --frames=60 --warmup=30 --screens=1 "--out=C:/Temp/affine-height-smoke"
```
Compare native/affine/decoded/BC4/opt/BC5/fallback same case and operation, unique directories.

Serial Windows driver matrix prepared, untested on Windows:
```powershell
.\run_matrix.ps1 -Engine "C:/path/to/mathdot.exe" -Output "C:/Temp/affine-height-vk" -Driver vulkan -Cases rock,wood,clamp
# Add -RDBench and/or -Scene -Visuals for separate authorized runs.
```
Default three RD probes only. Scene matrix ABBA native/affine for each operation (height/normal/pom/aniso) and real case; dense grid24 configurable. Optional close POM visuals seven tiers; never benchmark clamp as a material. Use fresh output directory per experiment; no overwriting. No parallel GPU runs; same engine/driver/resolution and idle GPU, check thermal clock, actual timing available. `python analyze.py <output> scene` groups per tier/renderer. Demand repeatable frame-time and acceptable visual quality before claiming production benefit. Because R16 native has much simpler shader, reasonable answer may be **HOLD** unless reduced memory improves bandwidth in actual crowded scene.

## Cloud acceptance so far

Official Godot4.8 stable 6b1d9928d. CPU validation48 checks: 24 exact file hash/size, native Image R8/R16/BC4/BC5 raw data and mip counts, metadata and route words. 64 actual headless scene constructions (56 real case/tier/op close, four real dense576 panel POM, four clamp diagnostics) no errors/warnings. Headless unsupported clamp addressing, NPOT and default attempted native GPU all intentionally exit2. Python syntax compiled. Actual shaderc26 compile receipts, Godot GDScript parser/resource load validated. **No GPU rendering or timing, no D3D12 backend compile, no real screenshots**, spatial backend compilation pending. 
Reproduction: copy original research branch (height_codec.py, bc4_opt.cpp, prior payload manifest+code/meta b64, public source manifest). Download exact source PNGs hash-verified; compile previous bc4-opt.so; `python prepare.py <prior-dir> .`, `python prepare_clamp.py <prior-dir> .`, `python compile.py`, `godot --headless --path . --script rd_probe.gd -- --validate-only=1`. Binary native payloads already supplied; PC does not need Python encoder or external downloads to run. All inputs SHA verified; no source/production modification.
