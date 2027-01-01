# Mathdot Overgrowth: static surface-following ivy and roots

**Graphical screenshots and linked native Godot execution not run.** This cloud has no permitted display, and the earlier module's Xvfb/Mesa local/unix display socket bind was denied. No screenshot is fabricated. The native class compiled and its exact standalone C++ core ran; the actual mesh builder, packed scene, headless demo, and editor-plugin startup ran in stock Godot 4.8 using an explicitly selected GDScript reference oracle. Native ClassDB execution, editor click/undo interaction and visual quality on Vulkan/D3D12 are still acceptance gates.

## Use

Build Mathdot with the new module enabled. Copy the self-contained `demo/addons/mathdot_overgrowth` folder to your project's `addons/` and enable the **Mathdot Overgrowth** plugin. Select a static Node3D subtree containing the nearby architecture, then in the Overgrowth dock choose parameters and arm the bake. Alt+left-click its surface in the 3D editor. The tool intersects the actual selected triangle arrays rather than relying on physics colliders. The resulting child has only an ArrayMesh MeshInstance3D and a leaf MultiMeshInstance3D; it is owned by the edited scene, supports the editor undo action and is subsequently saved like ordinary scene nodes. The source mesh/material/LOD are not changed. Headless editor startup has been verified; the editor-click interaction itself needs a graphical test.

Settings:
- **length**: main stem target length, 0.2–20 world metres; **step**: 0.05–0.4m (less steps for coarser plants). Actual path may stop early if obstructed, which is reported, never silently treated as complete.
- **radius**: 0.004–0.09m; must be <45% of step. Tube tapers toward its end.
- **upward**: strength of climb (or downward for roots); **light_x/y/z**: direction of light, affects growth and leaf orientation; **branching**: relative spread; **age**: branch count and relative leaf size; **seed**: deterministic with same triangulation/settings; **budget**: exact maximum high-detail triangle count per plant, including stems, endcaps, and leaves. Roots have no leaves.
- If the user wants a young and an old plant of different heights, change length as well as age. The six demo plants use lengths 1.5m and 5m.

Programmatic editor/loading use (the output of the bake has no runtime script):

    const Baker = preload("res://addons/mathdot_overgrowth/baker.gd")
    var baker = Baker.new()
    var origin = architecture.global_position
    var snap = baker.snapshot(architecture, origin)
    if not snap.ok:
        push_error(snap.error)
        return
    var hit = baker.pick(snap.triangles, ray_origin - origin, ray_direction)
    if hit.is_empty():
        return
    var settings = {"length":5.0, "radius":0.018, "step":0.12,
                    "upward":0.85, "light":Vector3(0.5,1,0.3),
                    "branching":0.6, "age":1.0, "seed":7,
                    "budget":2500, "roots":false}
    var result = baker.generate(snap.triangles, hit.point, hit.normal, settings)
    var baked = baker.build(result, settings)
    if not baked.ok:
        push_error(baked.error)
        return
    var plant = baked.node
    plant.transform = architecture.global_transform.affine_inverse() * Transform3D(Basis.IDENTITY, origin)
    architecture.add_child(plant)
    # In an editor scene, set plant and its children owner to the edited scene root.

This is an offline authoring feature, not a dynamic simulation of vegetation. Do not call the synchronous bake in gameplay frames. Native `MathdotOvergrowth.generate` returns a Dictionary of centerlines and surface normals; the provided @tool Baker turns the result into ordinary meshes. It refuses unsupported input with an error; budget-limited output includes `truncated`, actual main/total length and exact triangle count. The reference oracle is explicit test-only, never automatic.

## Geometry and cost

1. Snapshot LOD0 triangle arrays from visible static meshes, all triangle surfaces including shared material and indexed/nonindexed data, transforming each by its actual node basis into a common translated coordinate frame. Reflected transforms reverse triangle winding. LOD source meshes stay untouched (grown geometry gets independent LODs). Existing overgrowth children are excluded. Meshes with skin, blend shapes, singular transforms, or >250,000 total selected triangles refuse explicitly; nontriangle surfaces are skipped. Choose a smaller static subtree or recenter it if snapshot local coordinates exceed 512m. Arbitrary thick architecture and static visible detail are supported, but never assume a collision representation matches an animated/deformed material.
2. Native C++ spatial BVH exact nearest point on a triangle. A seeded tangent drive blends continuity, upward/downward pull, light, and branch direction. Reproject candidate points on nearby surface triangles. At a non-parallel shared turn, intersect the two supporting planes, accept an edge waypoint only if the intersection lies on actual supplied triangles, offset along the outward bisector, and test every proposed segment. If surface traversal fails, a free stem bends down with gravity; if no collision-certified candidate exists, stop. This is heuristic directional growth, not botanical physiology or globally optimal route finding. At a convex open edge with no continuation, falling segments may later reconnect to a support. Source mesh must have adequate detail for its shape.
3. The triangle distance function is 1-Lipschitz. A segment of length L with midpoint distance d remains at least d-L/2 from every triangle. Recursively subdivide when that lower bound is inconclusive; refuse at depth 10 or insufficient measured clearance. Centerline clearance >= maximum tube radius plus 0.2mm guard is therefore certified in ideal arithmetic (subject to finite solver and bounded local geometry); the actual full-detail tube is within radius of its segment, so it does not penetrate the supplied triangle surface. A closed manifold entered from its exterior cannot be crossed by continuous certified segments. No signed inside classifier: using the wrong initial side or a broken mesh does not prove exterior status. For an editor click, ray-facing normal chooses the visible side. Spawn near a corner can refuse if thickness cannot fit. Leaves and intersecting different vines are **not** collision-certified; author thinner/fewer leaves or separate bakes if vines overlap. Wind affects only leaves, not stems.
4. Baked 8-sided transported tube rings, flat triangulated ends, radius taper, explicit normals. Godot clockwise triangle order. LOD skips every other ring only where intermediate centerline deviation <= quarter of radius; maximum ideal shortcut penetration from original certified path is <= quarter radius, no unrestricted shortcut at corners. LOD triangle reduction is conditional; twists and curved objects can keep most triangles. Leaf instances use one four-triangle vein mesh, face specified light, alternate alternating side, shrink along stems, and use a modest leaf-only shader sway; no per-frame CPU generation, no actor, weather or deformation access, no runtime scripts. Native renderer still performs draw calls, LOD selection and vertex shader work. The wind is an artistic sine motion, not simulated atmosphere. Budget is the sum of LOD0 indexed triangles across built meshes and all leaf instances, not texture memory, GPU time or a guarantee of invisible LOD transitions.
5. Algorithm performs bounded work synchronously **in the editor**, no repeated or per-frame operations. The example editor click may pause on high-poly geometry; cap bounds, editor-only use, no promise of an instantaneous bake. For mass generation, queue offline bakes from a tool, not gameplay. The two paths tested here are standalone native C++ solver and stock reference mesh assembly, not full linked native timing.

## Demo and verification

Original wall and corner, faceted pillar and clothed stone statue each have a matched young and older plant. Labels and one scene at ~14m, 40° FOV; `--close` focuses an object. `--clean` omits all plants with camera and geometry identical. This is the unchanged-architecture cutoff; a real comparison with carefully placed ordinary ivy models and native material should be added on PC before claiming a visual advantage. The objective is automated shape-fitting, not a claim of replacing artistic authoring quality.

Run the native fixture:

    GODOT --headless --path modules/mathdot_overgrowth/demo --script res://test_overgrowth.gd
    GODOT --path modules/mathdot_overgrowth/demo --rendering-method forward_plus --rendering-driver vulkan -- --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_overgrowth/demo --rendering-method forward_plus --rendering-driver d3d12 -- --once --shots=/absolute/existing/output

Create separate directories for backends and close-up; add `--close` or `--clean` after `--`. These commands request actual viewport PNGs, not synthetic images. No screenshots produced in this cloud. Use software Vulkan and Xvfb on a host that permits local sockets, or authorized real hardware. Compare same gameplay camera, material, normal/lighting, corner silhouette, leaves, wind and LOD, including ordinary fixed ivy meshes art directed to the same props. Inspect leaf intersections and dense scenery. Measure performance separate from editor generation.

Stock-only tests (explicit oracle):

    godot --headless --path modules/mathdot_overgrowth/demo --script res://test_overgrowth.gd -- --reference
    godot --headless --path modules/mathdot_overgrowth/demo --fixed-fps 60 --max-fps 60 -- --reference --once
    godot --headless --path modules/mathdot_overgrowth/demo --fixed-fps 60 --max-fps 60 -- --reference --clean --once
    godot --headless --editor --path modules/mathdot_overgrowth/demo --quit

From this module folder:

    g++ -O3 -std=c++17 -Wall -Wextra tests/core_test.cpp -o core_test && ./core_test
    g++ -O3 -std=c++17 -Wall -Wextra tests/stress.cpp -o stress && ./stress

Measured actual cloud CPU evidence:
- C++ standalone exact native algorithm: 40,494 checks, 20 deterministic five-metre plants under budget, 1,808–2,152 actual triangle-accounting counts; min sampled clearance beyond radius 10.06mm. Explicit partial budget and invalid settings refusal. Short unsupported edge produced 24 hanging segments.
- Native core independent corner test has 22 samples on the horizontal face beyond the shared convex edge, 26 attached and zero hanging; 50 independently seeded plants on a closed triangulated cylinder, 114,525 assertions (including exterior and distance samples), 1,000 nearest BVH comparisons against brute-force, min main length 4.99925m, minimum extra clearance 4.682mm, total 114,552 counted LOD0 triangles. On this run the 50 offline core bakes took 168.617ms summed, maximum single bake 5.39739ms; does not include snapshot/editor mesh build, runtime CPU or GPU. This is why bakes are editor-only.
- Actual official Godot 4.8 headless stock reference: 964 checks, zero failures. Same seed exact reference points, two surfaces sharing material and a LOD, scaled source, unchanged input, mesh triangle counts, packed ordinary MeshInstance/MultiMesh scene, 50 packed copies with zero process callbacks, corner and hanging, whole-segment clearance checks and explicit budget/refusal. This is a separate GDScript solver oracle plus actual builder and Godot resource behavior, not linked native class execution.
- Headless demo generated all six plants. Young/old LOD0 triangles: wall 236/1884, pillar 236/2048, statue 292/2548; total 7244. Conditional LOD triangles: 204/1516, 204/1680, 228/2404. Clean control ran. Editor plugin startup ran clean in stock Godot headless. Actual native translation units compiled and archived with no warnings, not full engine linkage. Logs are in tests/.
- No native shader rendering, actual gameplay-scale appearance, linked module runtime or D3D12 hardware test is claimed.

All code, shapes and procedural materials here are original for this Mathdot module; no user game assets, Unreal code or external asset content. No changes to existing renderer, stock Godot settings, first four review branches or main.
