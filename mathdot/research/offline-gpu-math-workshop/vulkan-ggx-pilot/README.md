# Real Vulkan offline GGX LUT pilot (no additional compute SDK)

A fixed, nonshipping offline workshop sample, standard GGX single-scatter integral from the preceding CPU/HIP reference. No new BRDF theory, no real renderer change, no arbitrary shader or command endpoint. Uses only a bounded known compute shader and local RenderingDevice on real Forward+ Vulkan. The CPU reference generates the same 2048 Hammersley samples as previous GGX baker at 32×32 output; CPU double is the finite-sample acceptance oracle. Stored FP32 input/output used by the GPU, and independently timed four-thread CPU FP32 uses identical rounded inputs. Actual GPU device is identified before the four fixed 16-group dispatches. No CPU time claimed as device event time.

## Run from fresh isolated copy

In a trusted Visual Studio developer shell (MSVC C++17):
```
cl /nologo /std:c++17 /O2 /EHsc /W4 reference.cpp /Fe:reference.exe
reference.exe
godot.windows.editor.x86_64.console.exe --path <absolute fixed folder> --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --script res://pilot.gd --quit-after 1200
python png_lut.py
```
Or compile the CPU reference using C++17 and pthread on Linux. Do not use headless mode (local RenderingDevice unavailable). Keep host timeout, reject ERROR/script errors and synthesize no values if unsupported. Use the trusted current fixed source incl. copied unchanged ggx_lut.hpp. No SDK install, driver change, runtime dependency or user asset access. Output generated locally: sample float32 array and double reference, fixed 32×32 CSV, encoded 16-bit linear RGB PNG (A=R B=G). Encoding discloses clipping and precision loss; verify texture importer color/orientation/format before actual use.

## Two actual Windows physical GPU runs

Native Mathdot corrected Windows executable SHA74658cd7925cbb0f5ed38fe40aca701550cf2e45ba40654b6f925186f08132c0, AMD RX9060XT Vulkan1.4.367, four-thread MSVC CPU reference, no HIP SDK required. 2,097,152 finite Hammersley integration samples per dispatch. All four GPU dispatches in both fresh runs had max absolute error 1.953711706e-6 and RMS3.07089974e-7 vs finite double CPU reference; same CPU FP32 max. Finite sampling no exact integral claim, peak energy1.000091 slight overshoot. Both launches clean. CPU64 calculation wall6.35/6.38ms, CPU32 warmed approximately4.46/3.91ms median of last three. GPU warmed dispatch+sync+readback ~0.604/0.593ms median last three, ~6.6–7.4× faster for this specific warmed computation; wall timings, not isolated GPU events or actual game throughput. Cold setup plus first readback82/107ms vs CPU reference total12.4/12.9ms (includes generation and files). Full GPU process startup/output I/O not included in the 82/107, so definitely not a cold-run win. No automatic crossover claim; larger size and repeated offline batch economics require independent tests. All sample/reference/CSV/PNG hashes identical across both runs, including 4762-byte PNG SHA15accee5900fb538e5e8e081b9eeb5534cc66e4fd033b81fadca8c49fd2de60c. PNG clips 14 near-unit finite-sample channels; max encoding error5.21e-5. Actual results-windows.json records timings and hashes. Do not assert portability to NVIDIA until tested there.

This is the first measured cross-platform-API candidate for the offline mathematics workshop; standard assets require no GPU-compute SDK for final game use. HIP/CUDA port remains optional and untested.