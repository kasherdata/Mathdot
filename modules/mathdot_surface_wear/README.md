# MathdotSurfaceWear: static prop wear
This isolated, opt-in module creates editable per-mesh geometry masks, not new global shading or scene behavior. Existing assets and materials remain unchanged until a developer chooses a new baked mesh and wear shader. Original implementation and original procedural fixtures; no third-party artwork or algorithm source code copied. The project MIT license applies. No additional license entries required.

## How to use
1. Build Mathdot with this module enabled (`module_mathdot_surface_wear_enabled=yes`, normal module auto-discovery).
2. Add a `MathdotSurfaceWear` node, assign a static external source mesh resource in the inspector, choose chart resolution (8–64, default 32), bake distance (default 0.25 local mesh units), crease angle (35 degrees) and whether open boundaries should count as exposed. Click **Bake beside source**; it saves a new `asset.wear.res` resource containing the output mesh and atlas. Existing output is explicitly refused; rename/move it before rebaking. Embedded meshes in imported assets use the imported asset basename; separate meshes from one asset should first be saved separately if separate sibling files are wanted. In-memory procedural meshes can call `bake()` and choose an independent result path themselves.
3. Copy `demo/surface_wear.gdshaderinc` into your project, or obtain the include from `MathdotSurfaceWear.get_shader_include()`. The demonstration shader is a complete starting material. In vertex() pass `CUSTOM0.xy` and the world position to varyings; sample with a **linear, no-mip, repeat-disabled, non-sRGB** sampler. Call `md_surface_wear_masks` then `md_surface_wear_apply` from the existing material's fragment() code. Mask R is worn exposed edges; G is sheltered dirt; B is top dust/moss. Supply independent strengths, edge width/dirt width/top-noise patch size, layer colors and roughness; independent world-position noise breaks up repeated props. Set strength 0 or size 0 to disable a layer. Wear and dirt widths are local mesh units and cannot exceed the bake distance. Dust patch size is world-space noise scale. Use distinct `ShaderMaterial` parameters for different atlas images; the same shader and original material resources can be reused. Never assign the wear material to unbaked geometry.
4. Baking only creates one result resource; it never modifies or overwrites the source mesh or the original material. The shader itself is optional. If two source meshes share a material, the output preserves that exact material reference; duplicate or replace the material on the baked instance for the atlas rather than changing the shared source material.

```gdscript
var tool := MathdotSurfaceWear.new()
tool.source_mesh = get_node("Prop").mesh
tool.bake_distance = 0.3
var data := tool.bake()
if data != null:
    var material := ShaderMaterial.new()
    material.shader = preload("res://wear_material.gdshader")
    material.set_shader_parameter("wear_atlas", data.get_atlas())
    material.set_shader_parameter("bake_distance", data.bake_distance)
    var instance := MeshInstance3D.new()
    instance.mesh = data.mesh
    instance.material_override = material
    add_child(instance)
tool.free()
```

## Geometry and storage
The baker gathers all triangle surfaces before classification. Exact coincident positions are welded for topology only, independent of indices, hard normal splits, UV seams and material surface splits. Godot clockwise face normals are computed geometrically. A consistent two-face edge is exposed when each opposite vertex is behind the other's oriented plane, sheltered when both are in front, and ignored for near-coplanar or ambiguous/nonmanifold edges. Boundary edges optionally count as exposed only. Degenerate triangles do not contribute edges. Distances are genuine Euclidean distance to finite segments, not infinite-line extensions. Two bounded nearest-segment BVHs evaluate each texel. The face-up value is a local +Y geometric normal component, not an ambient-occlusion estimate.

A padded square chart holds each triangle, with unused texels projected onto that triangle's chart domain. Linear UV interpolation samples a stable atlas with no inter-chart bleed at full resolution. R/G are quantized distances divided by the bake distance, B is the positive local Y normal component; A is reserved. The original normal/tangent/color/UV/UV2 channels, material references, names and lightmap size hint stay intact. The new mesh duplicates triangle corners to give each its independent chart, so vertex count increases but triangle count doesn't. Dirt spreads only from corners in front of a surface, never through a wall. The CPU image persists once in the result resource; the GPU texture is created on demand. No renderer source or shared module changes.

Bound: atlas axes at most 4096, logical RGBA8 allocation at most 64 MiB. Per-chart 32 + 2 padding means 1156 texels / 4624 bytes; a 12-triangle cube occupies 136x102 = 55,488 bytes before compression, and typical more complex props use more. Choose lower chart resolution for dense assets; don't apply indiscriminately to every mesh. This is an offline baking tool, not an every-frame operation.

Known limitations: exact-position topology welding cannot infer intentional coincident but disconnected shells or bridge actual cracks/T-junctions; non-manifold edges and inconsistent winding are skipped and counted. Proximity to a crease on another disconnected surface within the bake radius can affect its baked field. Static upright meshes only: top mask follows original local Y and geometrical distances use local scale; rebake after applying rotation/scale to vertex positions for differently oriented assets. Texture chart precision is finite: use more chart samples for large triangles/narrow wear, avoid excessively fine noise. No mips (would bleed charts; distant fine detail may shimmer). Simpler versions (LODs) of the source are left out of the worn copy, with a warning. Skinning, blend shapes, non-triangle geometry and preoccupied custom channels are deliberately rejected to avoid destructive replacement. No use in scenes not explicitly authored.

## Demo and verification
`demo/` is a standalone original scene with clean/worn controls for a stone block, recessed wooden crate (real sheltered corners), metal shield and stepped pillar. Default camera is approximately 14m away at FOV 40 degrees; press C to cycle close views or pass `-- --close=0` through `-- --close=3`. Same base colors and geometry, no external assets.
```sh
godot --path modules/mathdot_surface_wear/demo --rendering-method forward_plus --rendering-driver vulkan
godot --path modules/mathdot_surface_wear/demo --rendering-method forward_plus --rendering-driver d3d12
godot --headless --path modules/mathdot_surface_wear/demo --script res://native_check.gd
g++ -std=c++17 -O2 -Wall -Wextra -Werror modules/mathdot_surface_wear/tests/test_geometry.cpp -o /tmp/mathdot-wear-check
/tmp/mathdot-wear-check
```
Run native check in a disposable demo working copy: it creates unique fixture source/result paths and removes only those paths after testing. Expected error messages for no overwrite are deliberate. Test verifies cube exposed/not-face-interior, concavity, open boundaries, split-vertex and split-surface byte invariance, material/UV preservation, save/reload and source file hash preservation. Standalone geometry test compares every cube texel to an explicit segment-distance enumeration and 5000 BVH results against brute force.

Actual checks as of this revision: standalone C++ geometry test passed **34,671** checks (~0.05s on the cloud; this is a fixture duration, **not** full-engine or GPU performance). Exact main a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c Linux SCons static module compile and archive link succeeded in coordinator's isolated combined build after CPU atlas changes; no complete engine executable runtime yet. Stock Godot 4.8 parsed the demo and native scripts and correctly refused the absent module; stock-engine refusal is not feature execution. Native fixture, full demo visual A/B, shader compilation/rasterization and Windows Direct3D12/Vulkan timings remain to be validated on the built engine. No claim of hardware visibility or speed yet.

For evaluation at 1080p, first inspect the default 14 m view and C close views without zooming image files. Judge edge wear and recessed dirt against the adjacent ordinary material. Time only after baking, with fixed camera/light/render settings and the same visible instances and geometry (compare all-worn vs all-clean by switching material overrides, not changing polygon counts). For GPU timings use fresh alternating clean/worn capture runs after pipeline warmup; report GPU frame median/p95, render resolution, GPU/driver and backend. The shader costs one atlas read plus three world-noise fields and blend arithmetic per active pixel; wider/denser scenes and texture memory must be measured. No claim about owner PC.
