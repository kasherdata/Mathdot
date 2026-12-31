# Optional HIP offline math workshop: material reference LUT

A standalone pilot producing ordinary texture assets, not a renderer or a runtime
dependency. The fixed synthetic workload integrates the single-scatter isotropic
GGX microfacet response for a uniform incident environment. It is useful as a
reference for material fitting, including checking proposed cheaper approximations.
No Godot source changes. No AI inference. No shader/device timing has been measured.

## Which math to bake offline?
- Texture/mipmap fitting: many independent reference footprint integrals,
  procedural spectral evaluation, per-texel distribution statistics; candidate
  use of rocBLAS/hipBLAS for large dense batched least squares, or a custom
  deterministic gather/reduction (do not assume FP32 normal equations stable).
  Keep actual texture artifacts and quantization/color-space metadata.
- Asset mathematics: mesh connection-Laplacian and skin-weight constrained
  sparse systems. hipSPARSE/SpMV plus dot products can accelerate large,
  repeatedly solved systems, but setup, upload, preconditioner and sequential
  iteration reductions matter. Verify hard constraints, SPD/conditioning and
  final residual independently in FP64. Preserve CPU fallback and ordinary
  mesh/bone/weight exports.
- Reference lighting: independent material/BRDF quadrature queries (pilot here),
  reference probes or texture-space visibility samples. HIP Ray Tracing is a
  separate optional dependency; first validate basic HIP kernels only.
- Keep all three tools opt-in, isolated (no HIP SDK required to run a shipped
  game), bounded in memory and per-launch duration, and use content-addressed
  reference metadata for offline generated artifacts. Vulkan compute remains
  the portable alternative, and CPU is the correctness authority.

## Mathematical model
The target is integral of f_r(v,l) * N.L over the light-direction hemisphere,
for F0 on [0,1], with Schlick Fresnel F=F0*(1-Fc)+Fc, Fc=(1-V.H)^5.
The output stores coefficients A,B such that result=A*F0+B. Importance-sample
half-vector GGX distribution D*(N.H); the reflection Jacobian yields
p(l)=D*(N.H)/(4*V.H). The resulting sample weight is
G2*(V.H)/((N.V)*(N.H)). G2 is the height-correlated Smith expression; roughness
r maps to alpha=r^2. Sample both variables away from singular endpoints.

Primary maths references: Walter et al. GGX distribution and half-vector sampling,
https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.html ; Eric Heitz
height-correlated joint masking-shadowing,
https://jcgt.org/published/0003/02/03/ . All source here is an original implementation
of the standard mathematical equations, not novel BRDF theory.

## Test (CPU)
```sh
c++ -O3 -std=c++17 -Wall -Wextra -Werror -pthread bake.cpp -o bake_cpu
./bake_cpu
python png_lut.py
```
On Windows, an existing compatible MSVC developer command prompt can try
`cl /std:c++17 /O2 /EHsc bake.cpp /Fe:bake_cpu.exe`, then run the binary and
the same Python script. MSVC build has not been tested.

Fixed 64 x 64 grid, 8,192 Hammersley samples per texel (33,554,432 sample
evaluations), FP64 and FP32 CPU paths with four threads. CPU fixture validates
finite and nonnegative values, independent direct integration and analytic
normal-incidence r=1 energy (unit Fresnel = 1-ln(2)). A 64-texel subset
includes grazing/small roughness and compares to 65,536 samples. It emits
full-precision CSV and ordinary linear RGB16 PNG (A=red, B=green, blue=0).
Test is only approximate: low/high sample max disagreement ~0.009; there is
tiny finite-sample energy overshoot and PNG encoding clips 32 A values,
with max encoding error 1.34e-5. This is a research reference/asset-baker
prototype; raise sampling/adaptive convergence and check texture importer
linear color/orientation/format before use. No assertion of engine LUT parity,
multiple scattering, anisotropic materials or arbitrary environment lighting.

## Windows/HIP next gate (not executed)
AMD HIP SDK 7.2 hardware matrix lists Radeon RX 9060 XT (gfx1200) as supported.
https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html
Windows exposes a subset of the Linux stack; runtime, math/primitive libraries
and Radeon GPU Profiler are available; certain Linux components and the native
CMake HIP language workflow are not.
https://rocm.docs.amd.com/projects/install-on-windows/en/develop/conceptual/component-support.html
AMD's HIP setup documentation requires the Visual Studio/MSVC toolchain/SDK as
well as HIP compiler and compatible AMD driver; verify installed SDK version
and actual device rather than guessing, especially on newer Visual Studio.
https://rocm.docs.amd.com/projects/HIP/en/docs-7.2.3/tutorial/saxpy.html
Official debugger example documents the gfx1200 target:
https://rocm.docs.amd.com/projects/install-on-windows/en/latest/how-to/debugger-windows.html

When PC tests are idle, first inspect whether a suitable HIP SDK, matching driver
and MSVC environment are already installed. Do not install or update driver
while other renderer tests/builds are running. From such a configured developer
prompt try (exact command untested here):
```
hipcc -O3 -std=c++17 --offload-arch=gfx1200 bake.cpp -o bake_hip.exe
bake_hip.exe
python png_lut.py
```
Kernel uses one thread per LUT texel, fixed 8-row launch batches, same sample
table. Each HIP invocation records actual adapter, device-only event interval
and total GPU backend wall clock incl. setup, transfer, sync and cleanup.
FP64 CPU checks are still run; validated HIP-produced pixels overwrite the
research output only when the CPU/GPU max error gate passes.
On real PC, run 5 or more times in alternating CPU-only/HIP builds with GPU
otherwise idle, compare same grid/sample count and include all costs. Measure
kernel and end-to-end separately; benchmark speed must not infer game frame
rate. Consider repeated larger offline batches only after the small test passes;
the corpus must include high-curvature/grazing cases with independent high
precision checks. Do not adopt GPU code or turn it into an engine dependency
based on these CPU tests.

Root independent CPU build reproduced all numerical metrics and byte-identical
CSV/PNG outputs from the worker; exact hashes and independent CPU timings in
results-root.txt. The HIP branch remains uncompiled and unexecuted, and
generated asset files are reproducible locally rather than checked in.
