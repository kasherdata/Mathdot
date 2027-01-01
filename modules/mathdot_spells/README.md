# Mathdot SpellFX3D — order 15 implementation candidate

**Native Forward+ graphical rendering and linked native execution were not run.** The checked sheets below are explicitly CPU diagnostics from actual stock Godot 4.8 headless mesh arrays and live light state. They are not screenshots from the native shader. Vulkan/D3D12 acceptance, look development, transparent overlaps and integrated GPU cost are pending.

## Use
Enable the isolated module using the usual SCons module discovery. Native `MathdotSpellFX3D` is a timing/light node with inspector-exposed tint, peak energy, radius, shadow opt-in, quality and manual time. Its hidden light is allocated by `prepare_light()` or lazily at the first start. It never starts automatically. The authored GDScript scene adapter is `demo/spell_fx.gd`; copy it and its mesh/shader dependencies into a game, create a Node3D with the script, select kind and quality, then call `prepare()` during loading and `start_spell(seed,gather,release,hit,fade)` when desired. For deterministic playtests pass true as the last argument and use `advance_seconds(dt)`. Stop cancels immediately. Valid phase lengths must be positive; durations are bounded in the native core. Gameplay, damage, targeting and collision remain the caller's responsibility. Change preset/quality by preparing a new node; do not edit settings in an active effect.

Twelve presets:
- Shockwave: expanding rings and optional thin world-space refractive shell.
- Ward: sphere, rings, directional impact shader.
- Prism beam: concentric depth geometry, authored local -Z or +Z orientation.
- Arcane orb: layered globe and orbit rings.
- Rune seal: ground rings and individual glyph-like segments.
- Shadow portal: layered dark disk/frame; no scene teleport.
- Soul wisps, blood motes, poison motes: decorative colored depth meshes with independent GPU displacement, no biological fluids/gas simulation.
- Ice bloom: stylized crystalline hexagonal spikes grow and separate in the fade.
- Stone surge: rock-like protrusions, stylized emergence.
- Holy light: white light, ring and column fragments.

All use actual OmniLight3D nodes. White is genuinely white. Smooth seed-dependent flicker modulates a continuous gather/release/impact/fade envelope. The corresponding world geometry is GPU-deformed and fades together with the light. Same preset/quality shares the cached mesh; each instance gets separate materials and light. Quality 0 has a reduced mesh budget, disables shock refraction; quality 1/2 increases detail. Optional shadows are only at quality 2; the game must assign low quality to crowd spells. There is no automatic distance-based quality or global light-budget manager. One light per active spell is deliberately retained at low quality. Set quality before preparing the node. There is no work when the module is unused. Prepared inactive fixtures stop processing and hide their lights. Mesh construction belongs to level-load time, not the runtime frame; test the caller's load time separately.

Shader shell uses opaque screen copy and bounded UV displacement; transparent spells cannot themselves appear in that copy, and cross-object edge/refraction behavior requires actual Forward+ inspection. This is not a volume renderer, physically based refraction, real shatter physics or a replacement for authored VFX. The quality levels vary counts, not imported mesh LODs. No engine shared shaders, fire, gas or trail modules were edited.

## Reproduction
From demo:
```sh
godot --headless --path . -s res://test_spells.gd -- --reference
godot --headless --path . --fixed-fps 60 res://gallery.tscn -- --reference --capture --day
godot --headless --path . --fixed-fps 60 res://gallery.tscn -- --reference --capture --night
godot --headless --path . --fixed-fps 60 res://gallery.tscn -- --reference --capture --dungeon
```
The reference is explicitly selected only for stock engine testing; if native class exists the adapter prefers it. Repeat without --reference on a linked Mathdot build. For actual graphics, open gallery with renderer Forward+ and choose --day/--night/--dungeon, --kind=0 to 11, --close for 3m; default single-kind camera is nominal 14m, and --shadows is optional. The beam camera is oblique rather than end-on. Inspect gather/release/hit/fade, overlaps, shadow lighting and camera movement, and compare with ordinary built-in particles/mesh + OmniLight3D. For 50 simultaneous active effects benchmark GPU and capture real frame times, not the CPU update loop.

Standalone C++ test: `c++ -std=c++17 -O2 tests/timing_test.cpp -o /tmp/spell_timing && /tmp/spell_timing`. Native module translation units compiled against the pinned base engine headers; static archive created, but linked executable not run. Stock official 4.8 headless native objects (reference scripts + actual scene-node lights): **4,611 checks, 0 failures**; 12 kinds ×3 quality levels plus shared mesh/independent material/independent stop, opposite local Z under a nonuniformly scaled parent, and 50 active lights. The timing core ran 912,000 checks, max phase-boundary light change 8.89656e-7. Measured cloud CPU timing-core batch 1/10/50: 0.000050965/0.000458935/0.00242751 ms. Stock actual 50-node manual update measured mean 0.191775 ms, peak 0.379 ms over 80 updates; excludes GPU/driver cost and is not a full game frame. Times measured on cloud only. No PC used. Stock script and gallery parse/run passed; native shader compilation still pending.

## Visual diagnostic 
The original NASA [schlieren photograph and explanation](https://www.nasa.gov/aeronautics/award-winning-nasa-camera-revolutionizes-how-we-see-the-invisible/) was inspected: thin, faint dark/bright wave boundaries are a better reference for shock distortion than a neon opaque bubble. The shell is therefore rim-limited and screen displacement small; no assertion that our unrun renderer looks like the photo. [USGS ice information](https://www.usgs.gov/faqs/glacier-ice-a-type-rock?items_per_page=6&page=1) motivates sixfold crystalline sections, not physically modeled crystal growth. [Godot 4.8 screen-reading](https://docs.godotengine.org/en/4.8/tutorials/shaders/screen-reading_shaders.html) and [spatial shader reference](https://docs.godotengine.org/en/4.8/tutorials/shaders/shader_reference/spatial_shader.html) define public shader behavior. All code and geometry authored here; no third-party asset/code bundled, no reference photo reproduced.

These diagnostic sheets were derived from headless capture of actual geometry and light state at 0.63 seconds, with approximate point-light projection, painter triangles and analytic vertex deformation. They do not compute glow, native shadows or screen refraction, and are not final visual evidence. I inspected the dungeon sheets at 14m and close; shape and colored pools read clearly, but motes still resemble plain beads and the portal is flat, not a polished volumetric production look. A beam seen end-on was unclear; the diagnostic and single-kind camera now show it obliquely. Lighting proxy is not a calibrated photometric or native comparator. CPU visual reproducibility: `python visual/film.py <Godot user-data directory> visual` (NumPy/Pillow installed separately; not shipped). 
![Day 14m CPU diagnostic](visual/day_14m.jpg)
![Night 14m CPU diagnostic](visual/night_14m.jpg)
![Dungeon 14m CPU diagnostic](visual/dungeon_14m.jpg)
![Dungeon 3m CPU diagnostic](visual/dungeon_3m.jpg)
![Selected dungeon phases CPU diagnostic](visual/dungeon_timeline.jpg)

Commit scope exclusively modules/mathdot_spells. Base a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c. No engine-main changes, no external assets and no separate research claim.
