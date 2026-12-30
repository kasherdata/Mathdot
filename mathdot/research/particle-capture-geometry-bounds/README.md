# GPU particle visibility capture: actual mesh geometry versus origin-only heuristic

Research-only at Mathdot 80acbce3de5f80060be41e9946275293a84d410a. Native official Godot 4.8.stable.official.6b1d9928d synthetic Mesh/Transform3D geometry receipt, source-exact logical capture model in CPU double. **No hardware GPU capture, renderer culling execution, actual particle simulation, matching Mathdot executable, PC or game changes.** The native fixture builds and reads actual meshes/transforms and material parameters; its particle transform arrays are synthetic possible input, not observed GPU buffer data. Separate problems below, not previous Sprite3D or occluder topology.

## Why this matters and exact source chain

The `GPUParticles3D.capture_aabb()` method is documented as the bounding box containing all active particles of the current frame. Editor `Generate Visibility AABB` samples it, merges snapshots, and writes `visibility_aabb`. Visibility AABB controls culling/simulation, including particle collisions/attraction; a persistent geometric underbound can make effects disappear or fail to interact when the assumed box leaves the view. Repeatedly merging the same underbound cannot repair a static missing mesh offset/scale. An undersized captured box is not itself an observed disappearing effect.

All source files below exact same blob at current Mathdot base and upstream official 6b1d9928, except the material generator which has identical pertinent blocks.
- `scene/3d/gpu_particles_3d.cpp` `5f49a3d326b2ebe7e8c21ea71428189172ffc37b`, 458–459 forwards capture to RenderingServer, 144–146 sets actual custom particle AABB.
- `editor/scene/3d/particles_3d_editor_plugin.cpp` `32f6288576b05002d0ae27c7b7980fb84d2170e1`, 47–86 samples/merges capture and writes visibility_aabb through undo/redo.
- `doc/classes/GPUParticles3D.xml` `028bd8db4b8c1bb28b91f60593bf4eaf764fcf8e`, 16–19 defines active particle box, 183–186 defines visibility/collision/attraction and culling symptoms, suggests editor tool or grow by code.
- RD `servers/rendering/renderer_rd/storage_rd/particles_storage.cpp` `7a401bfec9ffa49dcd7b467ded7d61229a99438e`, 657–705: read simulation buffer, conditionally include translation values xform[12..14], inverse emission transform for positions if global coordinates, pad resulting origin box by the **single longest mesh dimension** across draw passes. None of the linear transform or mesh offset enters bound calculation. Lines708–713 use custom box for particle bounds.
- GLES `drivers/gles3/storage/particles_storage.cpp` `f43d878d70353635c81805c693bdaa62faa8dc8a`, 408–458 same heuristic on render instance data, translation values xform[3,7,11], and optional sort buffer explicitly may be 2 frames old. Line433 tests **xform[0] > 0.0**, claiming zero scale means inactive. It is a signed matrix element, not a scale magnitude. Lines461–465 custom particle AABB.
- GLES `drivers/gles3/shaders/particles_copy.glsl` `05f93d9cea54eb09f48aa57570ecb2d1047dfb08`, 59–72: inactive instance gets zero linear matrix and sentinel -FLT_MAX translation; actual activity is explicit active flag bit0 (numeric one). Active transform is transposed from packed rows and re-transposed for output at end. ALIGN_DISABLED preserves transform. Therefore valid 120°/180° positive-scale rotations with first signed matrix element negative are falsely excluded by C++ capture. The current readback on compatibility uses copied render transforms, not the raw active-flag buffer.
- RD `servers/rendering/renderer_rd/shaders/particles_copy.glsl` `a7dcd7bec3f27f6184a446a1ba4ae445fdb7f720`, 162–175 uses active OR trailed flag, align disabled preserves transform; 310–314 applies remainder/trail bind pose. The RD source capture reads simulation data before those adjustments. `servers/rendering/renderer_rd/shaders/particles.glsl` `20aa6c2084549faa91bf5ae07b73387880d1656e`, 92–101 flags include active1, started2, trailed4 and higher frame/cycle bits; 674–676 toggles only active bit. C++ storage struct at `servers/rendering/renderer_rd/storage_rd/particles_storage.h` blob `b95b756af52aefcf5352d22c48bab36753a38265`, 66–73, calls the uint32 field `active` and capture uses truthiness of whole uint32, not render flag mask. This can also overinclude stale inactive positions whose cycle bits survive, an overbound/efficiency issue, **not an additional false omission** in the no-trail model.
- `scene/resources/particle_process_material.cpp` current `39f0a6833f31c7fc8fcd45577d8e3c8e4d1a3ff9`, 695–699 samples authored scale, 1320–1331 applies scale to TRANSFORM basis; identical blocks upstream `de5236ee903d21e34618d014c6e424d2dcd5a925` at 643–647 and 1249–1260. Native material readback accepts fixed scale5 and fixed angle180, not empirical GPU transform output.

## Isolate two false-omission problems

1. Even a single active particle with identity basis and local mesh AABB offset from origin can lie entirely outside the heuristic. An ordinary centered box scale 5 also exceeds pad by its dimension. Nonlocal emitter inverse maps positions but not linear extents, introducing another case.
2. GLES signed first matrix component is not active state. Independent test uses only a centered unit mesh and positive-scale true rotation with fixed center; no scale or offset dependency. Existing padding is perfectly ample if both origin locations included, so this isolates active selection.

## Native geometry receipt and CPU source model

`qa.gd` builds actual native BoxMesh→ArrayMesh, translating native vertex positions where required; actual `get_aabb`, native transform matrices, `Transform3D * AABB`, and transformed vertices used in native-results.json. 11 snapshots. Hypothetical represented transforms enter source-exact *logical* capture screen (CPU double, not native capture). Error = largest coordinate by which any native transformed vertex lies outside model capture box.

| Native geometry witness | RD-modeled escape | GLES-modeled escape |
|---|---:|---:|
| Centered 2m cube, unit |0|0|
| Same cube offset +12m local x (true x11..13, model x-2..2) |11|11|
| Centered cube scale5 x (true x-5..5) |3|3|
| Rotated shifted scaled box |33.203|33.203|
| Global emitter inverse x0.5, 5× particle x scale |8|8|
| Three draw passes (mixed local centers) |15.627|15.627|
| Two unit particles, rotated180° at x30 |0|29|
| Two unit particles, rotated120° at x30 |0|29.366|
| Only rotated180° particle at x30 |0|29|
| Small-scale rotated center |0|0|
| Inactive historical cycle flags with active origin control |0|0 (RD modeled volume grossly overgrown)|

No sub-frame velocity, trails, alignment, or arbitrary draw vertex shader in model.

## Mathematical correction candidate / work controls

For local draw-pass box center c and half-extent h; actual particle affine transform x→A x+t, its transformed box has center t+A c and half-extent |A|h. The latter is componentwise magnitude matrix times h. This is exact support for box under any linear transform, before finite arithmetic. For global particles compose the actual inverse emission transform with the full particle transform, not only origins. Merge over visible particles and draw passes. Existing engine Transform3D.xform(AABB) is the standard strong baseline, no new theorem claimed.

- Strong narrow path uses exact transform of each mesh box per particle, O(N·P) (P draw passes).
- Pre-union meshes in local coords and transform once per particle O(N+P), conservatively covers all passes with possible overbound if pass locations separate. Exact single pass.
- Very cheap scalar authored-envelope alternative: max local box-corner distance R, max Frobenius norm K of applicable particle basis, then union origin positions grown by K R. Sound in exact arithmetic by ||A p||₂≤||A||F||p||₂, but can inflate heavily; for orthogonal axes with represented scale known use tighter max ||basis column||, still loose relative to per-axis. Need actual allowed lifetime transform bounds, not only one snapshot.
- Selection first: in GLES use correct explicit active flag or exact verified inactive sentinel semantics from render copy, not arbitrary first matrix component or sign. In RD use actual render active OR trailed semantics (not raw truthiness); trails separately unimplemented here. Avoid false positives from historical flags, and keep active zero/sheared transforms explicitly handled.
- Must include actual post-copy transform (alignment mode, trail bind/remainder, custom draw shader displacement if contract supplies bound). RD raw simulation matrix not a universal final draw geometry substitute. GLES sort buffer latency and editor finite-duration sampling mean no method based on a finite capture promises all future lifetime geometry. Authored visibility AABB remains available.
- Native receipt comparing CPU-double transform-box models against actual native represented transformed vertices found tiny maximum escape 1.1325e−6 units (native arithmetic differs). Thus exact mathematics alone is not a production binary32 guard. Compute/round outward conservatively in target precision, with finite range check and actual operation/rounding error bound; reject unsupported nonfinite inputs, not fixed universal epsilon.

## 12,000 modeled snapshots (six families, positive scales/rotations)

Each uses three active particles, exact reference union of individual transformed draw-pass boxes. GPU not used. Counts are geometric contradictions in the model, not observed game incidence.

| Family | RD escapes | GLES escapes |
|---|---:|---:|
| center/unit |0/2000|1698/2000|
| offset/unit |1999/2000|2000/2000|
| center/scaled |2000/2000|2000/2000|
| offset/scaled |2000/2000|2000/2000|
| multi-pass |2000/2000|2000/2000|
| 180° mixed, distant rotated particle |0/2000|2000/2000|

Totals 7,999/12,000 RD and 11,698/12,000 GLES; all three alternatives zero escapes >1e-9 in **double synthetic** sweep. Exact per-pass boxes equal reference; pre-union average volume ratio 1.239× only multipass, 1× elsewhere. Radial Frobenius envelope average ratio 2.17× centered units, 79.08× offset units, 248.18× offset scaled, 12.52× multi-pass. Not recommend globally. Existing model may have bigger volume yet still miss the correct position. No efficiency benchmark or native backend readback measured.

## Future exact native/GPU acceptance

Matched build with real renderer, deterministic particles (no alignment/trails/interpolation/custom vertex), fixed transforms and lifetime, compare actual `capture_aabb()` and editor-generated merged visibility against transformed drawable and render images using an ample fixed visibility reference. Both RD and Compatibility, all above fixtures, no particles/zero scale/90°/120°/180°, active/started/cycle/trail, sorting/remainder/local-global transforms. Then inspect aligned, trailed and velocity-interpolated variants separately; include multiple passes, actual occlusion/culling and collision fixtures, measure editor readback and draw impact. No integration or default change before those checks.

Reproduce cloud geometry: `godot --headless --path . --script qa.gd` then save JSON line as native-results.json; `node geometry-model.cjs`. Native geometry receipt and model outputs included, no game assets.
