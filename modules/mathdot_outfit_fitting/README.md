# MathdotOutfitFitting — Stage 1, explicit rest-space correspondence
**Not the complete outfit-fitting work order.** This isolated native authoring module transfers compatible garments between known body meshes. It does not yet automatically register arbitrary bodies, arrange garment layers, hide covered body triangles, repair penetration in poses, generate LODs, or prove no skin shows from any camera. It does not modify runtime cloth or shared engine/renderer files.

## Public API
`MathdotOutfitFitting.new().fit(source_body, target_body, garment, recipe)` takes indexed 3D triangle ArrayMeshes in the same rest-space coordinate frame. Source/target body must be one mesh surface, equal ordered index topology and vertex count, and have the same ordered semantic face regions. Target body has normalized four/eight weights. A successful return contains `ok: true`, an ordinary new `mesh: ArrayMesh`, vertex count, rigid vertex count and maximum discarded influence mass. Failure returns `ok: false` and `reason`, with no output mesh. No input resource is modified. Use ResourceSaver in the editor or tool script to save an ordinary mesh and supply a matching Skin.

Recipe keys:
- `source_face_regions`, `target_face_regions`: PackedInt32Array, one ID per body face, equal.
- `surface_maps`: Array of dictionaries, one per garment surface. Each contains equal-length per-vertex `face` PackedInt32Array, `bary` PackedVector3Array with nonnegative entries and sum within 1e-6 of one, `offset` PackedFloat32Array outward physical metres 0–.75, `region` PackedInt32Array, and `rigid_group` PackedInt32Array (-1 flexible).
- `rigid_groups`: Array of dictionaries containing face:int, bary:Vector3, offset:number canonical binary32, region:int, body_bind:int in target input Skin bind namespace. Every group member repeats the exact same anchor, within specified radius. Groups must comprise separate rigid triangles, no mixed faces.
- `target_bind_map`: PackedInt32Array mapping each target input Skin bind slot to unique destination slot (not necessarily the Skeleton3D bone index). `destination_bind_count` integer required 1–65536. Caller must supply matching Skin. `max_influences` 4 default or 8, `max_dropped_mass` .02 default (0–.1), `source_match_tolerance` .0001 m default (1e-7–.001), `max_rigid_radius` .5 m default (positive≤2).

Flexible v'=Σ b_i q_i+h n_target, preserving explicitly authored physical offset rather than scaling it with the body. Source anchor is checked first. Rigid group uses proper orthonormal rest frame transform R=E_target E_source^T and one weight 1.0 to mapped bone so no scale is introduced at fit time. This is *not* rigid simulation under animated scale/shear. Interpolated target weights deterministic, normalized, with explicit discarded-mass refusal. Exact source duplicate positions close only when output positions (≤10µm) and sorted weight values (≤1e-6) agree, then snap exactly; no near-coincident guarantee. Original index, UV1/UV2, color, custom attribute arrays/format, surface material references and names retained. Normals recomputed area-weighted, authored identical normal cohorts smooth exact duplicated seams; tangent charts orthogonalized, not full MikkTSpace equivalence. Refuse unsupported blend shapes, LODs, invalid/degenerate used anchors or triangles, topology/region mismatch, normal hemisphere inversions, UV degeneracy and unsupported mixed rigid/flexible faces. Limits 250k garment/body vertices, 500k triangles, 128 garment surfaces, 250k rigid groups, ±1000m coordinate bound. Synchronous authoring, no automatic nearest-face correspondence or scene edits.

## Reproducible controls
Original opaque octagonal mannequin, tunic shell, individual rigid badge and buckle; 3 width ×3 height ×4/8 output weights =18 fixtures. Actual native Godot ArrayMesh decoded source/target values independent oracle. Existing shape keys and ordinary planar nearest-surface correspondence can match the clean controls; no claim this is better than a good authored shape key or Blender data transfer. Blender comparison not run. General collision-free animated garment fit needs subsequent stages.

From this folder:
```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic tests/test_core.cpp -o /tmp/outfit-core && /tmp/outfit-core
# Official stock Godot reference only (never passes as linked Mathdot):
godot --headless --path demo --script res://test_stage1.gd -- --reference-only
godot --headless --path demo --script res://export_reference.gd -- /tmp/outfit-reference.txt
g++ -std=c++17 -O2 -Wall -Wextra -Werror tests/replay_reference.cpp -o /tmp/outfit-replay && /tmp/outfit-replay /tmp/outfit-reference.txt
# Actual linked Mathdot native class; absent class fails.
"$DOTS_ENGINE" --headless --path demo --script res://test_stage1.gd
# Actual renderer only; requires real Forward+ window and absolute artifact path.
DOTS_ARTIFACT_DIR=/tmp/outfit-pictures xvfb-run -a -s "-screen 0 960x540x24" "$DOTS_ENGINE" --path demo --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 --script res://capture_stage1.gd
```
Capture script: 14m forward/oblique groups, matched 2m unmodified source garment and fitted wide torso, then small explicit skeleton translation; checks actual renderer skinned mesh 26 vertices against independently weighted translations. Fitted meshes from native module only. No simulated screenshot. Constructed head/limbs are visual context, not part of this geometry or rig validation. This fixture does not establish realistic garment quality or collision-free arbitrary poses.

## Evidence as of Jan 1, 2027
Exact main source base 8ff47ab6e6358da5a3da8557138cfb5acf40a8bb. SCons compiled both new C++ translation units and linked native module static archive successfully (logs included), not complete linked engine. Standalone core 27,663 checks, zero failures, 600 seeded scaled/rotated targets; independently replayed. Official Godot 4.8 stock reference 1,133 checks zero failures; exact decoded reference export and C++ replay 2,970 checks/18 cases zero failures, maximum position discrepancy 7.31309e-8m, weight 1.19677e-8, rigid distance max 4.16334e-17m; independently repeated. Native linked executable/test and actual Forward+ pictures remain pending in hosted workflow. No Windows/GPU timings, no arbitrary garment quality claim. Stage2 layers, coverage and collision work withheld until these checks and actual pictures are reviewed.
