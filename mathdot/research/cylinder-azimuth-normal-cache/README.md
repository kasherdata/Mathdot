# Cylinder mesh azimuth and side-normal reuse (review only)

Base source commit 2d19cc1ad9dba91e749861890afaf864251eeff7, exact primitive_meshes.cpp Git blob 5e3aedf01f57c30fd5cd91a3214910a3b3787f64. [CylinderMesh::create_mesh_array L1075–1279](https://github.com/kasherdata/Mathdot/blob/2d19cc1ad9dba91e749861890afaf864251eeff7/scene/resources/3d/primitive_meshes.cpp#L1075-L1279). This is a distinct extension of the previous capsule/sphere azimuth cache, not an engine patch. No user computer, engine defaults, GPU, public API or shared ledger changed.

**Math:** Each side row varies radius, y and UV along height, but azimuth (x,z) only depends on radial index. The cap loops evaluate the same azimuth using identical source float index conversion, division, double-precision TAU angle, sin/cos and explicit final seam. The side normal is normalized (x, (bottom_radius-top_radius)/height, z), independent of row. Cache the same rounded float x,z once per column and optionally the same normalized Vector3 once per column. Do not change arithmetic order or use rotational recurrence. Nonfinite side slope or radial_segments<4 use original path to preserve exceptional behavior; no persistent resource cache or concurrent mutation claim. Original height/radius setters permit unusual values; do not change those semantics. Cache only within one call, preserving seams/caps/UV/UV2/winding/indices. Trig pair invocations for a cylinder with m radial segments, r rings and c nonempty caps fall from m*(r+2+c) to m. Normalization invocations fall from (m+1)*(r+2) to m+1. The prototype uses 24 bytes per cached angle including unused u and normal slots; a narrower angle-only production variant could omit both, but not measured here.

## Reproduction
Run using the exact pinned source at the path below, Godot 4.8 official stable or matching current Mathdot build. Tested official 4.8 stable 6b1d9928d on the Dot cloud, GCC 14.2.0, float real_t. Extractor verifies Git blob hash before extracting actual function body and makes only standard-vector substitution and local candidate insertion; minimal Vector2/Vector3 types transcribe the relevant normalization from core/math/vector3.h. Original MIT engine source not redistributed in this research folder.
```
python3 extract.py /path/to/Mathdot/scene/resources/3d/primitive_meshes.cpp
godot --headless --path . --script run.gd -- official.bin
g++ -std=c++20 -O3 -fno-math-errno -ffp-contract=off probe.cpp -o probe
g++ -std=c++20 -O3 -march=native -fno-math-errno -ffp-contract=fast probe.cpp -o probe_fma
./probe official.bin
./probe_fma official.bin
```
Actual native 144 CylinderMesh geometries, 126,270 vertices, zero mismatching AABBs. Official binary dump SHA256 8732be7443d68a56e51b32e53c06281b12623fcb715c6d4d82f12c2872d9b6f1. Vary radial segments4–128, ring count0–64, top/bottom radii including zero, caps, UV2 and heights. Raw no-FMA source transcription vs native readback: zero vertex, UV, UV2 and index differences; packed normals/tangents differ 126,270 vectors and285,480 tangent components, max normal component error0.000104636, consistent with native octahedral packing (prior sphere/capsule evidence). FMA raw vs official native had5,960 vertex and1,458 UV2 differences in addition to packed normal/tangent differences; do not use cross-toolchain native bit parity as a candidate verdict.

Against identically compiled exact source, both candidates had **zero bit mismatches across all six arrays in both compiler modes** in 208 cases and129,829 vertices, including64 extra adversarial source-only cases: zero/subnormal/negative/NaN heights, zero/negative/max finite/infinite top or bottom radii. Source-only nonfinite fallback outputs are compared for parity, not claimed desirable geometry. No native patched binary, double-precision engine or matched full current Mathdot compile available.

## Timing (complete isolated array generation, not engine FPS)
5 alternating runs per group,16 repeats per case. Includes generation and vector reserve/allocation, excludes Godot LocalVector conversion and RenderingServer packing/upload. Shared cloud CPU noisy; only medians, ranges and logs, no isolated nanosecond claim. Group0 m≤16, group1 32–64, group2 m≥127, group3 r=0, group4 r≥16. Mode0 source,1 cache angles,2 cache angles+normal.

Second run medians ms:
| workload | no-FMA source/angle/full | FMA source/angle/full |
|---|---:|---:|
| small m |11.54 /3.98 /3.52|9.06 /4.10 /2.21|
| medium m |15.74 /5.54 /4.68|15.03 /6.70 /6.61|
| large m |76.57 /24.92 /33.71|50.93 /19.82 /22.15|
| zero extra rings |1.54 /1.08 /0.95|1.50 /0.49 /0.54|
| many rings |62.90 /25.10 /22.09|49.15 /20.96 /21.71|

Approximately 1.42–4.09× median source→candidate ratio in second batch, not stable universal benefit. Full-cache does not invariably beat angle-only; larger cache footprint and compiler variation matter. First batch (three radial groups) varied substantially but had same exact parity, see logs. Tiny-case absolute timings low and noisy; full native small real workloads and memory need checking. A matched full current engine compile, packed attributes parity, error/warning behavior, both precision builds and actual full mesh construction profiles remain required before integration. Reusing existing generated meshes when possible remains stronger than any generation optimization. This cannot accelerate drawing static existing meshes.

Disposition: **review only**. Broad source overlap with previous primitive azimuth research; coordinator should unify implementation only after matched native review. No publication of engine patch or automatic default.