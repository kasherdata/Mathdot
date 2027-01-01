# Mathdot Ground Marks (opt-in module)

A scene-local, horizontal world-XZ mark map for mud, trampled grass, spell scorch and wet spots. No changes to Godot renderer or existing materials. Scenes that do not create this node and bind its textures are unchanged.

## Use

Build the engine with the `mathdot_ground_marks` module (default on in 3D builds). Add `MathdotGroundMarks` to your scene. Set `follow_target` to your hero and adjust map span (default 30 m), resolution (512; 1024 recommended for close-up footprints), refresh rate (15 Hz) and four half-lives (seconds). Use the character's actual foot position from animation markers; don't stamp every frame.

```gdscript
@onready var marks: MathdotGroundMarks = $GroundMarks
func _ready():
    marks.follow_target = marks.get_path_to($Hero)
    marks.register_character($Hero, 0.3, 1.0, 0.15)
    marks.bind_material($Terrain.material_override)
func on_left_footstep(position: Vector3, forward_xz: Vector2):
    marks.add_footprint(position, forward_xz, true, 0.20, 0.32)
func spell_scorch(position: Vector3):
    marks.add_round_mark(position, MathdotGroundMarks.SCORCH, 0.85)
func wet_patch(position: Vector3):
    marks.add_round_mark(position, MathdotGroundMarks.WET, 0.65)
```

The round stamp returns false for invalid input, or zero covered samples. Old marks never stop new ones. Zero strength is an accepted no-op. Registered walkers stamp at configurable travel spacing, not when stationary; jumps greater than 64 spacings stamp at the new endpoint rather than painting through the world. No footstep audio or gameplay behavior is introduced.

### Materials

Obtain the reusable `ShaderInclude` with `MathdotGroundMarks.get_shader_include()`, or copy `demo/ground_marks.gdshaderinc` into your project and reference it with a standard shader #include. The regression suite checks that packaged and embedded include contents match. The demo assembles a Shader from its code and the existing `MathdotShaders.get_include("bending_grass")` (not modified). Bind only materials intended to display this map; use a distinct material instance for independent map nodes. Shader users can also set the texture and origin uniforms themselves:

* `mathdot_marks_values(world_xz)`: RGBA = footprint compression, flattened grass, scorch, wetness. Red is a normalized **negative** depth fraction; multiply by chosen maximum dent depth in meters. Materials choose their own albedo/roughness/geometry response.
* `mathdot_marks_dent_normal(world_xz, depth_meters)`: central differences of pressed depth, returned as a world-space normal for horizontal ground. Transform it into view or surface tangent space appropriately. It is a visual perturbation, not collision geometry.
* `mathdot_marks_grass_push(world_xz)`: signed world-XZ vector, already multiplied by grass compression.
* `mathdot_marks_bend_wind(root_world_xz, inverse(MODEL_MATRIX), wind, strength)`: transforms the push as a direction, adds to existing bending_grass local-XZ wind and limits bend to 1.2 radians. Sample at the grass root, not each moving blade tip. The demo uses four subdivisions and a cull margin.

A mask outside the map is zero; the outermost two texels fade smoothly to zero. This is a view window boundary, not a modification of stored marks. The map is aligned to global integer cells, so moving the center never re-samples or translates stored history. Negative world coordinates use floor, not truncation. A mark outside the viewport remains in sparse world cells until it decays below one byte of mask strength; returning to its world position reveals precisely the remaining strength at the original cell coordinates. No GPU readback is needed to insert marks. Repeated stamps use maximum of current decayed value and new value instead of unbounded additive accumulation. Push direction follows the winning grass stamp; equal-strength latest stamps win.

### Scope and costs

Horizontal XZ projection cannot distinguish stacked floors, balconies, or ground over a bridge at the same XZ. Use separate mark maps/materials for distinct levels; this module does not infer collisions or which surface is under the foot. Coordinates outside +/-1,000,000 meters are refused; the practical precision limit is still the engine's floating-point world position. Grid changes clear marks. Persistence is for the current node lifetime, not save/load. Register only a limited local group (max 256) and emit detailed footprints only where visible. Marks are kept in tiles of 32 x 32 cells, 2,048 at most (about 50 MB, reached only on a very crowded map). Beyond that the tiles farthest from the window are forgotten; the window itself needs 1,089 at most. Radius per stamp limited to 3 m. Sub-cell footprints can be undersampled; prefer 1024 when necessary.

Two linear RGBA8 textures, no mipmaps: 2 MiB logical payload at 512, 8 MiB at 1024. At 15 full uploads/s the theoretical maximum payload is 30/120 MiB/s respectively, not a measured bus transfer. The implementation reuses ImageTextures and uploads each only when packed bytes change; it still refreshes the CPU buffers when occupied cells are aging. No FPS or platform performance claim. Unbound materials are untouched; `unbind_material` sets span to zero. In manual mode call `advance(delta)` to drive fading and walker sampling, or `refresh()` to update the visible window without advancing time. `sample(world)` reports nearest stored cell state including out-of-window cells plus a visibility flag; shader samples are bilinear/quantized.

## Demo and validation

```sh
godot --path modules/mathdot_ground_marks/demo
godot --headless --path modules/mathdot_ground_marks/demo --script res://test_ground_marks.gd
```

Demo is an original procedural grass/mud scene, camera approximately 14 m (press C for close-up), moving capsule, alternating footprints, grass push, scorched area and damp patch. Space pauses walking, R reloads. No external art or code. Test exercises a crowded map, independent decay, left/right appearance, 100 m small-step out+return and opposite-direction movement, offscreen retention, actual packed pixel check when supported, and 50 moving registered walkers.

For owner hardware validation: run Forward+ demo in Vulkan and D3D12 separately at matched resolution; use release/editor builds and a captured deterministic camera path. Inspect foot dent normal, grass movement and boundary on a return walk, and scorch/wet fade. Time empty scene vs demo with marks disabled/unbound, then 512 and 1024 at 15Hz and 30Hz under a 50-character load. Report CPU, GPU, p95 and p99 rather than extrapolating bytes to frame time. Native C++ module and registration compiled and linked into the static module library using SCons 4.11.1 on Linux against Mathdot base a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c (editor, x86_64, x11=no, wayland=no, accesskit=no, tests=no; target bin/obj/modules/libmodule_mathdot_ground_marks.linuxbsd.editor.x86_64.a). No full engine link, GDScript runtime test, shader compilation, demo raster, Windows or real GPU validation yet. Do not treat compilation as runtime acceptance. All source and demo are original for this module, no third-party code reused.
