# Optional local-coordinate convex mesh mass-property diagnostic (review)

Motivated by the independently authored [Bosun MathLab PR #2](https://github.com/kasherdata/Mathdot/pull/2), head c100acb1878ffc6ae40d976d148006ba91f78e2e, and [Mirtich 1996](https://doi.org/10.1080/10867651.1996.10487458). Original independent implementation; no brother witness code copied. For benign game asset authoring only, not real-world engineering or a native physics change.

Use an original **local-coordinate**, closed, oriented convex mesh (the same validated shell accepted by the existing offline convex tool); keep world translation/transform separate. The normalized AABB origin and interior mean condition the signed tetrahedral volume and first moment. Recenter a second integration at the computed centroid to avoid subtracting far-away second moments. With a normalized tetra of vertices 0,a,b,c and signed volume w, sum w(a+b+c)/4 for first moment, w[(a+b+c)(a+b+c)^T+aa^T+bb^T+cc^T]/20 for second moment. The central inertia tensor is trace(second) times identity minus second. Restore physical lengths/volume/inertia with scale, scale^3, scale^5, uniform density 1. Return split local reference plus local centroid offset, not a large retranslated centroid. Never reinterpret a mesh already distorted by quantization as the original.

Run from this tool directory:
```
python local_mass_properties.py original-local-mesh.json
python test_local_mass_properties.py
godot --headless --path mass-fixture --script box.gd
python local_mass_properties.py mass-fixture/box-local.json
```
Input JSON: vertices and mathematical outward triangles; no sites or fractions needed. The command prints one diagnostic JSON result and creates no mesh/overrides. Existing convex-domain restrictions and numeric checks apply; multiple/coincident shells, cavities or arbitrary nonconvex meshes are not supported. Actual rigid body physics may use different collision shapes/mass distribution; do not silently assign its inertia or alter engine/importer defaults.

Validation: 240 seeded rotated analytical boxes after actual local FP32 storage, across varying scales and aspect ratios. All pass: worst relative volume 2.714e-6, centroid distance divided by largest box dimension 8.543e-7, Frobenius relative inertia 2.544e-6. Independent analytic rotated box inertia and right tetrahedron control; 4 exactly representable translation controls up to 1e12; 8 expected refusals (open, flipped, duplicate, coincident shells, FP32 world geometry loss, nonconvex, physical tensor underflow and overflow). Independent reviewer found the subnormal principal-inertia counterexample before publication: physical tensor normal representability now required. 253 accepted/rejected checks. Actual official Godot 4.8 BoxMesh 1×2×3, welded exact equal seam positions and reversed Godot face winding in disposable native fixture (8 vertices, 12 triangles), unit-density volume 6 and diagonal inertia (6.5,5,2.5) within 1e-12. No representative user assets or actual engine physics/renderer tested. Review only; standalone opt-in diagnostic.
