# Stage 1 contact and motion QA / Stage 2 algebra preflight

This evidence extends the exact native baseline, not a new native result.
Actual source neutral numerical reference, no game assets. See
`STAGE1_REFERENCE_REFINEMENT.md` and prior baseline result for source IDs.

## Reference geometry pictures

![Actual FEM nodal surface snapshots, CPU geometry visualization, not Godot rendering](reference-geometry-sheet.png)

![Two fixed-bulk static FEM material cases, recomputed exact results](modulus-sensitivity/reference-modulus-geometry.png)

The numerical offline display uses actual saved tetrahedral boundary triangles,
neutral barrel, same local orthographic camera. Mirrored equal pairs only for
symmetric compression; duplicated independent single-specimen geometry for
other cases. Lighting not matched to native. No actual engine image gain claimed.
The large low-shear result reaches 2.20x length at fixed bulk but is very thin
and flattened. Visual shape is **not** accepted based on length alone.
Recomputed n4 G700 and G175 fixed K35000 reproduce exact previous metrics.

## Main reference spatial refinements

Common 240Hz n3→n4 centroid vector RMS, maximum in mm: lean75 .27766/.81143,
facing_down .30640/.83606, inversion .49044/.64880, backward .25566/.84064,
front .08988/.17779. Additional n4 back/front max volume error .24881%/.70816%,
zero optimizer failures and zero final possible nonadjacent boundary contacts.
Main six baseline scenes are measured; mirror-pair static/critical damping
sensitivity independent but general paired motion and supporting contact still
limited. The plain reference is not a calibrated visual judge for every case.

## True cylinder static support

Separate finite-cylinder shape (not capsule proxy). For each time-independent
load, full linear tetrahedron penetration diagnostic checks the solid cylinder
shrunk by 1e-5R in both radius and axial half length; if a tet contains any
point deeper than that signed-distance threshold, it intersects the shrunk
interior. A clipped-slab projected convex polygon gives a material witness;
near numerical boundary recorded unresolved. Ordinary SLSQP contact constraints
use original cylinder SDF. Numerical tolerance only, no exact interval/CCD
certificate. Full-load n2/n3 success: ratio .99667965/.99787242, min J
.85974685/.86992937, sampled gap -0.0001747/-0.0002357mm, zero unresolved
shrunk boundaries or violating tets in all accepted load samples. Compare
capsule working-set result centroid shifts differ .0000283/.00454mm;
volume difference -8.74e-8/-2.23e-6. Distinct geometry but nearly same here;
not general shape equivalence. n4 capsule active-set pending.

## Transient support: negative results preserved

Ordinary fixed-holder BDF2 with SLSQP and all-tet witness refinement, n2
finite cylinder at60Hz. Initial version stops at39/300 frames (t=.667s),
iteration limit; dedup/retry revision stops55/300 (t=.9333s), despite no
violating final tetrahedra and min sample gap -6.51e-11m. Both unresolved.
Separate explicit numeric KKT check in v3 uses stationarity<=1e-6, primal gap
>=-1e-8R, minimum multiplier>=-1e-9, complementarity<=1e-8, and zero
all-tet violating/uncertain; these are numerical equilibrium checks, no
change to physical acceptance. Endpoint still pending as this note written.
Dynamic support not certified; no claimed pass.

## Stage 2 algebra preflight

`STAGE2_TANGENT_HOLD_PLAN.md`, `tangent_hold_algebra.py/.json`: 12000
fixed-frame matrix comparisons max relative3.48e-15; normal component
1.70e-15; 10000 no-force energy steps, no increase. Intrinsic fixed cylinder
chart QA10000, normalized FD1.10e-8, radius change2.22e-16m, travel cap
excess8.33e-17m. Planar 65mm shift on .32m radius yields6.535mm normal
separation; true support manifold matters. Exact native scalar path must
remain when glide=0, no native implementation or stage2 repair yet.
