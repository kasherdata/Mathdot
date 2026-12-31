# Better native BC5 normal maps with an offline search, no runtime decompressor

**Research-only / HOLD production.** This is normal-map encoding, not scalar BC4 height coding, a new runtime sampler, or an engine change. Godot Forward+ normal reconstruction at the pinned main `bf41ec6f404134866689e719403b9dfd13d73247`, scene_forward_clustered.glsl:1503–1508: sample encoded XY, remap to [-1,1], reconstruct positive Z, normalize tangent-frame mix. BC5 stores two separate 8-byte BC4 blocks. Our files are *ordinary BC5_UNORM*, preserving bytes, format and hardware filtering/decoder instructions at runtime. The significant benefit is expensive offline exhaustive endpoint search; joint filtered search is marginal and conditional.

## Model, controls and actual evidence

- Standard Pillow 13.0.0 BC5 encode, official Godot 4.8.stable.official.6b1d9928d actual CPU headless Image.compress(S3TC, NORMAL) and our mathematically strongest independent least-squares baseline for the actual 8-bit integer decoded palette. Every endpoint pair (65,536) for each channel is scanned, independent nearest indices exact for each. All **524,288 palette entries** tested, exact against independent Pillow decoder; GPU interpolation precision may differ. Official Godot RGB8 (reconstructed Z) and RG8 input produced identical actual byte payloads in all ten cases. This does not compare hardware import Betsy: core/io/image.cpp:3292–3343 attempts GPU compression if configured then CPU fallback. Test this actual GPU path separately before a recommendation.
- Joint candidate shortlist: best 12 endpoint choices/channel from independent SSE, pair them (144 possibilities), choose per-texel index pair among 64 decoded XY combinations minimizing angular chord distance. Keep best 8 plus independent baseline. Actual Pillow decode every candidate and choose per-block angular minimum. A second three-sweep coordinate descent chooses candidates by point loss + .50 center bilinear loss + .25 offset (.2,.8) loss, including affected neighboring cells/wrap seams. Small mips <4 choose point only. This is not global joint optimum; independent SSE exact for the tested integer palette, shortlist limited. No novel universal mathematical theorem.
- Disjoint 32² development/heldout crops at offsets (256,256) and (768,768) from **four real CC0 1k OpenGL normal textures**, SHA256 and API MD5 checked: wood_floor, fabric_leather_01, denim_fabric, rock_04. Two synthetic controls (grazing normals near disk boundary and high-frequency checker). Reference is RG8 source and explicitly box-rounded mip chain, not Godot's undocumented importer mip policy. Each mip's source 8-bit values encoded independently, BC5 blocks total 1,392 bytes vs RG8 2,730 B (49.0% less than uncompressed; all five BC5 alternatives equal). RG8 source is exact by definition, not a claim about original high precision.
- Actual raw BC5 blocks archived and independently decoded. Continuous bilinear/trilinear wrap, 4,096 randomized held-out phases, 4,096 irrational/fixed heldout offsets, 8-tap elongated filter proxy, subpixel displacement (.37,-.21 pixels), angular point error, diffuse and narrow GGX-shaped lobe residual. Reference normal reconstructed after XY filtering, as in shader. Actual hardware anisotropic kernel/precision and runtime full BRDF not validated. Model is normalized tangent-frame unit basis and normal depth=1. Use actual normal/roughness/glints and camera paths for full GPU acceptance.

## Measured results, arithmetic mean across eight real crops (degrees RMS unless stated)

|metric|Godot CPU|Pillow|exact independent|joint angular|joint filtered|
|---|---:|---:|---:|---:|---:|
|base-point angular|1.0492|1.6499|.5480|.5462|.5477|
|random trilinear angular|.73765|.65270|.17776|.17825|.17288|
|heldout phase angular|.73373|.63315|.17004|.17168|.16639|
|8-tap aniso proxy angular|.71569|.51477|.12842|.12790|.12188|
|motion vector residual|.001980|.003881|.001291|.001283|.001316|
|motion shading residual|.35439|.61826|.27587|.25377|.24277|

Strong independent baseline vs Godot CPU: point −47.8%, random trilinear −75.9%, aniso proxy −82.1%, motion vector −34.8%, no added encoded storage. All 8 real crops win point and random phase against native Godot CPU. Further joint filtered vs independent: random trilinear −2.74% average (all8); heldout phase −2.15% (all8); aniso −5.09% (7/8). **Motion vector error worsens ~1.94% and only one real crop improves; point RMS improves only 3/8; point max increases up to .155°**. Joint is a conditional tradeoff, not universal win. Independent is the safer low-risk native-format quality option, provided broader full-material testing and import-time budget.

Examples: rock heldout random trilinear Godot .9510° → independent .4958° → filtered .4886°; wood heldout .6343° → .0611° → .0576°. Grazing control base-point angular 8.755° independent → 6.242° filtered, but aniso proxy 1.087→1.128° and random trilinear slight gain; checker has perfect base point in independent and all candidates, joint adds no useful point quality. No runtime GPU FPS gain claimed: payload and native shader identical, only offline encoding quality. CPU search is intentionally expensive: ~.89–2.13 seconds per 32² mip chain incl candidate processing and evaluation on this cloud, so 1k materials require much faster compiled endpoint scoring or an optional offline high-quality setting, not default imports. No timing extrapolation as a guarantee.

## Reproduce

```sh
c++ -O3 -std=c++17 -shared -fPIC encoder.cpp -o encoder.so
python acquire.py
OPENBLAS_NUM_THREADS=1 python study.py
godot --headless --path . -s native.gd
godot --headless --path . -s native_rgb.gd
OPENBLAS_NUM_THREADS=1 python native_eval.py
python archive.py
```

`archives/*.zip` are compact raw fixture packages **inside repo**, not external delivery; each has RG8 reference, five exact native BC5 payloads and per-case result.json. `archive-manifest.json` has SHA256 per member incl archive. Godot RGB variant identical, omitted as duplicate. Unzip each to reproduce/filter without fetching full assets; `sources.json` records CC0 provenance. The source scripts use installed Pillow (MIT-CMU) and NumPy (BSD); no third-party encoder source copied. Microsoft public BC5 layout and Poly Haven CC0 license links in PLAN. Independent C++ research code. No engine, reserved or main changes; no PC, GPU or actual game testing. Hardware verification: upload same BC5 bytes into native Vulkan/D3D12 texture and RG8 source, match mip, sample normal and roughness, compare motion and real scenes. Also test actual Godot GPU import compressor before accepting. Keep original fallback and never auto-select only by mean score.
