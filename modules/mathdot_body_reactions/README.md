# Mathdot Body Reactions 3D

**Graphical demo and linked native-engine execution not run.** The cloud has no active permitted display; the preceding work order's Xvfb/Mesa local/unix display socket bind was denied. No screenshot or graphical result is fabricated, and the blocked display route was not repeated. The final native module translation units compile warning-free; the exact standalone C++ spring core and actual stock Godot 4.8 SkeletonModifier3D lifecycle/demo with an explicitly selected GDScript reference have run. Full Mathdot ClassDB runtime, native timing and Vulkan/D3D12 pictures remain acceptance gates.

## What it does

An opt-in native `MathdotBodyReactions3D` child of a Skeleton3D adds rotational reactions on top of the animation and existing previous modifiers. Put it **after** the game's foot plant/IK modifier. It neither moves the hips nor creates an IK solver or foot placement. Explicitly name the pelvis and both foot bones (and any other protected bones). The entire ancestry of each protected bone is excluded from reaction writes, including ancestors not explicitly listed; if a protected chain changes at runtime even without a skeleton version change, the modifier invalidates its configuration before touching any bone.

A blow's application point, direction, strength and radius distribute the reaction across selected upper-body joints. Each has its own gain/rotation bound, so a spine, chest, neck, head, clavicle, upper-arm and forearm chain bends and settles while keeping its original animation, rather than replacing the animation. Lean is driven by the game's existing world velocity, acceleration and signed yaw rate; it is not derived by expensive physics queries. No materials, skin, mesh, LODs, animations, project defaults or renderer files are edited.

## Use

Build Mathdot with this module enabled, add the new node as a child of the skeleton after the existing plant modifier, and call once after both are in the scene tree. This example uses fictitious bone names; map your actual rig explicitly, including the real pelvis and both feet. Optional other protected bones can be included. No automatic humanoid name guessing.

    var m = MathdotBodyReactions3D.new()
    skeleton.add_child(m) # after the foot-plant modifier in sibling order
    if not m.configure(
        PackedStringArray(["spine","chest","neck","head","shoulder_l","shoulder_r",
                           "upperarm_l","upperarm_r","forearm_l","forearm_r"]),
        PackedStringArray(["pelvis","foot_l","foot_r"]),
        PackedFloat32Array([16,21,12,17,12,12,21,21,15,15]),
        PackedFloat32Array([45,55,50,65,55,55,110,110,115,115]),
        PackedFloat32Array([.8,1,.65,.8,.9,.9,1,1,.55,.55]),
        PackedFloat32Array([.55,.4,.2,.1,.04,.04,.04,.04,0,0])):
        push_error(m.get_last_error())

    # Incoming direction points into character. Strength normalized 0..1.
    if not m.add_hit(hit_world, incoming_direction, 0.8, 0.8):
        push_warning(m.get_last_error())

    # Feed existing movement controller's world velocity / acceleration in m/s
    # and m/s², signed yaw speed in rad/s about the character's up vector.
    if not m.set_motion(world_velocity, world_acceleration, yaw_speed):
        push_warning(m.get_last_error())

    # Set motion to zero when stopping. Clear only when a hard reset is wanted.
    m.set_motion(Vector3.ZERO, Vector3.ZERO, 0.0)
    m.clear_reactions()

Configuration has 1–12 unique enabled reaction bones, 3–16 unique protected bone names, and at most 512 skeleton bones. Arrays align by index: additive max angle in degrees (0 < angle ≤40), total cone about authored rest local rotation (additive max ≤ total ≤179), hit gain and lean gain (0..1). Failed configuration is atomic; a changed skeleton or protected chain requires reconfiguration. Configure after attaching to the tree; the class intentionally has no inferred per-rig saved profile. The game can store these arrays in its existing character resource. Methods are intended for main-thread gameplay use. `active=false` clears native state; use SkeletonModifier3D's normal influence in [0,1]. If a later modifier changes the foot, this tool cannot protect it from that later modifier.

Valid hit returns true for **queued**, not guaranteed visible. The queue holds 16 bounded commands; at most four are consumed per modifier update, preserving FIFO order and leaving the rest pending. Overflow returns false and a diagnostic (retry/coalesce in the game). `get_pending_hits()` reports backlog; `get_last_consumed_hits()` and `get_last_effective_hits()` report last nonempty batch size and how many had positive torque/weight on at least one bone. A distant or axis-aligned hit can be accepted but yield no torque; effective count also does not guarantee visible output because angular limits can suppress it. Invalid inputs, non-finite transforms, missing/disabled selected bones or a reflected/singular frame are explicitly rejected instead of writing partial poses. Runtime problems leave a readable `get_last_error()`. Set motion to zero when movement stops; if the last input is nonzero, it'll remain the target.

## Mathematics and scope

- Snapshot the pre-reaction global pose of each configured bone **after the preceding modifier**, before any changes in this one. Compute world-space torque direction by (hit point − joint pivot + short upright bias) cross incoming direction; the bias preserves a bend for center hits. Influence is strength × user gain / (1+(distance/radius)²), truncated beyond five radii. Torque is converted through the orthonormalized, positive-determinant world bone frame into the existing pose's local angular coordinates. For positive nonuniform scales the joint positions and distance are actual world values; the orthonormalized frame gives an approximate local bending direction under shear, not an exact continuum stress calculation.
- Each bone has a 3-vector angular displacement x (radians) and velocity v. Use the critically damped exact step for x''+2ωx'+ω²x=0, ω=14 per second: b=v+ωx, x'=(x+bΔt)e^(−ωΔt), v'=(v−ωbΔt)e^(−ωΔt). A pulse adds bounded velocity; its isolated unconstrained peak is gain × max angle because the critical impulse response peaks at 1/ω. Both displacement and velocity are clipped to bounded magnitudes under stacked inputs. Inputs processed once in FIFO order. Delays longer than one second use a one-second update cap.
- Lean target uses perpendicular acceleration, including signed yaw × up cross velocity. Cross up with this acceleration, scale by 0.025 and limit to 12° before per-bone gain. A separate bounded exponential approach with rate 8/s avoids a hard turn snap. Sum hit and lean vectors and apply as one local quaternion on the incoming animation rotation. No translation or scale writes.
- Joint-cone guard: if incoming local rotation is A radians from rest and authored total limit is T, the added angle is ≤max(0,T−A) and the per-joint additive limit. Rotation-angle triangle inequality therefore bounds final angle by T whenever input A≤T. If the animation itself exceeds T, modifier adds nothing to that joint rather than changing an authored attack. This is a conservative spherical cone, not hip/elbow per-axis anatomy or collision detection. It may refuse a mathematically safe bend toward rest near the cone boundary; avoid large total chain sums by authoring modest per-bone gains. No claim of physically realistic flesh or joint collision.
- At idle no pose/basis snapshots or rotation writes; the protected hierarchy and bounded states are checked. Active work is bounded to 12 joints and four hit commands per modifier callback. Numeric core uses fixed arrays with no heap allocation in the update. Scene pose/transform access stays in the existing Skeleton3D modifier thread, not a worker that touches nodes. No heavy skinning, recursion across the mesh, renderer or IK solving. Crowded native callback timing remains unmeasured, so no guarantee of a 1 ms whole-game frame. The loop does not silently drop excess work.

## Demo and tests

Original fully clothed cuboid armored mannequin with actual Skeleton3D, skinned three-surface mesh, nonidentity rest frames and LOD index buffers. Left is the same incoming animation and a preceding authored foot-offset witness; right adds reactions. Standing, running/leaning, attacking each receive four directions of hits. The witness deliberately is not an IK solver; it verifies ordering and exact preservation of existing modified foot transforms. Camera approximately 14 m at 40° FOV, optional close. User game assets are not used.

    GODOT --headless --path modules/mathdot_body_reactions/demo --script res://test_body_reactions.gd
    GODOT --path modules/mathdot_body_reactions/demo --rendering-method forward_plus --rendering-driver vulkan --fixed-fps 60 --max-fps 60 -- --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_body_reactions/demo --rendering-method forward_plus --rendering-driver d3d12 --fixed-fps 60 --max-fps 60 -- --once --shots=/absolute/existing/output

Create separate output folders, add `--close` after `--` for cutscene views. `--shots` captures the actual viewport in each stage if a permitted graphical environment exists. No screenshots have been generated here. Compare left/right at identical camera and movement, also use a game-scale normal rig, nonuniform node scale, multiple animation layers, preceding real game IK, actual hardware both drivers. Measure native modifier CPU time and whole animation/render cost with 50 active actors, including burst/backlog latency; profile this before enabling across crowded scenes.

Stock-only reference oracle (explicit switch, never automatic fallback):

    godot --headless --path modules/mathdot_body_reactions/demo --script res://test_body_reactions.gd -- --reference
    godot --headless --path modules/mathdot_body_reactions/demo --fixed-fps 60 --max-fps 60 -- --reference --once

### Actual results and limitations

- Final two C++ translation units compiled warning-free in Linux GNU++17 against the pinned engine headers; static archive created. This is not engine linkage or native ClassDB run. See tests/native-compile.txt.
- Exact compiled standalone C++ spring: 30,100 assertions; single under-cap hit 30/120Hz maximum difference 8.69441e−17 rad, randomized 100 ten-hit bursts stayed inside the time-varying caps and settled; observed max 0.36 rad cap. Worst admitted per-update batch of 50×12×4 impulses, math only on this host, mean 0.0848 ms, peak 2.2516 ms (host scheduling can be noisy). Previous synchronous unbounded-queue alternative with 16 processed hits had mean 0.232 ms; the final four-per-update cap spreads that work rather than claiming a wall-time guarantee. Neither figure includes engine transform/animation/render operations.
- Actual Godot4.8 stock dummy-backend reference: 10,587 assertions, zero failures, 2,398 nonzero angular samples, max measured additive angle 21.00004°, zero observed protected global-origin drift through 240 frames plus clear/out-of-cone/config/layout/backlog checks. Protected full transform equality checked to Godot tolerance. Four-direction hits in all three animation modes and ten hits/second obeyed per-joint additive/total cones, even with nonidentity rest rotations and scaled parent. Fifty simultaneous assembled skeletons reused one skinned multi-surface LOD mesh/skin; all hits admitted and queues drained. Measured 11.215 ms summed submission+animation over 15 crowd updates (~0.75 ms/update), and 206.081 ms wall including deferred frames. These are reference script/engine fixture values, not native class or GPU timings.
- Actual stock headless demo completed 12 accepted hits in all three modes, no script errors. No real graphical readback or linked native module execution.
- The native class is tested using the exact same fixture command without `--reference` when the full engine is available; this remains unrun. It is not a general ragdoll, collision, inverse kinematics, lower-body reaction, facial expression or root-motion system. Original animation remains responsible for locomotion, weapon contact and lower-body alignment.

All module code, test data, demo geometry and materials are original, isolated to this folder. No external engine code or game files.
