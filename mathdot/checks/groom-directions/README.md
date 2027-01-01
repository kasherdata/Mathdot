# Sparse tangent grooming from strokes (brief 132)

This review creates an optional offline tool, not a runtime rendering change. `MathdotGroom.solve(vertices, triangle_indices, stroke_vertices, stroke_vectors)` returns a Dictionary with `ok` and either `error` or a PackedVector3Array `directions` and diagnostics. Directions can drive an artist's own fur strands, anisotropy, grass or brush material. No mesh, skeleton or shader is altered by the call.

The input must be a connected, closed indexed triangular surface with consistent winding and nondegenerate vertex fans. Unwelded import seams, boundaries, disconnected components, duplicate strokes and invalid projections return an error; weld/remesh explicitly upstream if appropriate. Self-intersections are not checked. Hard stroke constraints fix tangent directions at selected vertices. The tangent frame uses area-weighted normals and a projected edge, and the abstract connection scales angular fan coordinates to a complete turn. For an edge i→j the transport phase is the reverse edge angle plus pi minus the forward edge angle. Its transported quadratic energy uses cotangent weights; nonpositive weights are floored to 1e-8 (count reported), ensuring a positive restricted system even when triangulation is not intrinsic Delaunay. A matrix-free diagonally preconditioned conjugate-gradient solver solves the two-component system, then normalizes directions. This is a linear energy minimizer before normalization, not a claim of optimal normalized nonlinear energy. Zero vectors and ambiguous faces are reported rather than inventing a direction. The face index sum should equal Euler characteristic if no faces are ambiguous, but is not a guarantee of a pleasing fur pattern.

The mathematical basis is Knöppel, Crane, Pinkall and Schröder, *Globally Optimal Direction Fields*, ACM TOG (2013), [DOI](https://doi.org/10.1145/2461912.2462005); the [authors' project](https://www.cs.cmu.edu/~kmcrane/Projects/GloballyOptimalDirectionFields/) explains transported quadratic energy and Dirichlet constraints. The code was independently written.

## Reproduction

```sh
godot --headless --test --test-case='*Mathdot*Groom*'
python3 mathdot/checks/groom-directions/check.py bin/godot.linuxbsd.editor.x86_64
```

The Python harness independently assembles and directly solves the sparse complex system using SciPy, compares actual GDScript class results to that reference and to nearby-stroke blending, and checks tangency, unit norm and topology on spheres, an animal-like surrogate and torus. Official Godot 4.8 correctly lacks the opt-in API (exit 2). The actual engine and direct solve matched on all six examples, with maximum angular difference 0.00004 degrees and tangent/unit errors below 2.3e-7. Stroke projections match the input constraints. Every tested closed sphere-like mesh had index 2, and the torus index 0; no zero vertices or ambiguous faces.

| Scene | Vertices | Blend energy | Groom energy |
| --- | ---: | ---: | ---: |
| Sphere | 162 | 31.38 | 30.18 |
| Sphere | 642 | 42.18 | 39.79 |
| Sphere | 2562 | 54.08 | 48.46 |
| Animal surrogate, 6 strokes | 2562 | 164.92 | 109.09 |
| Animal surrogate, 20 strokes | 2562 | 172.14 | 122.53 |
| Torus | 1152 | 123.70 | 60.37 |

The offline unoptimized engine solve took 166–209 ms on the two 2,562-vertex animal examples. The animal had 279 clamped cotangent edges and torus 636. Selecting the smallest indexed neighbor as the local reference avoids dependence on triangle ordering; shuffling the torus triangles changed vector values by at most 1.31e-6. Seven invalid input cases (boundary, duplicate stroke, bad index, degenerate face, duplicate face, disconnected mesh, zero guide) returned errors through the script API. Vertex renumbering invariance is not claimed; angle-scaled and extrinsically projected reference frames are approximate.

Native build passed with SCons `platform=linuxbsd target=editor tests=yes optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=no opengl3=no -j4`, then an incremental rebuild. Focused native test 1/1, 1,291 assertions. Broad native suite 1,607/1,607 selected cases, 1,564,955 assertions; excluded six UDS cases unavailable in this environment and three built-in skips. Physical render/real production groom review is not claimed.

## Other round 16 work

- 130 (max-plus pipeline critical cycle): valid steady scheduling model, but needs real engine dependency and wait traces, including throughput variation and resource serialization. No profiler inference is added from invented times alone.
- 131 (multi-sun low-rank bounced light): the archive has shader experiments and small grayscale synthetic scene results. A general lightmapper integration requires multiple real bakes, varied materials and sun positions, actual level holdout comparison and graphics parity. No automatic lightmapper change.
- 132 is the testable missing mesh primitive; existing MathdotSurface provides heat-distance scalar fields, not connection-transported vector fields.
