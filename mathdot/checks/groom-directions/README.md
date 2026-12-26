# Sparse tangent grooming from strokes (brief 132)

This review creates an optional offline tool, not a runtime rendering change. `MathdotGroom.solve(vertices, triangle_indices, stroke_vertices, stroke_vectors)` returns a Dictionary with `ok` and either `error` or a PackedVector3Array `directions` and diagnostics. Directions can drive an artist's own fur strands, anisotropy, grass or brush material. No mesh, skeleton or shader is altered by the call.

The input must be a connected, closed indexed triangular surface with consistent winding and nondegenerate vertex fans. Unwelded import seams, boundaries, disconnected components, duplicate strokes and invalid projections return an error; weld/remesh explicitly upstream if appropriate. Self-intersections are not checked. Hard stroke constraints fix tangent directions at selected vertices. The tangent frame uses area-weighted normals and a projected edge, and the abstract connection scales angular fan coordinates to a complete turn. For an edge i→j the transport phase is the reverse edge angle plus pi minus the forward edge angle. Its transported quadratic energy uses cotangent weights; nonpositive weights are floored to 1e-8 (count reported), ensuring a positive restricted system even when triangulation is not intrinsic Delaunay. A matrix-free diagonally preconditioned conjugate-gradient solver solves the two-component system, then normalizes directions. This is a linear energy minimizer before normalization, not a claim of optimal normalized nonlinear energy. Zero vectors and ambiguous faces are reported rather than inventing a direction. The face index sum should equal Euler characteristic if no faces are ambiguous, but is not a guarantee of a pleasing fur pattern.

The mathematical basis is Knöppel, Crane, Pinkall and Schröder, *Globally Optimal Direction Fields*, ACM TOG (2013), [DOI](https://doi.org/10.1145/2461912.2462005); the [authors' project](https://www.cs.cmu.edu/~kmcrane/Projects/GloballyOptimalDirectionFields/) explains transported quadratic energy and Dirichlet constraints. The code was independently written.

## Reproduction

```sh
godot --headless --test --test-case='*Mathdot*Groom*'
python3 mathdot/checks/groom-directions/check.py bin/godot.linuxbsd.editor.x86_64
```

The Python harness independently assembles and directly solves the sparse complex system using SciPy, compares actual GDScript class results to that reference and to nearby-stroke blending, and checks tangency, unit norm and topology on spheres, an animal-like surrogate and torus. Official Godot 4.8 correctly lacks the opt-in API (exit 2). Preliminary direct SciPy comparisons, before actual engine tests, show lower transported normalized energy in the six synthetic examples; native engine results are pending. Physical render/real production groom review is not claimed.

## Other round 16 work

- 130 (max-plus pipeline critical cycle): valid steady scheduling model, but needs real engine dependency and wait traces, including throughput variation and resource serialization. No profiler inference is added from invented times alone.
- 131 (multi-sun low-rank bounced light): the archive has shader experiments and small grayscale synthetic scene results. A general lightmapper integration requires multiple real bakes, varied materials and sun positions, actual level holdout comparison and graphics parity. No automatic lightmapper change.
- 132 is the testable missing mesh primitive; existing MathdotSurface provides heat-distance scalar fields, not connection-transported vector fields.
