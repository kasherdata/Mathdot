# Mathdot offline GPU mathematics workshop (AMD + NVIDIA research proposal)

2026-12-28. Requested by the project owner for coordinated investigation by the Mathdot and Bosun MathLab lanes. **Research proposal, not a tested GPU implementation.** Keep the real-time renderer on its existing graphical API; a separate offline compute tool can spend seconds or minutes on a mathematical problem and then write ordinary assets, tables or verified reports. No CUDA or ROCm runtime dependency should be imposed on a shipped game.

## Cross-vendor design
- A portable scalar/double-precision CPU reference is the acceptance oracle. A multithreaded CPU baseline is required for meaningful speed comparisons.
- An optional HIP/CUDA C++ computation backend implements the same bounded algorithm and input/output schema. HIP is source-portable, not a guarantee of identical performance or support; validate toolchain, driver and device separately on each vendor. Native CUDA on NVIDIA is also valid; avoid vendor-specific implementation assumptions in core mathematical definitions.
- Vulkan compute is a third candidate for a common graphics-era platform. Benchmark it where appropriate rather than assume it is faster/slower than either vendor-native SDK.
- Write standard assets such as PNG/EXR, mip-chain DDS/KTX2, glTF-compatible weights/geometry, directional coefficient textures, or reproducible JSON/binary lookup tables. Store double reference and metadata separately, gate lossy output quantization. The engine reads the resulting artifact with no compute SDK installed.
- Use offline batching, finite job sizes, explicit scratch/output directories, bounded memory budgets, independent acceptance tests, and exact input/source hashes. Report numerical precision, actual device, toolchain, wall time, and peak device memory. Compare total end-to-end time including I/O, host/device copy, initialization and fallback; separately report device-event kernel timings. Benchmark with other GPU jobs stopped. No inference-model requirement.

## Candidate lanes, grounded in research already in this repo

| Lane | Mathematical computation | GPU opportunity | Acceptance gate |
|---|---|---|---|
| Material and texture bakery | Fitted mipmaps (#135), parameterization-weighted least squares, filtered virtual-detail and phase footprints, slope covariance, exact periodic mask distance transforms | Independent texel/footprint evaluations; FFT/convolution where applicable; batch candidate fitting | Equal output storage; reference error, held-out temporal motion, compression/export fidelity; preserve authored identity. Signed periodic EDT exact against original oracle; avoid replacing exact algorithm with approximate jump flooding by default. |
| Geometry and character workshop | Surface connection-Laplacian grooming (#132), robust local-coordinate mass properties, skin-weight optimization, offline hierarchy key selection | Sparse matrix-vector and reductions in large fits, independent vertex/bone regressions, batched mesh processing | Residual and constraints vs independent CPU solver; deformation held-out tests, no increased anatomical leakage; preserve local coordinate precision. Never silently accept a worse rig. |
| Lighting/material reference bakery | Physically calibrated microfacet mixture integrals, spectral cap/footprint filtering, fitted BRDF/PBR LUTs and radiance probe coefficients | Large independent quadratures per texel/view/light, batched coefficients, GPU reductions; expensive reference -> cheap validated runtime representation | Convergence independent of GPU result; energy/reciprocity as appropriate, errors across held-out grazing and multimodal cases, actual runtime storage and shader timings. |
| Offline experiment runner | Fixed research fixtures, large deterministic seed sweeps, calibrated fallback conditions | Batched fixed matrix of experiments and comparison reductions; retain per-case provenance | Match CPU references and known adversarial/failure cases, reject nonfinite output; no arbitrary runtime execution interface. |

### First demonstrator: batched material reference integrals
Start with independent query/mixture evaluations, fixed input arrays and a strictly bounded quadrature for an authored footprint distribution; this is embarrassingly parallel and does not require external sparse or FFT library support. Produce a deterministic coefficient/reference table and error summary, not a new shipping shader. Compare the existing double CPU oracle against GPU float and supported double precision separately (no assumption that a consumer GPU has fast FP64). Vary query sizes 1k/16k/250k/1M and batch lengths after estimating VRAM. Use exact integer indexing and finite-range cases, then test cancellation, high curvature, small values, and a dense independent reference. Retain CPU path when launch/copy overhead wins or accuracy fails. Confirm on both vendors before declaring a portable speedup; no specific API performance claim yet.

### Environment and collaborator handoff
- AMD RX 9060 XT is listed in the Windows HIP SDK support matrix. The Windows ROCm/PyTorch compatibility matrix notes only part of the ROCm stack is supported; check the required library, not just the GPU model. Use HIP SDK for the proposed minimal standalone kernel; do not install until the current dedicated Vulkan build and baseline GPU tests are stable.
- For NVIDIA, use the installed CUDA Toolkit and supported GPU/driver; compare native CUDA kernels and HIP source port if supported by the actual OS/toolchain. Do not insist that the NVIDIA lane install AMD runtime. CUDA libraries (cuBLAS, cuSPARSE, cuFFT) have analogues in the AMD/portable ecosystem, but support and numerical behavior must be checked per platform. No need to wait for either sibling's hardware to write and validate CPU reference math.
- If a useful GPU-specific optimization emerges, isolate it in an optional backend behind the same artifact format; retain verified CPU fallback and shared test vectors. Please add findings, source hashes, reproducible probes, and negative results to the research ledgers. No automatic change to renderer defaults.

## Primary API references
- [Godot renderer architecture and drivers](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html).
- [AMD Windows HIP SDK hardware/system requirements](https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html).
- [AMD Windows ROCm framework compatibility](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html).
- [AMD HIP porting guide](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_porting_guide.html).
- [NVIDIA CUDA programming guide](https://docs.nvidia.com/cuda/cuda-programming-guide/) and [CUDA libraries](https://docs.nvidia.com/cuda-libraries/).

**Status:** proposed architecture and practical first experiment; no installation, build, GPU execution or speed claim for this workshop as of this note.
