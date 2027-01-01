# Primitive azimuth grid cache (research only)

**Disposition:** promising narrow source-review candidate for CPU primitive generation. No engine edits, no production default, no hardware/GPU test. A cache only helps when generating/rebuilding the primitive, not when drawing an already generated mesh. This is loop-invariant mathematics, not a new theorem or claimed RH consequence.

## Source and exact arithmetic contract

Pinned Mathdot source `scene/resources/3d/primitive_meshes.cpp` blob `5e3aedf01f57c30fd5cd91a3214910a3b3787f64`, matching both current mathdot-4.8 and native build edf98d6e890c844dd0e39c70e69ca526d1ce80a8. [CapsuleMesh::create_mesh_array (415–615)](https://github.com/kasherdata/Mathdot/blob/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/scene/resources/3d/primitive_meshes.cpp#L415-L615); [SphereMesh::create_mesh_array (1988–2094)](https://github.com/kasherdata/Mathdot/blob/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/scene/resources/3d/primitive_meshes.cpp#L1988-L2094). Each latitude loop (sphere) or three section loops (capsule) repeatedly computes the same azimuth. With fixed segment count m and float u = float(i); u /= m, evaluate the same double-angle sin/cos and store the same rounded float x,z; capsule uses negative sin. Explicit final seam stays u=1,x=+0,z=1. The tuple depends on i and m, not j, radius, height, ring count, UV2 or hemisphere. Preserve all source expressions using these values.

An ordinary rotation recurrence is NOT equivalent: independent `recurrence.py` yields 5,743/5,786 differing F32 coordinate pairs, max component 6.8426e−5 over m=4–4096, even with explicit final seam restored. No recurrence, symmetry substitution, fast trig, normalization shortcut, altered zero signs, or approximate mesh.

## Native source controls and isolated C++

Official Godot 4.8 stable 6b1d9928d and actual Mathdot edf98d6e8 cloud binaries each generated 144 meshes, 449,120 vertices. Radial segments 4,7,8,11,16,32,64,127,128; rings 1,2,5,8,16,33,64,127; sphere, hemisphere, capsule; varying actual radius/height; UV2 enabled/disabled. Full native array dumps including normal/tangent buffers and exact actual radius/height/padding byte-identical (SHA256 d19ddf61b1aac4307e8154873c80bacdeb55cccd8f328cedc0781fbc3390f5aa). Native AABB recomputed from returned vertices using the same expansion API: zero differences. This is actual baseline native generation, not a patched native binary.

`extract.py` extracts the exact existing function bodies from the pinned source, substituting standard vectors and a minimal Vector3 normalization transcription; mode 0 existing source arithmetic; mode 1 local tuple cache; mode 2 invalid constant angles (memory/loop lower-bound control only, NOT a candidate). `probe.cpp` checks every array element bitwise. Raw C++ candidate vs identically compiled source: zero differences for vertices, normals, tangents, UV, UV2, indices in each compiler mode. Native readback vs no-FMA raw source: zero vertex/UV/UV2/index differences. Native normals and tangents are packed/unpacked (see [RenderingServer octahedral encoding](https://github.com/kasherdata/Mathdot/blob/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/servers/rendering/rendering_server.cpp#L621-L645), [decode](https://github.com/kasherdata/Mathdot/blob/edf98d6e890c844dd0e39c70e69ca526d1ce80a8/servers/rendering/rendering_server.cpp#L1512-L1529)); raw comparison has 446,516 normal-vector differences and 1,055,120 tangent-component differences; max normal component difference 1.12921e−4. These are not candidate errors. FMA build raw vs native also differs in 25,524 vertex vectors, 23,216 UV vectors and 5,689 UV2 vectors: candidate parity is to its own compiled source, not cross-compiler bit parity. Native matching compiled candidate remains to be verified.

Benchmark GCC 14.2.0, -O3 -fno-math-errno and either -ffp-contract=off or -march=native -ffp-contract=fast; 6 alternating runs per group, 24 repeats per case, includes vector allocation and complete attribute/index generation and per-build cache setup, excludes Godot LocalVector/Variant/RenderingServer packing and uploads. Timings medians milliseconds, no-FMA source/cache/invalid trig-zero; FMA source/cache/invalid trig-zero.

| Workload | no-FMA source/cache/control | FMA source/cache/control |
|---|---:|---:|
| m≤16, 1920 builds, 1.376M vertices | 47.99/18.21/19.14 | 42.45/19.07/18.55 |
| 32≤m≤64 | 165.60/80.28/78.86 |138.43/76.85/76.80|
| m≥127 |385.23/243.15/220.81|465.07/235.00/227.26|
| m=64,rings≥16 |105.05/65.46/64.88|100.70/63.48/62.06|

Observed isolated array generation 1.58–2.64× (no-FMA), 1.59–2.23× (FMA), noisy shared CPU, not whole engine FPS or even complete primitive update. Native baseline fixture wall time includes validation, array readback and disk output and is not comparable with candidate timing. Raw trig count per sphere m*(rings+2) pairs→m, capsule 3*m*(rings+2)→m (latitude trig unchanged). Temporary storage 12 bytes*(m+1) plus container metadata, compared with >48 bytes/vertex emitted plus indices. Tiny meshes and allocation pressure need native profiling before adopting.

## Optional source-review sketch (not patch)

Use an ordinary local struct `struct Azimuth { float u, x, z; };` and LocalVector of m+1 entries, reserve once and fill using exactly each existing source expression in the same precision (negative sin for capsule). In each row/section, load all three values by i. Keep original final seam branch in fill. Never alter latitude trigonometry, UV or normals. Do not cache across re-generation, resources, threads or builds. Explicitly reject unsupported/invalid m and preserve source/error behavior for static direct call invalid parameters; no change to public setter clamping or overflow policies. AABB/flip-face and render packing naturally unchanged if generated arrays identical. Rebuild actual native same toolchain, compare raw and packed outputs plus mutation, uncommon settings and both precision builds. Profile native complete mesh array generation and allocation; no engine-wide speed claim. No separate global trig table; no approximation.

## Reproduce

Run from this directory, copying the pinned engine source checkout path. Source is MIT; extracted bodies are read from the original source at runtime, not stored as a modified engine file here.
```
godot --headless --path . --script run.gd -- official.bin
python extract.py /path/to/Mathdot/scene/resources/3d/primitive_meshes.cpp
g++ -std=c++20 -O3 -fno-math-errno -ffp-contract=off probe.cpp -o probe
./probe official.bin
g++ -std=c++20 -O3 -march=native -fno-math-errno -ffp-contract=fast probe.cpp -o probe_fma
./probe_fma official.bin
python recurrence.py
```
Native result buffers regenerated by fixture rather than uploaded. Logs retained. Initial GDScript boolean format defect corrected before valid run; no math thresholds changed.
