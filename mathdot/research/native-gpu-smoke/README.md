# Real Vulkan fixture smoke test: LTC2 shader include regression

Run from a trusted local checkout with a trusted Vulkan-capable editor binary, for example on Windows:

```powershell
python mathdot/research/native-gpu-smoke/run.py --godot D:/Projects/Mathdot/bin/godot.windows.editor.x86_64.console.exe
```

The runner copies only two known, hash-pinned Mathdot fixture projects into fresh local temporary directories, runs each with Forward+ and Vulkan (not headless), waits for 16 real frame-post-draw signals, captures a 960x540 PNG and verifies the identified driver/adapter, frame coverage, contrast and clean logs. It rejects shader or script errors independently of process exit and reports retained logs/images/summary path. Fixed frame cap and process timeout; no arbitrary scene selection, no production project edit. Clean output is a smoke gate, not performance, quality, exact reference-pixel or production shader acceptance. Driver logs can expose errors that headless assertions cannot. A software adapter is not accepted.

## Actual Windows regression, 2026-12-28

Native build from d58d0133b on Radeon RX 9060 XT, Vulkan 1.4.367, 4.8 custom editor, MSVC 14.5, accesskit=no, d3d12=no. Headless microdetail QA 8/8 (81+189 native checks, 36 negative controls), 5.203 s. First non-headless renderer smoke produced images and exited 0, but **120 ERROR lines per scene**, all shader parse errors rooted in `mathdot_ltc2_uv` being undefined in the area-light include (downstream pipeline nulls). Native GPU smoke must reject this; replay of both saved failing logs indeed rejects despite valid PNG and exit 0.

Root cause: the environmental compute entry points sdfgi_direct_light.glsl, voxel_gi.glsl, volumetric_fog_process.glsl include area_lights_inc.glsl, which now calls the LTC2 atlas coordinate remap defined in storage/metal_f82_inc.glsl. These three entry points had not included that file, unlike the forward scene and GLES paths. Minimal correction includes the existing helper before area_lights in each compute entry point, without changing math, texture layout, material defaults, feature switches or shader algorithms.

Incremental rebuild 38.08 s. Both fixed fixture reruns: 16 draw signals each, 960x540, no ERROR lines, same exact PNG SHA256 as before fix. Independent second invocation via checked runner again passed 2/2; `results-windows.json` records exact device, native executable SHA and PNG digests. Failing logs not committed due size/noise; source-level fix + reproducible native smoke and negative-control counts. No area light visual parity claim, no broad 3D scene validation, hardware timing or universal driver support inferred. Next evaluate actual material/light scene and quantitative paired microdetail captures separately.