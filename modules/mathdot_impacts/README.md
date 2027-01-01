# Mathdot Material Impacts — opt-in cosmetic VFX

**No linked native runtime or native Forward+ screenshot.** The current cloud has no permitted graphical display and prior Xvfb binding was denied. Native C++ compiled against the pinned Mathdot headers; independent standalone C++ simulation and the actual stock Godot 4.8 headless GDScript oracle ran. The pictures and silent motion film use **actual evaluated stock reference Mesh/MultiMesh geometry and recorded transforms**, rasterized in a separate CPU perspective depth-buffer viewer. Flat color only, not Godot light, glow, shadows, materials, actual LOD choice or GPU performance. No user PC or display-restriction workaround.

![Five material responses at gameplay distance, before / early / spread / settled](visual/images/game.jpg)

![Actual material comparison close: stone, wood, dirt, metal, cloth](visual/images/close.jpg)

[Ordered actual stock-reference motion film (silent)](visual/images/motion.gif) · [Recorded original mesh and instance buffers](visual/records.zip)

## What it is

A visual-only response to a caller's already-known game surface hit. No game weapon design, damage model, actual forces, cutting physics, injury modeling, renderer edits, prior module edits or combat decisions. Same fictional swing-style event in the demo is dispatched to five harmless original props: stone block, crate, soil tray, shield-like metal practice prop and fully clothed mannequin. No actual weapon asset is included. Cloth gets a muted red paint-like stylized scuff only, non-graphic, no wound geometry.

- **Stone:** angular light-gray chips and a brief gold spark subset, asymmetric crack overlay; chips can settle for a bounded period. **Wood:** long warm splinters and grain-oriented scratch overlay. **Dirt:** broad tan clump/speck spray and dark ground stain; no volumetric smoke. **Metal:** fast short amber streaks, a painted dent illusion with highlight and dark scratch, original damped ringing SFX. **Cloth:** tiny muted red flecks and flat scuff on the supplied attachment. Shield dent/notch is cosmetic paint geometry, **not** actual displaced/cut mesh or its collision. True dents, damaged edges and destructible props belong to a separate geometry workflow.
- `MathdotImpacts3D` native manager: 256 persistent slots with oldest ring eviction and 1,024 transient particle slots with explicit counters. At most 32 burst admissions per advance interval; excess events still retain their mark and explicitly report `particle_budget_limited`. `detail=0` intentionally omits transient particles without suppressing a persistent mark. There is no effect on a scene without this node.
- Mark positions are stored in the **hit object's local affine transform**, including tangent frame and world-sized authored offset. World reconstruction uses the current object transform; scaled, mirrored and rotating rigid props, multi-surface, imported mesh and LOD resources are not touched. A marker on a skinned character can be a BoneAttachment3D (rigid local region); surface-following across skin deformation or a changing mesh LOD topology is **not** supported here. Existing character-marks and surface-wear modules are explicitly not changed; do not claim full arbitrary skin adhesion. Caller chooses correct hit region/anchor, and must ensure the local planar mark fits the surface (no reprojection across curved surfaces or edges). A moving object can clear its marks by deleting/replacing the target. The target is held by weak ObjectID, not a lifetime reference.
- `demo/impact_view.gd` optionally consumes ten fixed-capacity world-transformed MultiMesh buffers (5 particle and 5 mark groups), reuses meshes and GPU buffers, updates at 30 Hz, and has a six-voice AudioStreamPlayer3D pool. It accepts class-backed manager as supplied by game, never auto-instantiates a fallback. Marks have distinct shape geometry/vertex colors, not hooks into existing materials. Dark/bright metal arc is a painted stylized depression. Shader bloom, emissive intensity and true shading need hardware review. `detail_fade_start` and `detail_fade_end` reduce **new** bursts smoothly by distance (default 16–34 m), so no existing particle suddenly disappears due to camera distance; does not remove persistent marks or use distance-based actual LOD geometry. Group meshes are coarse by design. No extra runtime asset dependencies.

## Integrate

Enable Mathdot module and add manager; copy the optional view script into game. A caller already knows the world surface point and normal from its authored effects or actual physics hit. Set explicit `mathdot_impact_material` metadata on a collider/rigid attachment or its `PhysicsMaterial` override: `stone`, `wood`, `dirt`, `metal`, `cloth` (or 0–4 enum). A node tag overrides resource tag. Unknown/malformed tags refuse explicitly rather than deriving material from friction. `direction` is the artistic outgoing sweep direction they project onto surface tangent; `effect` is **dimensionless artistic intensity** 0–1, not physical velocity, energy or injury. Optional `kind` directly supplies authored type; when -1 infer from tag. Null target uses world fixed placement only and requires explicit known kind.

```gdscript
var impacts = MathdotImpacts3D.new()
add_child(impacts)
impacts.floor_height = 0.0 # simple horizontal visual bounce plane; not collision physics
impacts.mark_lifetime = 0.0 # bounded retained records until eviction/clear/target deletion
var view = preload("res://impact_view.gd").new()
add_child(view)
view.setup(impacts, true) # optional original sound effect pool
collider.set_meta("mathdot_impact_material", "wood")
var result = view.impact(collider, world_point, world_normal, visual_sweep_direction, 0.75)
if not result.ok:
    push_warning(result.error)
elif result.particle_budget_limited:
    print("Mark was retained; transient burst omitted under load")
# Game calls this once per regular frame, never double-advance.
view.tick(minf(delta, 0.1))
```

For custom rendering/audio, call `impacts.emit_impact(...)`, `advance(delta)` and `get_render_frame()` directly. It returns ten `{buffer, count}` items in material enum order, then same order for marks. Each fixed-capacity instance uses 12 row-major transform floats and RGBA (16 floats) as Godot 3D MultiMesh buffer format. Particle group capacity 1,024, mark group 256; only actual count should be visible. The whole 400 KiB upper bound is batched at 30Hz in current view (not measured GPU transfer). Use a common world-coordinate view (`top_level=true` identity as the fixture does). A custom view can restrict publication rate/visible areas; don't allocate individual particle nodes every frame. Mark retrieval is explicit slot world transform and kind; expired/missing entries are refused. Clear all through `clear()`. No save persistence beyond manager lifetime.

## Model and quality limits

All values are purpose-authored visual cues, **not** predictive material fracture mechanics. Normalize n; project supplied direction into its tangent plane, with robust fallback when parallel. Seeded angular directional variation and outward normal term form a bounded emission fan. Material choices adjust count, shape aspect, color, lifetime, drag and a simple 120Hz fixed-step velocity update, with bounded restitution/friction at one caller-specified horizontal plane. Up to twelve substeps for elapsed ≤0.1s; invalid dt refused. This is a visual path/plane model, not arbitrary scene collision, roof/wall rebound, terrain sampling, thermal spark model, or dynamics. Rested stone/wood chips stay for about eight extra seconds; then expire. Spark bounce exercised by the separate low-surface numerical test. Sparks from elevated props can expire before floor contact. Dust is solid stylized flecks, not transparent volume. Material animation style is intentionally distinct and non-graphic.

Public harmless photographic reference inspected: [Grain Handling Safety Coalition angle grinder safety photo, OSHA-hosted page 2](https://www.osha.gov/sites/default/files/2018-12/fy15_sh-27664-sh5_Toolbox_Angle_Grinder.pdf). The visible sparks form thin, warm elongated directional streaks rather than uniform glowing balls. Compared against actual CPU geometry: metal streaks are long, bright and directional; stone mixes shorter streaks with gray chunks that remain; wood has ochre elongated solid chips; dirt initially read too faintly at 14m, and the first wood fixture's mark floated at 4 cm above the plank. Fixed plank anchor to actual front face; brightened chunky dust and widened/raised its fan, made wooden particles wedge-shaped and separate from spark type, and added the later spread frame. The final close sheet clearly distinguishes all five types; at ~14m the brightest metal/stone streaks are strongest and soil/cloth cues still relatively subtle at 450p. The close metal mark remains obviously a painted outline rather than real deformation; dirt flecks look like stylized coarse particles, not photoreal dust. User's actual game, native renderer glow/light and real metal/wood/stone textures still need visual judgement. No third-party photographs, sounds, geometry, Unreal or game code copied. All test geometry, sound buffers, code and diagnostic films original; no shared NOTICE required.

## Evidence and performance

- Standalone compiled C++ core 82,094 checks passed: 20,000 random frames orthonormal, 30-vs-120Hz same-state test, 24 low-impact-plane spark bounces in a purely artistic simulation, 28 settled stone/wood chips in the ordinary scene-style test, 1,024-particle hard cap under saturation, explicit 32-event burst limit. Full pool + 32 synthetic events averaged 0.045 ms per iteration in this shared cloud CPU test (actual numerical kernel only). No native scene, buffer upload or GPU timings measured.
- Actual **stock Godot 4.8 reference** (different RNG, not native bit parity): 24,474 checks passed. Actual tagged PhysicsMaterial, 50 shared two-surface LOD/rotating/scaled nodes with ±Z convention; all **200 marks retained** across 60 update frames, maximum reconstructed origin drift 2.697 μm, basis matches under affine rotation/scale. Explicit 168/200 burst suppressions while marks retained (514 particles in admitted bursts), 40 per mark batch verified actual MultiMesh visible counts, cap eviction, weak target removal, expiry, invalid input, detail-zero mark retention, and five original PCM sample buffers. Synthetic fixture `view.tick()` in the slow script oracle averaged 3.65 ms, peak 80.0 ms on shared cloud/dummy renderer, so **does not meet the 1 ms whole-frame target** and must not serve as production fallback. Native fixed-array/adaptor batching removes the script numeric work, but full linked native manager+view performance is unverified and must be measured. No actual audio listening/recording in this cloud; synthetic ring sample generation verified only.
- Actual stock demo ran 126 frames, five distinct material responses and five retained marks. CPU raster used actual recorded mesh vertices and manager/View MultiMesh transforms; no generated concept art, no independent re-simulation. Diagnostic film silent. Native archive warning-free against pinned headers, ClassDB linked execution and actual GPU output pending.
- Core simulation uses bounded arrays, no work proportional to scene mesh size, no scene physics query, no workers needed for the measured standalone kernel. Buffer assembly/mark world transforms and GPU upload are bounded but not native-timed. Test crowded native with 200 marks and 1,024 particles, tune update frequency/detail before use. No claim of game-PC performance or photo realism.

## Reproduce

```bash
# module directory
c++ -O2 -std=c++17 -Wall -Wextra tests/core_test.cpp -o /tmp/impact_core && /tmp/impact_core
# Built Mathdot (linked native tests pending)
GODOT --headless --path demo --script res://test_impacts.gd
GODOT --path demo --rendering-method forward_plus --rendering-driver vulkan
GODOT --path demo --rendering-method forward_plus --rendering-driver d3d12
# Explicit stock reference only:
godot --headless --path demo --script res://test_impacts.gd -- --reference
godot --headless --path demo --fixed-fps 60 --max-fps 60 -- --reference --mute --once --record=/tmp/impact-poses
python visual/film.py /tmp/impact-poses visual/images
```

Press play in the demo; event fires once at 0.18s, two props subsequently rotate. Add `--once` for fixed test and `--mute` to omit audio. For diagnostic reproduction from included archive, unpack `visual/records.zip` into a folder, then invoke `film.py`. Compare real native Forward+ renders with the unmodified props and same camera at actual 1080p/close, inspect temporal clipping, material classification, motion adhesion, shader emissions, audio loudness, crowded real skin and texture quality. Geometry-only dent and rig attachment constraints remain open; no prior module change and no merging recommended solely from the diagnostic film.
