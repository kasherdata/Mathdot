# Fitted albedo textures (research brief 135)

An opt-in offline tool. No Mathdot engine, importer, shader, default texture, or game change is made.

Conventional downsampling averages texels and then the GPU's bilinear reconstruction blurs them again. For each authored level this tool minimizes the squared error of the *reconstructed* color, in linear light, subject to each output RGB channel remaining in [0, 1]. It uses sparse, separable bilinear matrices and an accelerated projected-gradient solver, followed by 8-bit sRGB quantization and a quality gate. The highest mip (level 0) targets the original master; lower mips target a centered box blur of the original master at that level's master-to-mip ratio. Each level is fitted from the master rather than the preceding mip. At original resolution the mip-0 bytes are left exactly unchanged. Edge rules can be tiling wrap or clamp-to-edge.

## Use

From this directory, Python 3 with NumPy, SciPy and Pillow:

```sh
python -m pip install -r requirements.txt
python fit_texture.py high_res_albedo.png fitted.dds --downscale 4 --boundary wrap --baseline-out box.dds
python test_fit_texture.py
```

Power-of-two source dimensions and downscale factors; rectangular sources are supported. Max master 4,194,304 pixels and 4,096 texels on either axis. Files must decode to opaque RGB/RGBA 8-bit sRGB colors; convert any embedded ICC profile to sRGB first and remove the profile. Do not use with alpha, normal, roughness, masks, height, HDR or linear data textures.

Output is an **uncompressed RGBA8 DDS with all author-supplied mips**, including 1×1. Both files have the same dimensions and number of mip levels. The printed JSON lists each chosen level, box and selected linear/sRGB MSE, and sRGB PSNR improvement. A null PSNR gain means one of the errors is exactly zero. Candidates that regress either measured error on the mip's own target are rejected. This gate is not a guarantee about actual minification or visual artifacts.

Use `--downscale 1` (default) to preserve master resolution and fit only the mipmaps. `--boundary clamp` for non-tiling textures; match the runtime sampler and set bilinear/mipmap filtering. If full-strength fitting exaggerates hard edges, rerun with `--strength 0.5` or keep the box version (0 produces that version). Preserve the original input and use a separate material on a trial asset before adoption.

### Native optional BC7 export

The accompanying Godot 4.8 script checks that the native DDS loader preserves every byte of the authored uncompressed mip chain, uses Godot's own CPU BC7 encoder and decoder, and can write a BC7 sRGB DDS containing those compressed mip levels. The script reloads the compressed file in memory and checks compressed bytes and mip count before writing. It needs a Godot build with BPTC support (the official 4.8 Linux build was tested). Use output base sizes of at least 4×4 for BC7.

```sh
godot --headless --path . --script verify_bc7.gd -- fitted.dds fitted_decoded.bin fitted_bc7.dds
```

The decoded raw file is for QA. The optional last argument is the shippable BC7 DDS. All output paths must be new. Use the DDS as a color texture in a material in Godot; avoid regenerating mips on import or resaving individual PNG levels. To reliably read custom mips, the tested Godot image API is `Image.load_dds_from_buffer(FileAccess.get_file_as_bytes(path))`; normal texture upload and rendered material appearance still need testing on the intended renderer/GPU. For example, to construct a texture from a loaded image without regenerating its mip chain, use `ImageTexture.create_from_image(image)` (not validated as a rendered draw here).

## Evidence and decision

Tested versions: Python 3, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0; official Godot 4.8.stable.official.6b1d9928d. Six test groups pass: independent scalar basis and centered box kernel comparisons; 216 channel-wise dense bounded least-squares comparisons across random rectangular shapes and two boundary conditions (max objective error above the dense oracle 1.39e-8); known exact recovery; complete mip dimensions/quality gate and unchanged top; exact box with zero strength; actual CLI, DDS Pillow read, no-overwrite and transparency rejection.

An independent CPU sampler measured six existing, read-only project painted albedos (generic material labels only; no original assets or private project paths published) (1024² master → 256² shipped top, all 9 mips; wrap; 60 solver iterations and full strength). The baseline was direct-from-master linear box mips, not an assertion about exact renderer importer settings. Native Godot loaded 12 DDS files, all uncompressed mip bytes exact, and CPU BC7-compressed/decompressed all 12; the optional BC7 export also reloaded byte-exact for all six candidate chains and one extra rectangular clamp case. Average results, sRGB PSNR improvement:

| Evaluation | RGBA8 | Native CPU BC7 round trip |
|---|---:|---:|
| Magnification sampled at the 1024² master centers | +1.29 dB | +1.08 dB |
| Rotated square footprints, trilinear LOD .5, 1, 2, 3 (mean) | +2.03 dB | +1.57 dB |

Median CLI bake/write elapsed time about 4.05 s per master (one BLAS thread, concurrent engine build; not a performance promise). At the same 256² dimensions, candidate and baseline BC7 have identical block/mip storage size. The original research's renderer benchmarks were not reproduced here; this is **CPU sampling of native compressed/decompressed texels**, not a GPU rendering or timing result. Absolute game-frame improvement is unknown.

The checkerboard lost 0.19 dB after BC7 at LOD 2, despite the local per-level acceptance gate. At 4× magnification, visual inspection of the flagstone crop showed an undesirable zigzag/dark rim along a few hard grout edges even as the numerical metric improved. The bark crop looked sharper with less loss of detail. **Do not enable globally**, automatic visual gating is not implemented. Compare your real material at ordinary camera magnification, moving and still, after compression. Keep the better-looking version, not necessarily the higher-PSNR version. UI/text and high-contrast edges may prefer the original box filter. Hardware shimmer, anisotropy and all render-side quality remain open.

To reproduce the workload metric using your own opaque 1024² texture masters:
```sh
python benchmark.py --out-dir scratch-benchmark --godot godot path/to/texture1.jpg path/to/texture2.jpg
```
The benchmark emits per-image JSON lines. Its quadrature samples a rotated square from the master bilinear map; prediction uses a separately implemented four-neighbor read and linear blend between adjacent mips. It requires an output top of at least 16×16 for its LODs. It is a deterministic spatial approximation, not temporal aliasing analysis. The research assets themselves are not included.

Source: research brief 135 supplied by the project owner; implementation and validation here are independent. No external code or images bundled.
