# Mathdot Hair Motion — opt-in tested prototype

Decorative hair ribbons/locks and flexible tassel/plume guides, simulated independently of gameplay. Original GDScript implementation, no native renderer or engine changes. Disabled by default; no mesh or per-frame simulation while disabled at creation.

## Authoring
Try the demo project, or copy demo/addons/mathdot_hair_motion into a disposable Godot 4.8 project. Enable the plugin and select a Path3D or **single regular root-to-tip UV-row card**, Project > Tools > Mathdot: extract hair guide. Path is sampled at equal arc intervals; UV card extractor sorts v rows and averages unique positions. Source is left unchanged. The tool creates a new guide; enable it explicitly, set radius/width, material, gravity, wind, shape spring and head/neck/shoulder capsule proxies to fit your character. Generate a tapered ribbon or six-sided rounded strand with transported transverse frame. Original card topology/UV/material not reproduced automatically; the preview generates new geometry. Does not automatically parse arbitrary overlapping hair cards, skinned hair assets, complex styles, feather/jewelry/accessory rigid bodies or existing groom formats. Designer can hide source explicitly when replacement is satisfactory. Author in a rigid unit-scale local pose; non-unit/mirrored scale refused. Capsule bodies are local to the parent.

120 Hz fixed steps interpolate authoritative source transform; damped Verlet-like integration, distance constraints and capsule projection, with guide springs to retain the authored hairstyle. Teleports or large dt reset. The margin is conservative for typical segment stretching but is NOT a continuous collision guarantee, and scalp root attachment can overlap skin naturally. No inter-strand collision; no mesh-to-mesh contact certification. Optional distant static card range is OFF by default; tested zero extra solver ticks while far, not seamless motion. Expensive CPU mesh rebuild per strand; a native solver/worker batching and GPU deformation are needed for many characters.

```sh
godot --headless --path demo -s res://test_motion.gd
godot --headless --path demo -s res://test_guide.gd
godot --path demo --rendering-method forward_plus
# Actual mesh export and CPU render:
godot --headless --path demo -- --export
blender -b -t 4 -P demo/render_comparison.py
python demo/make_comparison.py
```

## Actual measured evidence
Stock Godot 4.8 headless, five 14-point authored hair curves, sprint 6 m, stop, full mannequin roll, settle, teleport. Compared same trajectory at 30 and 120 Hz (120 Hz samples at every step, 30 Hz samples at frame boundaries). 1,328,330 actual assertions, zero failures, no sampled centerline entered head/neck/shoulder proxy at nine segment samples; minimum positive clearance 1.376 mm at scalp root. Maximum length error 4.70%, 30/120 world position RMS 0.491 mm, max 2.178 mm. These are sampled synthetic capsule tests, not proof of full-width hair mesh continuous clearance on an actual humanoid. Fifteen additional native stock-script checks: UV-row dedup/centroid, curve extraction, actual generated ribbon and 6-sided strands, source unchanged, disabled and distant no solver ticks. 

Cloud CPU solver-only timing per 120 Hz tick: 1 strand 0.364 ms, 10 strands 2.52 ms, 50 strands 13.35 ms. Prior unoptimized 50-strand run 20.27 ms; broad phase/pose cache improved but remains too expensive for large grooms. No total frame/GPU timing, 50 strands are not 50 characters. Recommend limited accent use, not production hair defaults; native acceleration needed.

`visual/sprint_stop.jpg` and `visual/roll_settle.jpg`: actual exported Godot generated guides/tapered strand meshes on a deliberately simple mannequin, CPU Blender Cycles 480×360 per view, 24 samples; static guide baseline left, simulated right. During roll the free tips swing with gravity rather than remaining attached rigidly to body orientation; after settling the lock tends downward rather than keeping its authored bend. Geometry looks like stylized separated locks, not a photoreal groom; no strand texture, scalp shading, full body or native/GPU render acceptance. No PC testing. Long hair quality on real game meshes, non-sampled contact, production performance, editor click/undo and visible seamless LOD remain open. 

Mathematical background: Müller, Heidelberger, Hennix and Ratcliff, [Position based dynamics (2007)](https://doi.org/10.1016/j.jvcir.2007.01.005). Original implementation, no third-party source or assets.
