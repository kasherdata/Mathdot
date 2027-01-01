# Mathdot Character Marks (opt-in)

Mud, dust, water, soot and blood that stay on their spot of a moving character. Nothing changes in a scene that doesn't use the receiver.

![Before and after](pictures/before-after.jpg)
![With the talk skin](pictures/talk-new-skin.jpg)
![Water, dust, soot; dried mud and blood](pictures/kinds.jpg)

## Reviewed and repaired on top of 556130d5

Built into the full editor on Linux and drawn with Forward+ on software Vulkan, on a skinned 6,500 vertex character (Microsoft Rocketbox, MIT, not included), running and talking. Not run on Windows, Direct3D 12 or a real graphics card yet; no time is claimed.

- **Look.** Marks were smooth airbrushed patches. Now mud has lumps, a thin smear and a ragged edge and dries from dark to pale; blood is thin and glossy, soaks into cloth, runs down skin and dries brown; soot and dust are soft clouds; water darkens cloth and beads on skin, and dries in patches. Detail finer than a pixel fades out.
- **Any material.** `attach()` refused a mesh unless every material contained the include. Now such meshes get `character_marks_overlay.gdshader` as `material_overlay`: no material is changed or copied, an overlay that was already there is kept, and the second draw exists only while there are marks. It is drawn after skin scattering, so blood stays sharp on skin. If all materials contain the include, they draw the marks themselves, without a second draw.
- **Faces.** Meshes with blend shapes were refused. They are kept now, and marks follow them; only the search for the struck triangle ignores them (an offset of a few millimetres on an open mouth).
- **Shape.** Marks were cut off at noses and folds (depth 0.24 of the radius). They reach 0.7 deep now, and the far side stays clean because surfaces facing away are left out.
- **New settings on the receiver:** `fresh_half_life`, `surface_absorbency` (0 skin or metal, 1 cloth; set it before `attach()`), `overlay_skip_surfaces`.

Limits: cut-out and transparent surfaces (hair cards) get no marks through the overlay, so their hair stays clean; list such surfaces in `overlay_skip_surfaces` if they use a ShaderMaterial. A water line is stored per vertex, so it is as fine as the mesh. With skin scattering on one material for the whole head, use the overlay instead of the include, or the marks blur with the skin. The struck triangle must lie within the radius of the given point.

On a PC (from this folder; times need a real graphics card):

    GODOT --headless --path demo --script res://test_character_marks.gd
    GODOT --path demo --rendering-driver d3d12 --script res://time_marks.gd
    GODOT --path demo --rendering-driver d3d12 --script res://time_marks.gd -- --overlay
    GODOT --path demo --rendering-driver d3d12 --script res://time_marks.gd -- --overlay --close

The scripts for the pictures are in `mathdot/checks/character-marks/`.

The rest is Dots' original text; where it differs, the part above holds.

 
**Validation status: graphical demo screenshots and compiled-class runtime are not available from this cloud.** The two native C++ translation units compiled warning-free and formed a static archive against the Mathdot source headers. The official Godot 4.8 stock build ran the actual receiver, shader-language parser, source mesh preparation and a deliberately slow GDScript reference implementation of the native geometry. Xvfb and Mesa Vulkan driver packages were downloaded and extracted; Xvfb was denied its local/unix display sockets, so no Forward+ picture, hardware timing, D3D12 run or full Mathdot executable run is claimed. The reference demo did execute the splash and soak jobs headlessly. See the validation section.

## Feature
Mud, dust, water, soot and stylized blood marks on an opted-in material remain in the unposed mesh's local coordinate system rather than screen, world or shared UV space. Water immersion is different: a captured current world-height test writes one wetness byte per prepared vertex, which remains attached to that vertex as the character moves. Both are editable, bounded, and independent for each receiver.

A module build exposes the native `MathdotCharacterMarkGeometry` class. The provided receiver `demo/character_marks.gd` schedules its geometry operations and binds the authored shader include. No source material, engine default or existing skin, hair or cloth shader is changed.

## Setup in an ordinary project
1. Copy `demo/character_mark_data.gd`, `demo/character_marks.gd`, `demo/character_marks.gdshaderinc`, `demo/character_marks_overlay.gdshader`, and `demo/geometry_reference.gd` next to each other in the project. The last file is a stock-only test oracle referenced by the scripts, **not a recommended gameplay fallback**. Mathdot is required by default.
2. Offline or in an editor/loading tool, prepare an ordinary triangle ArrayMesh that has a free CUSTOM3 channel. It creates a new mesh resource, does not modify the original, keeps all surface materials/names, LOD index buffers, normals, UVs, skin weights, custom0–2 and shadow mesh. Save the preparation resource so this work is not performed in gameplay:

    const Data = preload("res://character_mark_data.gd")
    var prepared = Data.new()
    if not prepared.prepare(mesh_instance.mesh):
        push_error(prepared.last_error)
        return
    ResourceSaver.save(prepared, "res://my_character_marks.res")

3. Optional: opt each active ShaderMaterial into the include. This can be done as part of authoring the material; source shaders are not rewritten. Exact shader call shape:

    shader_type spatial;
    #include "res://character_marks.gdshaderinc"
    void vertex() {
        md_cm_rest = CUSTOM3.xyz;
        md_cm_soak = md_cm_soak_at_vertex(CUSTOM3);
        // existing vertex code, if any
    }
    void fragment() {
        vec3 normal = NORMAL;
        vec3 c = vec3(0.65, 0.54, 0.4); // existing albedo
        float r = 0.6;                    // existing roughness
        vec3 n = vec3(0.5, 0.5, 1.0);    // existing tangent-space normal map [0,1]
        float wet;
        md_cm_apply(VERTEX, normal, c, r, n, wet);
        NORMAL = normal; ALBEDO = c; ROUGHNESS = r; NORMAL_MAP = n;
    }

   Skip this step for materials that should stay as they are: the overlay draws the marks over them.

4. Assign `prepared.mesh` to the MeshInstance3D (keep its Skin, Skeleton path, transform, material overrides). Add one receiver node per mesh during loading, not on each hit. Call `receiver.attach(mesh_instance, prepared)`. It first validates every active material and all resources, then duplicates each distinct ShaderMaterial once for that receiver. All shared original materials and other instances remain unchanged. Call receiver.detach() to restore the preceding instance overrides (only if still owned), or when unloading a character. A rigid weapon/armor mesh can also have a receiver (zero skin weights); one character with separate meshes can have several independent receivers.

    const Marks = preload("res://character_marks.gd")
    var receiver = Marks.new()
    add_child(receiver)
    if not receiver.attach(mesh_instance, prepared):
        push_error(receiver.last_error)
        return
    receiver.mark_result.connect(func(id, accepted, reason):
        if not accepted: print(reason))

    # Incoming direction points toward the surface; positive returned request ID
    # is QUEUED, not completed, and -1 is immediate refusal with last_error.
    receiver.add_splash(hit_position, 0.20, projectile_direction, Marks.Kind.MUD)
    receiver.soak_below(world_water_height)
    receiver.dry(0.5)  # removes 50% of current water only
    receiver.wash(1.0) # removes all marks/wetness and cancels earlier queued work

The game dispatches a splash to the intended mesh(es), e.g. attached clothes and equipment actually intersecting the event. This module does not discover a character roster, game hitboxes or occlusion automatically.

## Geometry and timing behavior
- The CPU snapshot contains bind transforms corresponding to the displayed skin and world transform at event submission. For dummy/headless tests only, if skin transforms are not available from the renderer, the equivalent CPU skin-bind math is used for a rig without active SkeletonModifier3D nodes. Actual modifiers and physics interpolation alignment still need rendering validation.
- Worker skinning uses up to eight weights per vertex, matching Godot's linear transform blend and preserving the residual rest contribution. The worker finds the closest front-facing triangle inside the radius and converts the hit barycentrically to that triangle in rest space. The ellipsoid's tangent metric is transformed from the posed triangle to rest, so nonuniform transforms and rig rotations do not simply produce the wrong size. Its short depth axis avoids ordinary opposite-side spill. The transform's local normal extension is an approximation, not volumetric occlusion.
- Shader evaluating each mark's rest-space ellipsoid (up to 12), directional/aspect shape, static edge grain, kind-specific tint/roughness, water darkening and modest tangent-space normal bump makes the marks independent of mirrored/overlapping UVs on different geometry. Identically positioned or tightly layered rest surfaces and surfaces folded near one another are not separable by this spatial representation; bind separate receivers/materials for such layers. Large deformation far from the struck triangle can stretch the mark with the mesh.
- Soak evaluates the actual captured posed vertex world Y, blends with previous wetness retained after drying, and stores R8 indexed by CUSTOM3.w. LODs use the same vertex arrays, so vertex IDs are stable. Wet boundaries interpolate between vertex samples; coarse triangles make the line coarse. Water fades with configurable half-life, edited by dry/wash. Nonwater marks persist until washed, or the oldest is replaced by a new accepted mark at 12.
- Every receiver has one outstanding worker plus imminent requests (eight total maximum). The global Godot worker pool limits concurrency. Geometry work and per-vertex wet calculation occur on those workers, not in process callbacks. Deferred result application is capped at four completions per engine frame across receiver instances; a 0.75 ms soft budget avoids starting further completions after that elapsed time. A single texture upload is still engine/render dependent and not guaranteed below 1 ms. Maximum prepared mesh is 250,000 vertices and 500,000 triangles; wet texture <=250 KB R8 plus row padding. The 250k cap explicitly refuses oversized meshes at preparation. Each character snapshot is capped at 512 binds. Offline preparation and initial material/texture allocation are loading/editor tasks.
- Per-character material payload includes four arrays of 12 vec4s (~768 logical bytes); shader iterates only active marks, with at most one vertex wet texture read while wet. No per-pixel texture read in the mark loop. No renderer hooks or per-frame CPU skinning. Time updates while drying are 8Hz at staggered phases; no active processing while idle dry with no queued work. Actual GPU shader time and full real-character CPU cost are unmeasured.
- Worker failures and request cancellations report `mark_result(id,false,reason)`. Queue/full/invalid/unsupported input returns -1 and `last_error`; no silent failure. New accepted marks evict oldest at capacity. Worker math cannot infer translucent layers, blend shape animation, arbitrary shader vertex displacement, non-triangle input, or occupied CUSTOM3; unsupported preparation refuses explicitly. No collision implementation or automatic physical blood/mud generation is included.

## Demo and tests
Original fully clothed procedural humanoid, two skinned surfaces, mirrored UV layout, one comparison character sharing the same original source materials. Left character runs and receives mud from the left, enters knee-high water, then leaves and dries while mud remains. Default camera is approximately 14 meters, 40° FOV. `--close` gives a close-up. Actual Godot script calls are the same on the native and stock reference paths.

From the repo root, build Mathdot normally with the additional module enabled. No shared engine source change needed.

    GODOT --headless --path modules/mathdot_character_marks/demo --script res://test_character_marks.gd

    GODOT --path modules/mathdot_character_marks/demo --rendering-method forward_plus --rendering-driver vulkan

    GODOT --path modules/mathdot_character_marks/demo --rendering-method forward_plus --rendering-driver d3d12

For each non-headless driver, create an output directory and pass `-- --shots=/absolute/output` (also `--close` if desired). The demo saves its actual viewport at splash, wading and drying frames then exits. Do not compare different cameras. Use actual game camera screenshots and same clean control. Cloud run currently lacks screenshots; these commands are the reproducible capture fixture.

Reference-only fallback (stock Godot 4.8, intentionally not counted as native acceptance):

    godot --headless --path modules/mathdot_character_marks/demo --script res://test_character_marks.gd -- --reference
    godot --headless --path modules/mathdot_character_marks/demo --fixed-fps 60 --max-fps 60 -- --reference --once

### Evidence, limits, follow-up
- Linux direct compile and archive: both native translation units compiled with GNU++17, `-Wall -Wextra -Wshadow`, no diagnostics. This is not an engine link/runtime.
- Actual official Godot 4.8 dummy backend run with script reference: 526 assertions, 0 failures, including 121 poses of the same marked point, mirrored UV/LOD/surface preservation, scaled world transform, eight weights, error/refusal, 50 immutable worker jobs (~2970 vertices per character), and 30 simultaneous receivers each carrying separate marks and wet maps, no shared-material mutation, wash/dry. Measured receiver submission 0.498 ms for 30 on that run, 50 script worker jobs 551.984 ms wall latency (enqueue 1.982 ms total); not native/driver/GPU time. The shader-language parser and headless test ran without reported errors after explicit receiver detachment and fixture mesh release; no claim of error-free graphical launch.
- Demo headless reference logged success for splash and immersion (two accepted worker results). No image readback or real rendering measured.
- Xvfb with official extracted packages failed to bind local/unix display sockets. It could not initialize an X11 display for the Forward+ stock-engine test. No fake image or CPU drawing substitute.
- Next run the actual compiled Mathdot class native fixture, screenshot both drivers, compare clean vs dirty at real camera distance, and stress 30/50 production characters with multi-surface LOD assets, shared materials, moving rigs and realistic transforms. Measure CPU main thread enqueue/result/upload separately from worker and GPU times. Test linear skinning vs actual displayed bone transforms after modifiers and interpolation. No speed/quality claims without this.
