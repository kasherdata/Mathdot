# Mathdot Masonry — tested authoring prototype; native visual acceptance pending

An opt-in Godot 4.8 GDScript editor addon for physical decorative surface relief. No renderer change or runtime script per frame. This supersedes the incomplete checkpoint at cecd2967. The original source mesh and collision remain in place. The planar patch is covered with seeded bevel geometry, clipped exactly to the source triangles, with source UVs and material carried through. A far proxy derives its normal map from the actual highest face at each texel, not from unrelated noise.

## Install / experiment

Copy demo/addons/mathdot_masonry into a disposable project and enable Mathdot Masonry. Select one static MeshInstance3D, then Project > Tools > Mathdot: add masonry baker to selected mesh. Inspect the new child and choose one surface, style, piece dimensions, gap, seed, wear, missing probability, chart orientation, triangle/estimated-memory limit and atlas resolution. Bake and Clear are editor-only buttons; failing a validation leaves the existing bake alone. The plugin's Add operation records undo; the actual Bake/Clear operations have no undo yet. Save the scene. The generated nodes are owned by the edited scene and tested with PackedScene save/reload.

Distance fallback is **off by default**; on request the near and far children get native visibility ranges with a 4 m fade margin. Rich material maps/layers are refused for the abbreviated fallback; high geometry retains the original material. Do not use the fallback on production scenes until camera motion and GPU parity are approved.

Run:
```sh
godot --headless --path demo -s res://test_masonry.gd
godot --headless --path demo -- --export
# Actual Godot demo (graphical platform required); optional args: --flat, --night, --distance-fallback
godot --path demo --rendering-method forward_plus -- --night
# Offline visual comparison, no GUI; generated assets are diagnostic only
blender -b -t 4 -P demo/render_comparison.py
python demo/make_comparison.py
```

The demo's own procedural color textures are shared between its source and relief meshes; no private game assets or third-party code. Existing custom shaders, transparency, skinned and blend-shape surfaces are refused. Split nonplanar sources into authored planar patches. Each patch is a stand-alone height-field relief rather than interlocking solids. Curved arches, stairs, ridge junctions and door corners require explicit surface segmentation; no automatic building conversion, true overlapping roofing, slipped tiles, or multi-patch seamless chart coordination. Worn height, seeded chips/cracks/missing pieces and actual bevels are implemented. Flat plates remain behind the stones.

## Actual evidence (stock Godot 4.8 headless; not a linked Mathdot build)

- 160,927 checks, zero failures on 21 generated patches (7 styles × ordinary, nonuniform and mirrored scale). Checks include bounds, normals, local clockwise winding, deterministic mesh and atlas, 336 independently ray-sampled atlas normals matching the actual geometry to RGB tolerance 0.015 in decoded vector units, budget refusal, nonplanar refusal, original mesh/material identity, and selected multiple surfaces. Tested a rich material fallback refusal and near/far scene pack/save/reload. Fixed two previously parser-invisible PrimitiveMesh method calls (surface primitive type and blend shapes).
- Stock Godot generated 42 actual exported surfaces for 14 patches with 25,109 relief triangles and 953 pieces. Flat matched proxy has 28 triangles; base underneath has another 28. Estimated aggregate authoring payload 29,259,552 bytes (27.9 MiB); **not** measured resident or peak memory, and temporary chart allocations/mips/allocator overhead not fully counted. The budget is conservative for stated vertex and atlas payload only, not an OS cap. Synchronous editor bake currently, not an asynchronous worker.
- `visual/comparison_14m.jpg` and `visual/comparison_distance.jpg` are actual exported meshes and matching atlas in Blender Cycles CPU, 640×360 each, 32 samples, identical cameras with matched normal-map baseline; ~14 m, ~6.5 m and ~36 m framing, 20° sun and two warm point lights at night. These are not Godot native screenshots. Godot export and test logs are included.
- Measured whole-frame 8-bit RGB RMS between flat and relief: day 7.757, night 8.553, close 12.809, far 1.798. These are *differences* not errors against a photo and include background/raster differences; no claim of universal superiority. Subjectively, near stones cast clearly more credible moving-light/contact shadows and daytime pavement has actual silhouettes; at 14 m the night road is visibly more dimensional, roof/walls often already read just as well with flat normal maps, and at long range both appear similar. Close geometry looks rather uniformly beveled and stylized, not photoreal. Static far views do not establish invisible moving transitions.

**Recommendation:** optional specialist authoring tool for close and lamp-lit cobbles/flagstones. Do not replace ordinary texture/relief methods globally. Compare against Mathdot's own relief renderer on a native game scene before merging; test controller camera motion, actual editor bake/save UI and Godot Forward+/Vulkan/D3D12 on Windows. No native screenshot, performance claim, full arbitrary mesh, GPU parity or invisible transition proven. No engine C++/XML or shared renderer files changed.

References: Sutherland and Hodgman, [Reentrant polygon clipping (1974)](https://doi.org/10.1145/360767.360802); J. Blinn, [Simulation of Wrinkled Surfaces (1978)](https://authors.library.caltech.edu/records/8btac-nj102). Original implementation.
