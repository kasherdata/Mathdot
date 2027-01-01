# Mathdot Crowd 3D — opt-in visual pedestrian populations

**No linked native Godot or Forward+ graphical runtime was available in this cloud.** The earlier Xvfb display-socket restriction remains. The actual stock Godot scene runs the deliberately selected independent GDScript oracle, including the original skinned character mesh, real MultiMesh vertex-animation texture (VAT) resources, editor layout tool and a read-only evaluated-pose recorder. The pictures below are CPU projections of the actual scene's recorded character poses and texture vertices, **not Godot screenshots**, PBR lighting, or claimed GPU results. Native C++ compilation and exact standalone core tests are separate evidence.

![Actual game-distance recorded crowd, 14 metres](visual/images/game-14m.jpg)
![Actual close recorded crowd, including full skinned instances](visual/images/close.jpg)
![Wide diagnostic of all 300 recorded actors](visual/images/wide-300.jpg)

[Actual recorded 20 Hz walk sequence (1.5 s)](visual/images/walk-sample.mp4). The full 60-second reference run is tested numerically; the film is a short real contiguous witness with no interpolation or generated frames. The independent CPU projection reconstructs the flat ground/grid and camera and draws the recorded skeletal and atlas vertices, not the scene's buildings, hero mesh, shadows, or native renderer. The wide view is supplementary and deliberately not the gameplay camera. See `visual/film.py` and `visual/audit.py`.

## Use

Add a `MathdotCrowd3D` node to your scene. Configure once at editor/loading time (default autostart is off). This node simulates visual pedestrians only, never adds physics bodies, never edits the hero, and is not an instruction to replace actual gameplay actors. The native node has no per-frame work if it is unused or unconfigured. It has 20 Hz automatic worker updates, inspector population/extent/seed defaults, a manual deterministic test mode, and bulk snapshots. The reference oracle is opt-in **only** and is not a production fallback.

The included `demo/layout.gd` and `addons/mathdot_crowd_layout` form an editor paint tool. Attach layout.gd to a Node3D, enable plugin, select it, choose marker type and weight, arm Paint, then Alt+click the layout's flat local Y=0 plane. Markers are ordinary scene-owned nodes with inspector metadata, undoable with the editor. Types: route waypoint 0, stall lookout 1, conversation group 2, seat 3 (author its actual position), density 4. Density influences the bounded initial weighted lattice sampling; marker weights influence destination choices. These are editor-authored flat-square paths/places, not automatic navmesh routes, building-interior navigation, or terrain finding. Keep solid scenery outside the traversable square or supply a separate game navigation system. Demo stall buildings sit outside the movement boundary; seats are authored, not searched on furniture.

    var m = MathdotCrowd3D.new()
    add_child(m)
    var painted = layout.collect()
    if not m.configure(300, 16.0, 2026, painted.points, painted.kinds, painted.weights):
        push_error("Crowd setup refused; reduce density or fix invalid layout.")
        return
    # Pass the hero's real position and velocity in the solver's local frame:
    m.set_hero(m.to_local(hero.global_position),
               m.global_transform.basis.inverse() * hero.velocity)
    # A game event, not actual combat simulation:
    if not m.alarm(m.to_local(fight_world), 12.0, 7.0):
        push_warning("Crowd alarm refused/busy: retry or coalesce.")

The solver's dimensions are local metres. Uniformly scaled layouts preserve relative separations; nonuniform scaling changes real world density/reach. Markers are converted through the layout transform. Use a uniform scale if interpreting physical clearance in world metres.

Connect `snapshot_changed` to reset a visual interpolation timer. Over the next 0.05 s pass alpha 0→1 to `get_snapshot(alpha)` and `get_render_buffer(camera_local, close_distance, fade_distance, positive_z, alpha)`. This interpolates the old→current swept paths, heading and foot phase; visual movement can lag by one tick and never changes the authoritative hero. The 20 floats per instance are 12 transform + 4 color + 4 custom values. The custom data is phase, integer action plus fractional style, speed blend, and far fraction. Native outputs can be assigned as `MultiMesh.buffer` in one call. The negative-Z convention is default; passing positive_z=true rotates the +Z-authored equivalent by π without changing the path. Test this on the imported rig. Use matching material/asset conventions for both representations.

### Close and batched characters

The fixture demonstrates a finite pool of full `Skeleton3D` instances (eight by default, configurable) sharing one ordinary skinned ArrayMesh and skin bind; other characters remain batched in a MultiMesh of the same mesh's atlas vertices. Near pool assignments are retained until they pass beyond the fade radius; admission ramps the complementary dither weight instead of popping. Native production demo interpolates each displayed frame; the stock oracle records completed snapshots. For dense crowds, keep the pool small and measure native bone update cost. Near close actors use retained world-space stance ankles and bounded purely visual hip support correction; an unreachable target is clamped and measured, never moved to fake a pass. No new terrain/ground IK, no edits to the existing movement module. Foot yaw, shoe geometry and sole rollover remain limitations.

`vat_baker.gd` can bake ordinary ArrayMesh surfaces and supplied mesh-local bone skinning palettes (evaluated bone global transform × inverse bind) offline. It preserves material references, UV/UV2, indices, LOD arrays, and original source bones. Four and eight influences are supported, source packed weights used as represented; transformed normals use the inverse transpose of each palette basis. It uses the spare CUSTOM3 slot for atlas coordinates; occupied slots, missing/invalid skin data, singular matrices and oversized atlases refuse. The script reads pinned Godot 4.8's serialized ArrayMesh LOD byte arrays without writing them (the native LOD getter is not script-bound), decoding 16/32-bit indices. This is not a general animation retargeter or animation importer: record palettes from actual skinned animation before bake, handle mesh/skeleton transforms consistently, no arbitrary blend shapes or shader displacement. The demo VAT shader assumes five equal-length groups (walk, idle/watch, talk, seated, carry), each 48 frames, matching the procedural fixture. Use equivalent palettes for those groups, and set frames accordingly.

The bake returns ordinary ArrayMesh, position/normal ImageTextures, and actual texel payload bytes (two RGBA32F textures, 32 bytes per vertex-frame). On a new far ShaderMaterial per surface, point the shader at these textures and optionally set original albedo texture/color. Advanced source PBR/normal/skin/hair shader adaptation is deliberately not automatic. Near assets use their actual shared materials/animation driver, and should apply compatible complementary fade at the boundary. The fixture's clothing variants are explicitly opt-in shader metadata (CUSTOM2), not required for arbitrary imported materials. No global default or renderer change. Generating atlas resources and importing original animation takes place in the editor/loading, not game frames.

## Mathematical design and measured boundaries

The crowd walks toward seeded weighted destinations, sometimes waits to look at a stall, talks in groups, sits at a seat, carries a basket, flees from a fight and makes its way home before resuming. Seeded initial locations, size/pace/phase and clothing hue/silhouette differ. It is deliberately lightweight local navigation with finite detour samples, inspired by collision-avoidance crowd research but **not** an implementation of reciprocal velocity obstacles. A rotating deterministic visitation order and a 1 m spatial hash find neighbor candidates. Every proposed step is checked against the swept segment of each earlier processed walker, or the starting point of walkers not yet processed. Later steps in turn check earlier accepted segments. For modeled circular bodies, disjoint swept capsules imply their interpolated positions cannot intersect during the step, not just its endpoints. Blocked people wait or choose another goal; they do not teleport through each other. The conservative test can cause jams, especially in very dense groups; the system reports rejected attempts in its core tests. It does not guarantee progress for arbitrary dense barriers.

No collision shape or navigation server obstacle is generated for the crowd. A moving hero's short predicted segment creates a steering preference and an exclusion check; an unavoidable teleport can overlap visual pedestrians without blocking the player. The hero's simulation is never altered. Fight alerts are explicit cosmetic calls. No player authority/network state is stored.

Movement phase advances by measured distance (cycle distance 0.9m × character scale), and walking stance local drift matches that distance on a flat straight path at full speed; curved paths, yaw smoothing, blended slow strides and low LOD may visibly slide. The close rig locks the planted ankle in the local-world frame and shifts only its visual pelvis enough to retain reachable support. The synthetic mannequin is not a production mocap or real human-quality animation. Stance anchors prove ankle motion, not toe/heel geometry; adjacent arms, coat meshes and accessories may overlap despite disjoint body disks. The fixture's sitting pose is authored at the marker, not guaranteed exact furniture fit.

Published context (no source copied): Jur van den Berg, Ming Lin, Dinesh Manocha, [Reciprocal Velocity Obstacles for Real-Time Multi-Agent Navigation](https://gamma-web.iacs.umd.edu/RVO/), ICRA 2008; [Godot 4.8 MultiMesh optimization](https://docs.godotengine.org/en/4.8/tutorials/performance/using_multimesh.html) explains batched vertex textures and packed transform buffers. All module geometry, poses and textures are original procedural fixtures; no game/Unreal code or third-party assets committed.

**Primary real-life photo inspected:** [Busy street scene showing people walking by businesses and street vendors, Library of Congress](https://www.loc.gov/pictures/item/2020636050/) ([viewed reproduction](https://hdl.loc.gov/loc.pnp/ppmsca.69795)). The real photo shows people clustered along shops, people sitting and facing one another, open moving corridors, differing clothing and hats, rather than an evenly scattered march. We revised marker positions to face actual stall edges and a seat, added weighted groups/density, cap and coat silhouettes after looking at the first film. The final scene now shows clusters and diverse silhouettes at 14 m, but the close view still looks stylized and robotic; no claim of realistic human gait, lip-synced conversation, or matching a photo. The photograph is linked only, not committed.

## Reproduction and validation

Build with the module enabled (nothing in shared source touched). Actual native ClassDB and worker/render acceptance still need a linked executable.

    GODOT --headless --path modules/mathdot_crowds/demo --script res://test_native.gd
    GODOT --path modules/mathdot_crowds/demo --rendering-method forward_plus --rendering-driver vulkan
    GODOT --path modules/mathdot_crowds/demo --rendering-method forward_plus --rendering-driver d3d12
    GODOT --headless --path modules/mathdot_crowds/demo --script res://test_assets.gd

Actual stock-only reference:

    godot --headless --path modules/mathdot_crowds/demo --fixed-fps 60 --max-fps 0 -- --reference --once --record=/tmp/crowd.jsonl
    godot --headless --path modules/mathdot_crowds/demo --fixed-fps 60 --max-fps 0 -- --reference --once --short --record-all --record=/tmp/crowd_motion.jsonl
    python modules/mathdot_crowds/visual/audit.py /tmp/crowd.jsonl
    python modules/mathdot_crowds/visual/film.py /tmp/crowd_motion.jsonl /tmp/crowd_frames --start 60 --limit 30
    ffmpeg -framerate 20 -i /tmp/crowd_frames/%04d.jpg -c:v libx264 -pix_fmt yuv420p /tmp/crowd.mp4

Add `--close` to the viewer for reconstructed close camera or `--wide` for entire diagnostic square. The recorder keeps actual evaluated fixture transforms and VAT data, not protected assets. The screenshot and motion film were visually inspected at game/close distances. The fixture's shell geometry and wardrobe are deliberately simple, not realistic assets.

Standalone exact native numeric core from module directory:

    g++ -O3 -std=c++17 -Wall -Wextra tests/core_test.cpp -o crowd_test
    ./crowd_test

The original core and actual headless reference tests used separate implementations and seeds, so do not infer native runtime correctness solely from the reference. See test logs for exact measured values. The cloud CPU is not Asad's gaming PC; the asynchronous core is not an FPS estimate. Native solver work runs via WorkerThreadPool, one in-flight job, capped backlog, never blocking a frame waiting for an unfinished task; teardown joins the task. The original stock reference intentionally performs slow GDScript buffer generation, exceeding 1 ms. Native packed-buffer and actual whole-engine timing remain open; capped close rig updates are measured separately in the stock fixture. Frame-time peaks can be affected by scheduling of concurrent cloud tasks. Avoid per-scene duplication of large VAT textures; share across populations. Windows D3D12/Vulkan shader compilation/rendered acceptance, zero perceived LOD pop, production multi-clip asset quality, actual native callback cost and crowd navigation in complex terrain remain untested.


### Measured results

| Test | Measured result |
|---|---|
| Exact native C++ core, 300 pedestrians, 1,200 fixed steps (60 seconds) | 54,180,000 assertions including all pair swept-segment distances and same-seed exact replay; minimum center disk surface gap 15.000 mm, minimum swept gap 15.000 mm; zero hero-disk overlap samples on the defined smooth hero trajectory. All eight behavior states observed. |
| Staggered stride synchronization | Among moving pairs closer than 1.2 m, near-phase coincidences (<0.015 cycles) remain possible; no claim that two phases are mathematically never equal. Longest consecutive same-phase and nearly equal speed (<0.04 m/s difference) episode fell from 1.85 s to 0.65 s after de-synchronization via a modest 0.85/1.12 preferred-speed factor, not forced phase shifts. Final near-phase samples 9,031/317,992. |
| Native core CPU, isolated 500 ordinary steps, 1/10/50/300 pedestrians | 0.000152 / 0.001200 / 0.038410 / 1.615984 ms mean per step; heavy 300-crowd simulation is on workers. Full stress core 1.848565 ms mean, 15.717949 ms isolated host peak under concurrent cloud jobs; no PC or integrated engine frame claim. |
| Actual Godot stock asset-baker fixture | 18 checks passed: two surfaces, actual 8 packed weights, shared material/source unchanged, original UV2 and authored LOD indices preserved, local scaled layout marker, actual full Skeleton3D skin and explicit invalid palette refusal. |
| First visually repaired sixty-second headless reference | 1,200 ticks, 300 people, zero hero overlaps, 16,846 measured retained close-ankle samples max correction error 2.861 µm. 241 sampled actual snapshots independently audited: 10,808,850 pair checks, min swept gap 15.000076 mm and all eight states observed. This run precedes the final pace nudge/default eight-close pool. |
| Original stock demo main-loop crowd update | 2.575 ms average 300-person snapshot publication with slow script buffer builder; eight full close skeleton updates alone averaged 0.691 ms, max 14.708 ms in shared cloud (not native timing). The native buffer path avoids this reference loop. Real engine timing and 1 ms whole-frame target are **not accepted**. |
| Final pace-adjusted actual 60-second reference | All 1,200 steps completed, 300 actors, zero sampled hero overlaps; 8,778 retained close-ankle samples max 3.016 µm. Independently audited 241 recorded frames and 10,808,850 swept pairs: minimum gap 15.000339 mm, all eight states. Near-phase transient samples 1,961/69,398. Eight close-rig mean 0.971 ms, max 117.088 ms under shared cloud scheduling; total stock callback mean 2.758 ms. This is not an integrated native frame test. |
| Final actual 7-second clothing/film fixture | 140 ticks, 300 actors, no hero overlaps, 1,120 retained ankle samples max 1.908 µm. Mean close-only update 0.612 ms (max 3.455 ms); full stock callback 2.248 ms (max 6.4 ms). |

The original phase-control test measured occasional sustained same-speed lockstep; revised pace offsets reduced, but did not prove elimination of, all coincident movement. The original close reference had a 13 cm reach miss in a redirect; bounded local pelvis support correction reduced that observed failure. The final minute had no retained-ankle error over 1 cm, while far stride approximations remain unverified visually on production mocap. The module's class, all tests, film scripts, and actual captured 30-frame witness are self-contained; no external model assets. No native linked rendering or engine-wide timing claim.
