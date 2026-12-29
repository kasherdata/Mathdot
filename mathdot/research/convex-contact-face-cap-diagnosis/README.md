# Verified large convex planar face contact loss (native diagnosis; separate from incidence optimization)

## Exact source parity and mechanism

Native cloud executable: official Godot4.8.stable, commit6b1d9928daae3867beddb1110a99468b4b09cf34. Official GitHub source at that exact commit and current Mathdot's mathdot-4.8 both return **identical Git blobs** for:
- [godot_shape_3d.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/modules/godot_physics_3d/godot_shape_3d.cpp#L894-L962), 10970ee4e9e574ed04f02214ddecb43866063322: first strict max vertex; face loop checks matching normal and vertex membership, then copies only the first MIN(p_max,face_size) ordered vertices (937–943). Native shape data stores hull vertices (1081–1085,1139–1149).
- [godot_collision_solver_3d_sat.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/modules/godot_physics_3d/godot_collision_solver_3d_sat.cpp#L704-L755), 878dfc463d1521b075c5a27241b0c8c8cd34b0f6: fixed max_supports=16 (719); get_supports both shapes and transform; face-face clip (285–368) uses only those passed points, fixed max_clip=32. Boolean collision-only path bypasses feature generation (710–716). Merely raising max_supports would be unsafe given also fixed clipping buffers. 
- Public source used to recover exact native hull face ordering independently: [convex_polygon_shape_3d.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/scene/resources/3d/convex_polygon_shape_3d.cpp#L59-L94), blob7c129343ff123b99ff0ba66cfc72cee7bc5b411c uses same original shape points and ConvexHullComputer as physics, serializes each ordered face as a triangle fan including its original first vertex. [shape_3d.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/scene/resources/3d/shape_3d.cpp#L103-L140), blob2ddb08c681703c2ea3e08822600c6b0b1a897b51 supplies debug filled face mesh; [collision_shape_3d.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/scene/3d/physics/collision_shape_3d.cpp#L274-L284), blob60f4266a69d9fd1ea9e821c4f1889d4c16f7af78 enables debug fill; [convex_hull.cpp](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/core/math/convex_hull.cpp#L2310-L2338), blob6beef3d1a8ef47b08e95c44892e6072a61017c05 transfers ordered face indices and reverses orientation except first vertex. 

Native check: every exposed filled debug mesh ordered vertex array is exactly equal to actual `PhysicsServer3D.shape_get_data(shape.get_rid())` hull vertex array; each top/bottom face fan reconstructs one contiguous ordered face of exactly expected n vertices. Physics does not expose direct support-face array to GDScript, so this is a source-backed reconstruction, not direct instrumentation of get_supports. Unique +/-z face normal in these upright prisms makes face identification unambiguous for the z axis, unlike arbitrary rotated hulls.

## Controlled native experiment

`godot --headless --path . --script native.gd > native.log 2>&1`
`python3 analyze.py native.log`

Two identical repeated cloud runs, canonical full record SHA256 f71086c8cb16f369087f9433a63199be2720e05c6669adff0f296388eaa09d40. `summary.json` exact reproducible output. No modified executable, desktop, source or physics settings besides explicit GodotPhysics3D backend in isolated generated project.

Each upright unit-radius convex prism has thickness .1 and n ring vertices from 4,8,12,15,16,17,18,24,32,48,64,96,128. Query same ring or original point-order permutation, 36 rotations around z, horizontal shift zero or .2 at varied direction, vertical shift ±.05 (overlap) or ±.15 (separate). Generated static bodies isolated by 5 units. Both native intersect_shape and collide_shape queried. Independent analytical overlap: actual full planar debug polygons have inradius ≥.70710678; horizontal shift≤.2, so lateral overlap deeply positive. Vertical interval overlap .05 for near queries, disjoint .05 for far. Potential SAT axes for upright right prisms are vertical or horizontal (crosses of vertical/horizontal edges). Minimal overlap direction is vertical, side overlap≥1.21. Native nonempty contact pairs independently confirm xy difference exactly zero, absolute z separation differs from .05 by at most7.45e−10. No resting/rigid-body simulation claim.

All **7,488** native pair tests: 3,744 geometric overlaps (intersect_shape true all), and 3,744 separations (false all, contacts empty all). Among overlaps, **760 missing contact sets**, 2,984 present. Counts per 288 overlaps:

| Ring vertices | No native contacts | Independent predicted no contacts |
|---:|---:|---:|
| 4,8,12,15,16,17,18,24 each | 0 | 0 |
| 32 | 20 | 20 |
| 48 | 108 | 108 |
| 64 | 158 | 158 |
| 96 | 226 | 226 |
| 128 | 248 | 248 |

Independent 2D SAT oracle transforms the *first 16* ordered debug face vertices from each actual facing full polygon, computes interval overlap on every edge normal, and predicts whether these truncated projected polygons intersect. Zero disagreement across all 3,744 near cases; zero ambiguous margin within1e−5, minimum positive overlap margin .00023216 and minimum negative separation gap .01448588. Exact rational check for first 8 negative examples verifies an actual separating axis on the already-transformed stored floating coordinates; full actual face polygons have large positive overlap (examples ~1.79–1.99). Source truncates an otherwise full convex polygon into a small contiguous arc plus its closing chord; two full disks overlap while these arcs can be disjoint. This quantitatively identifies the existing fixed first-16 truncation as the cause of the controlled ordinary thin-prism contact losses, not merely an extreme precision effect. No claim direct support array instrumentation or proof about all other collision shapes.

The prior separate ordered-incidence study found 3 missing contact sets in tall 64-ring cases with varied arbitrary rotations. They motivated this diagnosis; this controlled upright construction does **not** prove all three tall/oriented failures have the same mechanism. Keep that distinction. This also does not imply overlap booleans, body settling, collision response, or other physics engines are all broken.

## Correction direction (not implemented or approved)

Do not simply increase 16: face-face temporary clip arrays fixed32 (plus other feature routines have assumptions); may lead to overflow/assertions, arbitrary memory or excessive callbacks. Do not substitute an arbitrary uniformly spaced/resampled 16-gon: it is still an inner approximation and can miss positive overlap near curved boundaries. Preserve existing ≤16 fast path and preferably even existing nonempty contact results while treating missing-contact recovery separately first. A full-face alternative needs complete feature data only for selected large planar faces, checked counts and bounds, bounded/allocated scratch rather than huge stack, preserved contact count/reduction and callback orientation, and strict penetration check as in existing clip. Stress nonparallel faces, margin, edge/face and point/face interactions, invalid/degenerate, huge face count and allocation budgets. A practical conservative first correction may recover a small validated manifold only when old face-face path returns zero contacts, but native source implementation and independent disproof pending. No default changes here.
