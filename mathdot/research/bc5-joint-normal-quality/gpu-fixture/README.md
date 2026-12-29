# Locked native BC5 hardware and actual standard-material fixture

**Not run on GPU.** Cloud CPU generation, full-image native compress parity and decompression, GDScript parse-only checks, and independent CPU mock sampling analyzer checks passed. No matched Mathdot GPU result or graphics quality claim. Run only after explicit hardware permission on matching native Mathdot Forward+ Vulkan. No engine source, private assets, imports or defaults changed.

Parent research b9e6104c0e613efc4567a366ddfad069a3462f56. Locked 16 authored 32×24 textures, 8 families ×2 corpus seeds. Ordinary 4×4 blocks, no mipmaps; six byte configurations per texture: raw RG8 source, native BC5, strong independent scalar, strict joint angular, guarded scalar filtered, hybrid filtered. Exact locked selection reproduces original 307/69 and244/41 accepted counts. Never retune with GPU readback. Compressed 16 bytes/block, raw 32. Source hashes in parent README. Entire full-image actual official native CPU compression bytes matched expected per-block concatenation for all16 images and all80 BC5 decompressions valid. GPU format support and actual material format are separate runtime gates.

## Preparation and commands

Unpack fixture.json.gz to fixture.json (verify fixture.sha256) or reproduce via `python make_fixture.py ..` with archived parent rows.json.gz/decoded.json.gz and coherent-case equivalents. NumPy required. Use isolated project/profile and actual matching editor binary; a normal rendering display session is required for material readback. Do not run on another user's GPU or during gameplay.

```sh
godot --headless --path . -s validate_cpu.gd
godot --rendering-method forward_plus --rendering-driver vulkan --path . -s sample.gd
python analyze_gpu.py
godot --rendering-method forward_plus --rendering-driver vulkan --path . -s material.gd
python analyze_material.py
```

For parse-only in cloud, `godot --headless --path . -s sample.gd --check-only` or material.gd. These **do not execute the fixture**. sample.glsl SPIR-V compile is a runtime gate, not tested in cloud. GPU sample script refuses unsupported native BC5 format; material script requires Forward+, checks actual underlying RD texture format on render thread for every capture (BC5_UNORM_BLOCK or R8G8_UNORM as intended), records adapter, rendering method and capture format. No arbitrary shader inputs; fixed project.

## Part A: actual hardware sampler

Local RD, actual BC5 hardware sampling and actual uncompressed R8G8_UNORM reference. One level, periodic nearest and bilinear samplers, fixed shader textureLod. Each of96 captures returns 768 exact center queries plus4096 independent random UVs paired with fixed translation (.317,-.213), i.e.8960 RG pairs (nearest/linear) per capture, 860160 queries total. Output ~14MB binary. Nontrivial native positive controls, constant endpoints, finite values, raw channel readback, expected code-level ideal deviation <=1.01/255, expected linear sample from actual measured texel centers <=2.1/255 for finite interpolation precision (diagnostic tolerances, **not** quality thresholds). Quality separate: reconstructed positive-Z normal, actual GPU strict candidate no aggregate/max per-block regression vs native, actual hybrid all heldout family SSE/max/motion no worse than native or guarded scalar, and nontrivial aggregate improvement. Any failure HOLD; no threshold relaxation or retuning. Note original dual model did not cover arbitrary driver interpolation. CPU mock ideal/floor sampling using exact same query seed passed all analyzer gates; mock logs explicitly CPU-only and not GPU evidence.

## Part B: actual standard Forward+ material

StandardMaterial3D, no custom BRDF, orthographic procedural quad filling256×192 viewport, actual ImageTexture from locked raw or compressed bytes, normal mapping scale1, no mipmaps, linear filter, repeat, two directional-light/roughness/metallicity settings (diffuse-ish rough.45 and shiny metal rough.09), no sky/reflection/shadow/temporal effects. Rendered texture formats checked on render thread via RenderingServer.texture_get_rd_texture and RenderingDevice.texture_get_format, exact format gate; no implicit fallback. Two flat normal positive controls, four raw repeats, 192 actual variant frames =198 captures total, ~156MB RGBAF converted native viewport output. Actual source output format recorded, not promised HDR if backend returned LDR. Interior pixel comparison against uncompressed source native standard material. Require nonblack flat and strong nontrivial normal-map differences for near-horizon controls, repeat max<=1e-6, aggregate hybrid SSE lower than native, no per-family hybrid SSE increase vs native or guarded scalar. Report max pixel squared error even if aggregate passes; any regression HOLD for blanket promotion. Quality choice may still trade worse isolated pixels for overall appearance; no unqualified claim. Not real game assets, animated camera, arbitrary TBN/normal_scale, mip/anisotropic/LOD/IBL, or benchmark. Future real-material and timing gate after this fixture. Original offline cost ~130–244 seconds serial per4K image (rough kernel estimate, not measured actual import time); GPU sample fixture does not measure import speed.

Keep complete physical results, actual adapter/version and exact build SHA, including failed activation/format/quality evidence. Do not modify candidate bytes or guard if hardware reveals different behavior.
