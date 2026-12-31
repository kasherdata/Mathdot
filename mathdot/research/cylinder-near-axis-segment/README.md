# Actual near-axis finite-cylinder ray intersection errors — research only

**HOLD production**. Native baseline issue reproduced on ordinary 10-unit and long 4,000-unit rays against radius1 height2 cylinder, and actual capsule ray caller. No engine/game/default edits, no user PC or GPU. A narrow widened finite-cylinder calculation can fix a clearly scoped wrong-assumption branch while preserving ordinary and exact-axis paths. Strong ordinary stable quadratic performs identically to the more geometric chart in current test, so prefer the simple robust comparator unless matched native evidence says otherwise.

## Source

Native Mathdot custom build edf98d6e890c844dd0e39c70e69ca526d1ce80a8, 2026-12-28 04:48 UTC. Exact relevant old/current mathdot-4.8 Git blob parity: core/math/geometry_3d.h edeb9db24c5903d8da931b2e91a4cf6370910484, core/core_bind.cpp b4223bbd522f23ad960725441910065c6db72ecd, modules/godot_physics_3d/godot_shape_3d.cpp 10970ee4e9e574ed04f02214ddecb43866063322, modules/godot_physics_3d/godot_space_3d.cpp bfc053355944fba3b9d4d88c2b4f3de6fb3ec5c6. Not a fresh matched whole engine.

geometry_3d.h 174–282: segment length<CMP_EPSILON returns false; form normalized segment direction and cross cylinder axis; if cross length<CMP_EPSILON (~1e−5), choose arbitrary fixed side axis. Otherwise normalize cross. Compute constant dist=axis_dir·p_from; reject dist>=radius or w²=radius²−dist²<CMP_EPSILON (deliberate near-tangent/numerical cutoff); use 2D rectangle clip in side_dir×axial plane. This is correct for an exactly axial displacement or truly perpendicular radial side axis, but near-axis nonzero transverse displacement **does not have constant coordinate on arbitrary fixed side axis**. Actual position at returned contact can be outside cylinder or real intersection rejected depending on endpoint order. Public default Z-axis helper exposed core_bind.cpp1261; GodotCylinderShape3D::intersect_segment geometry helper Y-axis at godot_shape_3d.cpp735; GodotCapsuleShape3D::intersect_segment :556 tests height−2radius cylinder plus separate end spheres. Direct ray query godot_space_3d.cpp110–197 handles inside starts independently: default ignore shape, hit_from_inside accepts start with zero normal. Other sphere precision/inside behavior is not changed here.

## Native observations

native.gd uses actual Geometry3D plus real GodotPhysics3D intersect_ray against isolated static CylinderShape3D radius1 height2, axes permuted Z→Y. The diagonal transverse examples stay within AABB component ranges for broadphase, so these are actual narrow-phase ray results, not only utility math.

| Default Z-axis query a→b | Exact finite-cylinder event | Native direct and real ray |
|---|---|---|
| (.795,.6,−2000)→(.815,.6,2000) | outside radial throughout axial slab | false cap hit x=.804995 at z=−1 |
| (.805,.6,−2000)→(.785,.6,2000) | cap entry x≈.795005 at z=−1 | false miss |
| Reversing each above | hit truth unchanged, nearest entry changes direction | first now misses correctly, second now hits correctly |
| (.79999,.6,−5)→(.80003,.6,5) | outside radial throughout slab | false cap hit x=.800006 |
| (.80002,.6,−5)→(.79994,.6,5) | true cap entry x≈.799988 | false miss |
| (.80002,.6,−5)→(.79998,.6,5) | true lateral entry near z=0 | false miss |

Exact represented input bytes in log, distinction nearest entry vs reversal. Ordinary cap/lateral controls, exact parallel within/outside, above-angle branch controls correct. Exact tangent rejected, zero length rejected, inside direct returns start while actual ray ignores shape default. Separate actual CapsuleShape3D radius1 height4 false outside hits on the long and 10-unit ray at y=−1, where radial distance>radius; other sphere checks mask several cylinder false negatives, and capsule sphere arithmetic is separate. No assertion every capsule false case follows this single mechanism.

## Mathematical candidate and strong comparator

Work only in original branch selected by legacy cross length<CMP_EPSILON, a **nonzero** transverse displacement, finite represented binary32 endpoints within abs coordinate 1e6 and radius/height within [.01,1000]. Keep default exact parallel, ordinary branch, original deliberate length cutoff, exact ray inside-start handling and capsule sphere paths untouched. Unsupported precision/coordinate range explicit HOLD. For finite positive height, transverse a=(x0,y0), delta=(dx,dy), speed s=hypot(dx,dy)>0, unit transverse direction e=delta/s, perpendicular e_perp, let u0=e·a and v=e_perp·a. The latter is now exactly constant on the line. Cylinder radial condition reduces to |u0+s t|≤w, w²=R²−v². Preserve existing intended chord-width cutoff w²<CMP_EPSILON, do not relax tangent policy. Axial interval |z0+dz t|≤H/2. Intersect exact parameter intervals with [0,1] and choose earliest entry. Use radial-first strict feature tie ordering only if numerically unambiguous; explicit tie/endpoint refusal in this exploratory version. Stable near-root subtraction rationalized with C=x0²+y0²−R²:
if u0≥0, radial t interval [(-w−u0)/s, −C/(s(w+u0))]; else [C/(s(w−u0)),(w−u0)/s].
Widen from original represented endpoints, not already rounded rel; use F64 hypot. Returned point is reconstructed in widened arithmetic, cast F32 once, and normal from same source radial or cap feature. Preserve exact cap/side geometry where supported; no blanket guard proof.

Strong comparator directly solves A t²+2B t+C≤0 with A=dx²+dy², B=x0 dx+y0 dy, C as above. Stable discriminant D=R² A−(x0 dy−y0 dx)², w²=D/A, retain chord-width cutoff, root pair q/A,C/q with q=−B−copysign(sqrt(D),B). Same clipping axial and [0,1]. This is the preferred practical route if independently reviewed; neither a new theorem nor a reason to replace old ordinary paths. Explicit numerical refusal margin in witness on chord cutoff and t interval/feature ties is empirical, not a proven outward rounding certification. Future source candidate needs strict certified threshold/feature and near-boundary policy, independent matched native regression and ordinary parity, compiler controls and timings. Do not auto-merge.

## Reproducible numerical witness

witness.py compares source-like F32 legacy operation order, strong F64 quadratic and F64 chart against independent exact Fraction oracle for represented endpoints. Oracle clips exact axial interval and evaluates exact convex radial quadratic minimum on it with intended chord policy. Random sample fixed RNG12840: 31,000 cases × directions=62,000, cycled all 3 cylinder axes, ordinary/exact parallel/near/threshold/small-chord/inside families. 29,934 routes untouched by construction; all 16,000 ordinary and 8,000 exact parallel included. 32,066 near-axis nonzero eligible, 17,220 expected hits,14,846 misses. Old 1,803 false negative and 1,458 false positive vs exact intended classification (includes intended chord policy, not pure physical intersection for tangent cutoff). F64 chart and strong stable F64 quadratic **zero** classification mismatches, no random refusals within this sample. Both returned identical numeric F32 point coordinates and feature type on compared hits, same normal reconstruction, no signed-zero bit claim. Maximum normalized returned surface residual3.047e−9, normal unit-length residual5.623e−8. No throughput measurement; standalone Python is not actual native code.

Eight independent explicit controls: exact cap/side tie and exact endpoint entry true but candidate uncertain/refuses (legacy false on these) rather than claiming changed behavior for ambiguous source features. Exact radial tangent false, candidate false. Both short cap and side misses corrected, false cap hit rejected. Represented w² just below legacy cutoff (9.894346558e−6) remains false, w² just above (1.013276394e−5) true. Strict cutoff remains intentional. Actual native old tests only, candidate never compiled into engine.

```
godot --headless --path . --script native.gd
python witness.py
```
Actual recorded native.log and results.txt. Future acceptance: independent widened arithmetic review, explicit guards/tie/inside policy, test actual CylinderShape3D and CapsuleShape3D callers including start-inside, reversed ray, intended tiny-cylinder cutoff, all axes/transform scales, actual returned surface and normals, near-threshold branch continuity, exact old ordinary/parallel parity, matched unmodified-vs-candidate native and real timing. No source patch in this branch.
