# Part 2 — visual stride, direction and foot locks

**Graphical screenshots and linked native-engine execution not run.** This cloud has no permitted virtual display (earlier Xvfb socket bind denied). Both native translation units compile, the exact native numerical core executes, and the actual stock Godot scene/AnimationPlayer/AnimationTree headless reference and contact-baker save/reload execute. No claim of GPU timing, game-foot quality or native ClassDB acceptance. This is incremental part 2 of the **same** MathdotLocomotion3D node and branch; part 1 remains available. The same module now has the follow-up [Part 3 path planner](PART3.md); Part 4 motion matching remains future work. This page records the Part 2 evidence independently.

## Setup and API

Choose eight distinct bones:
- visual pelvis and its direct spine child;
- left and right direct pelvis → thigh → shin → foot chains.

Set the Part 1 visual channels first and then configure gait:

    var m = MathdotLocomotion3D.new()
    skeleton.add_child(m)
    m.configure(PackedStringArray(visual_bone_names))
    if not m.configure_gait(PackedStringArray([
        "pelvis", "spine", "thigh_l", "shin_l", "foot_l",
        "thigh_r", "shin_r", "foot_r"
    ])):
        push_error(m.get_gait_error())

Optional set_leg_poles(left,right) chooses each anatomical bend direction in the pelvis frame (default Godot -Z). This node runs **before** the existing ground/stairs/slope foot modifier and later hit/lean reactions. It queries no floor, ray, collision, actor position controller or game state. Input remains authoritative; no transform, root motion track, position/velocity, or animation resource of the gameplay object is written. It only rotates the named visual pelvis, spine and leg bones (Part 1 optionally modifies other visual channels). If using root-motion extraction, feed *actual* game velocity, not the original animation's requested velocity. Moderate positive nonuniform external node scale is supported through the full world affine inverse. Direct two-link legs and positive uniform per-bone thigh/shin pose scale are required; nonuniform skeletal leg scale, reflected/singular skeleton transform, changing parent chain, disabled bones or malformed input are explicitly diagnosed. It does not infer axes for arbitrary rigs.

Feed current actual horizontal world velocity and authored nominal clip speed. This returns a smoothly parameterized playback rate and stride factor; the existing game animation driver applies the rate (ordinary AnimationPlayer.speed_scale or AnimationTree's authored TimeScale input). The driver knows its own target clip time/phase. Use saved metadata for the next actual sampled time:

    # Compute the recommended rate from this frame's input.
    m.set_gait_motion(actual_velocity, contacts.nominal_speed, false, false)
    var rate = m.get_playback_rate()
    # Example: manual animation evaluation, with actual game movement already applied.
    clip_time += delta * rate
    var mask = contacts.contact_mask(clip_time)
    if not m.set_gait_motion(actual_velocity, contacts.nominal_speed,
                             bool(mask & 1), bool(mask & 2)):
        push_warning(m.get_gait_error())
    player.advance(delta * rate)
    skeleton.advance(delta)

For normal nonmanual AnimationPlayer/AnimationTree use their existing update lifecycle and rate/time parameters, not double advance. The intermediate inputs do not unlock a contact until a modifier update sees them. A new contact bit captures the warped ankle's world position and orientation, retained unchanged while the bit stays set. A lift transitions back to the current target using an 80ms smooth release. On teleport or discontinuous phase changes call reset_gait() explicitly. During a Part 1 transition, the contact solver follows the existing target contact flags and remains separate from the pre-gait inertial pose history. Contact-phase-preserving starts/stops/transitions are the next work order part. Use explicit clips for walk/run/sprint or the later phase planner; this part does not secretly select animation states or move the player.

get_locked_mask() (bits 0/1), get_lock_target(side 0/1) expose retained world targets for debugging; get_unreachable_mask() exposes those currently beyond literal two-bone reach; get_gait_error() also reports unsupported geometry. If a contact is unreachable the target remains locked, the closest reachable endpoint is used, the diagnostic is set, and **no** gameplay movement is changed or contact silently replaced. A physically impossible reach cannot satisfy a 1cm limit; change gait/phase/contact authoring or explicit move/teleport policy, not the position of the game object.

get_direction_weights() returns forward/side/back weights in x/y/z; get_pelvis_yaw() returns visual yaw radians. get_gait_speed_limited() tells the caller when the requested speed cannot be matched by that single clip within natural rate/stride bounds. Distant characters can configure fewer Part 1 channels and set_gait_enabled(false) for genuinely reduced work; do this outside a visible contact/transition. The node doesn't automatically poll cameras or infer character populations.

## Editor contact metadata

The included editor dock, Mathdot Foot Contacts, is enabled in the demo project's Editor Settings > Plugins. Copy the dock folder and contact_baker.gd/foot_contacts.gd into your project (update their preload paths if relocated). Enter Skeleton and AnimationPlayer paths relative to the open scene root, exact animation name, feet, authored in-place speed and a **new** resource path. Click Bake and save contacts. The tool refuses to overwrite existing resources. For scripted editor/loading automation use:

    const Bake = preload("res://contact_baker.gd")
    var contacts = Bake.bake(skeleton, clip, "Skeleton",
        PackedStringArray(["foot_l","foot_r"]), 1.3, 120.0, 0.045, 0.25, true)
    # Inspect contact.flags, then save a new resource:
    ResourceSaver.save(contacts, "res://walk_contacts.tres")

track_root is the animation track path from its evaluation root to Skeleton3D (not hard-coded to "Skeleton"). A boolean false for the final in_place parameter means root displacement is already authored in the animation; use correct root track and nominal speed. For looped, translated clips whose root accumulates across loops, boundary sample velocity can be wrong unless converted to in-place first. The dock's default is in-place; scripted API allows alternative and thresholds. The baker reads ordinary position/rotation/scale tracks using Godot's own interpolators, computes local FK from the rest hierarchy, identifies low feet with small corrected velocity, and removes isolated positives. It saves a compact one-byte per sample Resource with duration, sample rate, nominal speed, names and left/right contact bits. It does not sample AnimationTree blends, arbitrary scripts, nodes other than the selected Skeleton3D, imported missing channels whose authored defaults are non-rest, or external IK modifiers. Inspect/re-author the flags for sliding, dance, toe/heel-only contacts, jumping and slopes. A contact is an ankle point, not a physically complete sole/heel/ball contact model. The user can author explicit metadata if the automatic extraction fails; no automatic modification to their clip. The editor tool startup was verified headlessly; actual GUI button and visual choice are not yet tested.

## Mathematics

Sources and context (published primary research, no source code copied):
- Lucas Kovar, John Schreiner, Michael Gleicher, [Footskate Cleanup for Motion Capture Editing](https://graphics.cs.wisc.edu/Papers/2002/KSG02/), ACM SIGGRAPH Symposium on Computer Animation 2002, motivates explicitly retaining planted constraints and smoothing unconstrained frames.
- David Bollo, [High Performance Animation in Gears of War 4](https://history.siggraph.org/wp-content/uploads/2022/09/2017-Talks-Bollo_High-Performance-Animation-in-Gears-of-War-4.pdf), SIGGRAPH 2017, describes motion warping and phase-aware transitions; this implementation is an independently authored bounded planar adapter.

Stride factor times playback rate matches actual/nominal speed when possible, targeting a balanced square-root split. Rate clamped .55–1.55 and length .55–1.4. Idle stops the motion clip's phase when speed <.015m/s; nominal idle remains at 1.0. Outside bounds return a limited signal (pick a suitable authored clip). The nominal forward component of each foot trajectory is scaled and mapped to the actual horizontal movement direction. The pelvis is turned smoothly using -.72 asin(lateral normalized component), avoiding a signed-azimuth ±π jump; the spine counter-rotates to retain its previous orientation. Sideways and backward motion reverse/redirect the trajectory with continuous direction weights, rather than suddenly rotating the pelvis 180°. This is not exact biomechanical crossover-foot choreography or a dedicated captured strafe/backpedal motion; actual look requires hardware/animation review.

Two-link positional constraint: for lengths L1,L2 and target distance d, clamp only actual reach to the physical interval |L1-L2|≤d≤L1+L2. Knee axial distance a=(L1²−L2²+d²)/(2d), perpendicular displacement sqrt(max(0,L1²−a²)) along the configured pole projected perpendicular to target direction. Rotate local bones by shortest arcs to those solved directions; preserve both segment lengths and do not change the local positions/scales. Use native skeleton FK to obtain actual orientation and exact world affine conversion for targets. The small 1e-7 m singularity margin prevents degenerate zero-link angles. It can resolve nonuniform external node transforms, but not arbitrary nonuniform per-bone scale or sheared/reflected anatomical frames. Parent frame pole may need authoring. At a mathematically singular pole we fall back to a perpendicular axis, and extreme poses can pop; no claim of general joint-limit/anatomy optimization. No ground slope/height sampling or pelvis vertical displacement. Stops, turns on spot and input path prediction are deferred to Part 3, not simulated here.

## Evidence and actual demo

The one demo scene now also accepts `--gait` to show ordinary unadapted in-place clip (left) vs gait adapter (right), arrows steer the direction, fixed curved trajectory if no input. Green/orange markers show retained foot targets. At about 14m and close-up. Native run, once a permitted display and linked engine are available:

    GODOT --headless --path modules/mathdot_locomotion/demo --script res://test_gait.gd
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver vulkan --fixed-fps 60 --max-fps 60 -- --gait --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver d3d12 --fixed-fps 60 --max-fps 60 -- --gait --once --shots=/absolute/existing/output

Add --close for a closer view. Actual stock reference commands explicitly choose the separate script implementation:

    godot --headless --path modules/mathdot_locomotion/demo --script res://test_gait.gd -- --reference
    godot --headless --path modules/mathdot_locomotion/demo --fixed-fps 60 --max-fps 60 -- --reference --gait --once
    godot --headless --editor --path modules/mathdot_locomotion/demo --quit

Measured this cloud, not a game PC:

- Exact compiled C++ numerical core 287,577 assertions, 50,000 randomized feasible and infeasible geometric cases, max segment-length error 1.42e-14m, exact feasible endpoint within 2.29e-16m; 36,000 direction cases continuous around full circle with max pelvis yaw change .000126 rad per .01° increment. Math-only 1/10/50 full two-leg solves .000068/.000866/.004865ms per batch (excludes engine FK, render, gait and contact state, not integrated or GPU timing).
- Actual stock Godot reference 86,745 checks, zero failed. Nine speeds from 0 to 5m/s ×16 direction angles (144 configurations, 100 updates each); half AnimationTree, half AnimationPlayer, positive nonuniform external scale on a subset, shared actual skinned two-surface LOD mesh. Contacts baked from original clips and saved/reloaded: idle 120/120, walk 49/49 of108, run26/26 of78, sprint16/16 of58 samples. Independent posed ankle readings at modifier output: 12,380 consecutive planted samples, worst drift **0.264391mm** (1 cm gate), worst world target error 0.264385mm, no unreachable in feasible cases; ordinary raw clip comparison worst movement 1.17879m on these mismatched directions/speeds. This is not general real-game divergence, but a test of actual world-space pose constraints under the synthetic movement trajectory. Upper orientation error 2.80e-7 rad, authoritative game actor transform unchanged. An intentionally impossible 4m move retains target and reports unreachable. Continuous 360° turn with changing speed, 240 updates, no >1cm failures; maximum pelvis yaw step .01885 rad.
- Stock reference script callback CPU for 1/10/50 active characters .0615/.263125/1.135325 ms per frame, respectively. Full wall frame intervals ~13.76/13.69/13.53ms including deferred animation/render scheduling are not native CPU timings. Explicit distant bypass tested for40 of50. Native engine costs still must be profiled; no GPU result.
- Actual headless gait demo completed 241 frames, editor plugin startup clean, editor-style contact resource saved/reloaded exactly. Full previous Part1 actual headless regression 15,781 assertions and all tests passed. No screenshots and no native linked executable; do not claim visual quality. The visible game result also needs normal bone rigs/clip assets, actual stairs/foot modifier ordering and GPU camera comparison. Nothing added to engine outside this folder.

