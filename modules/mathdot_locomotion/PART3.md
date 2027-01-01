# Part 3 — responsive starts, stops, and turns

**Graphical screenshots and linked native-engine execution not run.** The current cloud's local display is unavailable; earlier Xvfb/Mesa bind was denied. Native C++ translation units compiled cleanly, the exact path core ran, and actual Godot 4.8 headless scenes ran using the explicitly selected script reference. No fabricated pictures or claims of linked-native/real-game visual performance. This is part 3 of the same native MathdotLocomotion3D node on the same review branch. Part 4 motion matching is still not implemented.

## Gameplay is authoritative

Enable Path after configuring the visual node and optional gait adapter from Parts 1–2:

    m.configure(PackedStringArray(visual_bone_names))
    m.configure_gait(PackedStringArray([
        "pelvis","spine","thigh_l","shin_l","foot_l",
        "thigh_r","shin_r","foot_r"
    ]))
    m.set_path_enabled(true)
    # Author phases from contact metadata, not hard-coded foot parity:
    m.set_path_phase_hints(walk_contacts.free_phase(0), walk_contacts.free_phase(1),
                          walk_contacts.land_phase(0), walk_contacts.land_phase(1))

The game integrates the actual actor movement/facing **before** calling the planner each update. Supply actual world position and velocity, desired world input velocity, actual world facing, delta, available clip mask and the game's braking acceleration in m/s². The planner returns suggestions. It never changes a body transform, collision, velocity, network state, root-motion controller, animation resource, or animation target itself.

    # Actual movement already applied by gameplay, no delay.
    if m.set_path_motion(actor.global_position, actor.velocity, input_velocity,
                        -actor.global_transform.basis.z, delta, available_mask, brake):
        if m.get_path_revision() != last_revision:
            last_revision = m.get_path_revision()
            m.begin_transition(0.12) # optional; cold history may refuse, input still wins
            # Select one clip, no ordinary source+target cross-fade.
            player.play(m.get_path_clip(),0.0)
            player.seek(m.get_path_phase()*player.current_animation_length,true)

The game selects and advances the single target AnimationPlayer/AnimationTree state. For AnimationTree phase selection, use an authored AnimationNodeTimeSeek (the actual test uses a BlendTree with a single AnimationNodeAnimation and TimeSeek). The demo's entire driver is readable in path_fixture.gd; it advances/sets the phase explicitly and performs the existing gait inputs. **Do not** both manually advance and automatically advance the animation mixer. With a special start/turn use normalized step progress to time the clip. With a stop use the normalized stop progress; hold the endpoint during the last parking step. Fallback turn/restart uses a suitable segment of the walk clip, at a visual phase different from game movement time. Games with only idle/walk/run/sprint are supported by mask zero. A gameplay attack/cutscene controller can ignore suggestions and use its own animation, call Part 1 inertialization, keep appropriate contact flags or explicitly disable path planning; the planner does not own an AnimationPlayer. Motion matching and protected noninterruptible clips are the next part.

The optional six bits are: start left=1, start right=2, stop left=4, stop right=8, turn left=16, turn right=32. Base names idle, walk, run, sprint are always expected (game can map to its authored names); optional names start_l/start_r, stop_l/stop_r, turn_l/turn_r only returned when the corresponding bit is supplied. Requested phase is normalized [0,1). free_phase(side)/land_phase(side) in the saved Part 2 Resource discover those values from contacts; -1 indicates unavailable metadata, use explicit authored phase hints or a better clip. On a speed-category change the planner selects a single base clip. On completion of a start/redirect, it force-requests the appropriate landing phase even if the clip is unchanged. On special stop the actual current authored local pelvis horizontal offset at the **end of the clip** must be supplied with its normalized current progress:

    m.set_stop_clip_sample(stop_clip_progress, authored_end_offset_local)
    # send Part 2 contact inputs and evaluate actor's sole current clip
    m.set_gait_motion(actual_velocity, authored_nominal_speed, left_contact,right_contact)

For in-place fallback use zero end offset. Only the local x/z pelvis correction is applied; the actor root remains exactly where the game moved it. The caller can query get_stop_prediction_error() to see deviation from the frozen predicted endpoint. If an actual controller changes braking because of collision or new input, the planner must not force the character to the predicted point; its final local pelvis position returns to the actual authoritative actor root instead. The closed-form prediction assumes constant deceleration, no collisions. This is not a physics navigation solver.

get_path_mode() integers: 0 idle,1 cruise,2 start or redirect,3 stop,4 turn-in-place. get_path_step_foot() returns -1 when no explicitly planned step, otherwise left=0 or right=1; get_path_step_serial(), get_path_step_progress(), get_path_step_duration(), get_path_step_target() give diagnostic plan state. get_predicted_stop(), get_stop_duration(), get_stop_progress(), get_stop_prediction_error() expose stop plan. get_path_error() for malformed input. set_path_enabled(false) is explicit distant bypass; gait-only adaptation can remain on. reset_path() clears plan state, revision and step serial; reset the caller's revision cache as well and reset_gait()/reset_history() on teleports or discontinuous game changes. It never silently rebases a locked contact. The same existing Part 2 unreachable/error diagnostics are preserved.

## Approach and limits

Published foundations: Andrew Witkin and Zoran Popović, [Motion Warping, SIGGRAPH 1995](https://publications.ri.cmu.edu/motion-warping), general constraint-based curve deformation; David Bollo, [High Performance Animation in Gears of War 4, SIGGRAPH 2017](https://history.siggraph.org/wp-content/uploads/2022/09/2017-Talks-Bollo_High-Performance-Animation-in-Gears-of-War-4.pdf), motion-path warping and phase-aware transitions; and Kovar, Schreiner, Gleicher, [Footskate Cleanup](https://graphics.cs.wisc.edu/Papers/2002/KSG02/), planted constraints. Original mathematical adapter and synthetic clips, no code/animation from another engine or game. No third-party asset attribution needed.

- Starts choose the genuinely free side from the existing lock mask when one foot is planted. If both/neither contact, choose an alternating side. A direction change >60° while cruising requests an explicit shorter redirect step rather than holding an old stance indefinitely. Fixed world swing target ahead of predicted moving hip (speed × step duration plus bounded forward landing margin), smoothstep interpolation in horizontal plane and .12m sinusoidal clearance. Opposite foot stays planted until explicit lift; when the new foot lands, select saved landing phase to avoid an excessive following stance. At speed zero and input changes, the game starts at once, the visual step concurrently. Start/redirect duration .11–.24s, redirect cap .16s.
- Stop predicts endpoint p + v|v|/(2a) for constant braking a (planar). Choose authored stop clip if available and play its progress over max(.12s, speed/a); the endpoint may be held while two alternating short parking steps land, each at the predicted final stance. Local visual pelvis correction subtracts smoothstep(progress) × authored local horizontal end offset (bounded to 1m). It exactly cancels that offset at the clip endpoint, rather than warping the authoritative trajectory. If input returns during stop, interrupt/start immediately from the current state. The designer should supply actual stopping convention/root offset and braking model, not invent a fixed speed.
- Turn-in-place triggers only when desired and actual horizontal speed are effectively zero and facing angle differs by >.60rad (~34.4°) from the last settled visual heading. Two alternating .24s steps move feet to the new stance. Grounded ankle world orientation and position retain their lock; only a lifted foot rotates/interpolates toward the new orientation. A new input during turn interrupts it immediately. The game facing still updates instantly. No floor raycasts, no foot slope solver, no joint-specific limit or physical collision simulation. Existing stair/plant then body reaction modifier must follow this node.
- Part 1 history is pre-gait; Part 2/3 constraint modifications follow it. If a user forces impossible placement, the solver clamps to physical reach, explicitly reports the unreachable mask and retains the same target until actual lift. It cannot guarantee <1cm for an arbitrarily teleported body, incompatible rig, or input beyond leg reach. Zero missed contact results here are measured for the synthetic test envelope only, not an all-game promise. Do not eliminate physically impossible events by delaying player input or silently moving their game object.
- Native per-character path planner is O(1); visual steps use the existing two-link gait solver only. No worker required for the measured path core. No new large runtime allocation or animation double sampling. Actual native integrated pipeline costs need profiling. Disable detailed path and gait for distant actors when appropriate (explicit user control, no expensive camera scans).

## Actual test and demo

The same demo scene also accepts `--path` to show ordinary clip stepping vs full planner on the same fixed sudden start/stop/turn route. Arrow keys steer manual movement; space/accept turns the actor 90° directly; releasing keys decelerates with actual demo controller braking. In fixed path mode it stops twice, turns 103° on the spot and redirects 90° while moving. Green/orange markers are locked feet, yellow planned step, cyan predicted stop. Debug path line points to plan target. Use `--fallback` for characters with only base clips, `--close` for closer camera.

    GODOT --headless --path modules/mathdot_locomotion/demo --script res://test_path.gd
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver vulkan --fixed-fps 60 --max-fps 60 -- --path --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver d3d12 --fixed-fps 60 --max-fps 60 -- --path --once --shots=/absolute/existing/output

Headless stock reference and demo (not a substitute for linked native validation):

    godot --headless --path modules/mathdot_locomotion/demo --script res://test_path.gd -- --reference
    godot --headless --path modules/mathdot_locomotion/demo --fixed-fps 60 --max-fps 60 -- --reference --path --once
    g++ -O3 -std=c++17 -Wall -Wextra tests/path_core_test.cpp -o path_core_test && ./path_core_test

Actual acceptance evidence, cloud CPU rather than game PC:
- Exact native standalone 363,461 assertions, zero failures; 30/60/120Hz stop analytic prediction error 4.44e-16m, 1000 randomized plans ×120 inputs, clip range and step/phase/mode invariants, optional special/fallback, two turns and invalid-input checks. Math-only 1/10/50 path planner averages .000079/.000664/.004621ms per batch frame. No engine pose or renderer work in those timings.
- Actual stock Godot path fixture 24 paths (three time rates, four rotated headings, special and fallback clips), half real AnimationTree TimeSeek, half AnimationPlayer, original shared two-surface skinned LOD mesh and selected positive nonuniform actor scale. 72 start/redirect steps, 48 turns and 48 stops, 84 special and 60 fallback clip requests. 8,872 independently measured consecutive contact samples, maximum actual contact error .235872mm (<10mm), zero unreachable samples on this fixture. Actual retained target change exactly zero; maximum measured planted ankle orientation change 5.582e-7 rad through the abrupt turns, including scaled actors. Actual existing-free-foot selection also checks. Physical impossible 3m teleport separately reported a retained unreachable target with 2.2894m actual miss; game teleport unchanged. A prior implementation measured 472 explicit misses; landing-phase handoff/parking reduced to184, improved forward landing and explicit redirect steps reduced to zero on the same route. No targets silently unlocked or fudged. Max actual stop prediction error 1.91µm, measured special clip end visual pelvis horizontal offset zero. Real turn steps lift by >4cm each, max measured step lift .1521m. At each frame gameplay position/facing exactly unchanged. Actual modifier callbacks prove order of locomotion → existing-ground-operation witness → later hit/upper-body witness; these witnesses are original minimal fixtures, **not** the game's real stairs or actual body-reaction module. Part 1 actual headless reference regression 15,781/15,781 and Part 2 86,745/86,745 passed again. Linked-native and external real animation integration remain necessary before merge.
- 1/10/50 shared-asset stock reference scene driver/enqueue measured .2166/.6660/2.2711ms per frame in one run (includes script selection, pose driver and scheduling, not native modifier timings), walls including deferred processing 13.78/14.16/16.16ms; explicit path bypass tested for 40 distant of50. Native engine integrated and GPU performance not measured.
- Actual stock headless demo 262 frames, 14 clip requests. Native code compiled cleanly; full linked engine and Forward+ actual screenshots still pending. Real artist-authored stop/start/turn clips and real game geometry must be reviewed before adoption, especially rapid turns during attacking, collision-driven motion changes, and existing stairs modifier conditions.

