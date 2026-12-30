# Dynamic mesh face-cache invalidation (actual native geometry and fresh collision)

Research only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Actual headless official Godot 4.8.stable.official.6b1d9928d native Mesh, fresh ConcavePolygonShape3D, static physics bodies and ray queries. Relevant current/upstream source files are identical blobs; no matched Mathdot executable. No game assets, PC, engine changes, or GPU rendering.

## Verified result

Procedural meshes can change their current surface geometry while subsequent `get_faces()` and **newly generated** collision shapes continue to return stale triangles if a geometry query warmed the internal cache before mutation. This is not a claim an existing collision shape should automatically mutate with its source mesh. The fixture requests a new shape *after* each mutation, adds a new static body, and queries actual native physics.

Native fixtures place one triangle at x=0, then clear, append a triangle at x=10, rebuild at x=10, or rebuild twice ending at x=20. Cold means no geometry query before mutation; warm calls `get_faces()` on current initial surface, and on the intermediate surface for double rebuild. Actual current rendering-server surface arrays, mesh face array, newly generated shape faces, and actual vertical raycasts at x=0,10,20 stored in native-results.json. Rays are well inside triangle (not grazing/shared edges). All fresh shapes set backface_collision true; same ray and physics settings for all cases. Project physics engine setting returned DEFAULT; no claim separate explicit Jolt/Godot physics runs.

| Mutation | Actual current source surfaces | Warm get_faces / new shape / actual ray hits | Cold |
|---|---|---|---|
| ImmediateMesh clear | none | x0 (phantom) | correct |
| ImmediateMesh rebuild | x10 | x0 (phantom), missing x10 | correct |
| ImmediateMesh append | x0 and x10 | x0 only, missing x10 | correct |
| ImmediateMesh double rebuild | x20 | x0 (phantom), missing x20 | correct |
| ArrayMesh clear | none | x0 (phantom) | correct |
| ArrayMesh rebuild / append / remove / double rebuild | correct current geometry | correct | correct |
| Both no-change controls | x0 | x0 | correct |

5/22 scenarios fail; 17 pass. 7 of 66 actual ray decisions disagree with the current surface topology (4 phantom, 3 missing). The freshly generated shapes and native face queries agree with the erroneous old geometry in all failing cases. Native current surface arrays are empty/new as expected. This is a collision/render-geometry consistency failure, not a demonstrated rendered screenshot artifact.

## Exact source chain

- `scene/resources/mesh.cpp` blob `0b90b09a8d910c92b9134d0ae89ff9db20b95860` (identical official/current). Lines290–293 `generate_triangle_mesh()` returns existing cached triangle_mesh if valid, else reconstructs from surfaces. Lines404–407 caches the triangle mesh. Lines524–529 `get_faces()` uses it; lines580–598 `create_trimesh_shape()` constructs new ConcavePolygonShape3D from those faces. Lines925–928 `clear_cache()` unrefs the triangle mesh and clears debug lines.
- `scene/resources/immediate_mesh.cpp` blob `3c7741bb246afd88a0b30f62e1237689aa54791d` (identical). Lines295–321 successful `surface_end()` adds server surface and internal metadata, cleans builder arrays, emits changed **without invalidating Mesh face cache**. Lines324–341 `clear_surfaces()` clears server and internal surfaces, resets builder state, no cache invalidation. Lines343–356 current surface count and arrays direct.
- `scene/resources/mesh.cpp` 2047–2054 `ArrayMesh.clear_surfaces()` clears server surfaces and resource surfaces, resets AABB, no `clear_cache()`. Contrast add surface at 1842–1846 and remove surface at2056–2065 explicitly call `clear_cache()`. This explains successful append/rebuild/remove controls.
- `doc/classes/Mesh.xml` blob `93201ce2e13d27368fd8b473a0f9e84e9a9f9c68` lines137–146 and156–161 documents calculating shape from mesh and returning all faces.
- `doc/classes/ImmediateMesh.xml` `3bf008e6f4f16d666574979bef9b944ca0ba6f60` lines4–27 specifically describes geometry intended to change often; lines33–38 says clear all surfaces. `doc/classes/ArrayMesh.xml` `a782a9e495016085c28388766c463534e4823115` lines85–90 clear all surfaces. All source/doc blobs rechecked pinned base and official commit.

## Narrow safe correction direction (not implemented)

Invalidate inherited whole-mesh geometric cache after successful ImmediateMesh surface_end and clear_surfaces, and ArrayMesh clear_surfaces. Follow existing ArrayMesh add/remove cache invalidation placement, preserving lazy rebuild: O(1) cache unref/clear on mutation, triangle reconstruction only on subsequent face query. Existing external TriangleMesh/Shape3D references may remain old snapshots; this change is only that new queries on changed Mesh must derive current geometry. Existing cached unchanged meshes unaffected. If a mutation fails validation, do not invalidate before it succeeds. Signal behavior changes are separate from cache correctness and not proposed here.

Existing workaround for current users who need new collision queries after dynamic changes: construct a new mesh resource from intended current surfaces before generating the new shape. ArrayMesh rebuild via adding an actual new surface also visibly clears whole mesh cache, but clear-to-empty alone does not. No requirement to rebuild a collision shape on every visual frame; use appropriate collision strategy for dynamic procedural geometry.

Separate source observations not yet native-verified: `ArrayMesh.surface_update_vertex_region` 2008–2012 forwards raw GPU buffer update and emits changed without invalidating whole mesh face cache. Dummy backend vertex region update is a no-op (`servers/rendering/dummy/storage/mesh_storage.h`, line120), so this was intentionally not tested here or counted. Likewise `Mesh.clear_cache` does not clear per-surface triangle mesh refs used by `generate_surface_triangle_mesh`; that consumer/lifetime requires separate audit. No broad replacement or automatic invalidation behavior for all rendering buffers is claimed.

## Reproduce and future acceptance

Run `godot --headless --path . --script qa.gd` in disposable directory. Native complete JSON receipt plus `case-summary.json` contain actual observations and expected centers. Future matched native build should rerun same 22 cases (and explicit GodotPhysics3D/Jolt where supported), include surface primitive kinds, multiple surfaces/materials, clear in-progress builder, empty meshes, externally retained snapshots, unchanged cache reuse, and repeated mutations with no geometry queries. Confirm corrected shapes from fresh calls only; add render-buffer update/per-surface cases independently if supported. No GPU needed for these direct geometry/collision queries.

No production change, no main merge, no edits to shared board or ledger.
