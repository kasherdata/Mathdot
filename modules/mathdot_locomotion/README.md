# Mathdot Locomotion 3D — Parts 1–4

**Native renderer screenshots and linked native Godot execution not run. Actual evaluated-pose CPU films now available.** This cloud has no permitted display; the previous Xvfb/Mesa local/unix display-socket attempt failed. No screenshot is fabricated. See [visual acceptance and repair](VISUAL_ACCEPTANCE.md) for genuine recorded-frame films, original contact failure reproduction, and repaired turning/stop/redirect comparison. All three native translation units compiled without diagnostics against the pinned Mathdot engine headers; the independent C++ core and actual stock Godot headless AnimationPlayer/AnimationTree integration ran, the latter with an explicitly selected script oracle. Native ClassDB execution, real renderer images, actual game animation and Windows Vulkan/D3D12 acceptance are still outstanding.

Parts 1–4 are implemented on one node. See [Part 3: responsive starts, stops and turns](PART3.md) for the path planner, stop alignment and step diagnostics. See [Part 2: stride, direction and foot locks](PART2.md) for the editor contact baker, test results and gait demo commands. See [Part 4: motion matching](PART4.md) for the editor table baker, exact weighted index, asynchronous worker, contact-compatible matching, fallbacks, debug demo, tests, and limitations. The rest of this page records Part 1 independently.

## Visual comparison (stock Godot evaluated pose, CPU film)

![Before and after planned turn at game distance](visual/images/match-game-turn.jpg)

![More natural optional test mannequin, close](visual/images/path-human2-close.jpg)

[Before/after close film](visual/images/match-close.mp4) · [Game distance film](visual/images/match-game.mp4) · [Assessment and remaining faults](VISUAL_ACCEPTANCE.md). No native Forward+ or real-character acceptance claimed.

## Install / use

Build Mathdot with the module enabled. Under a Skeleton3D add a `MathdotLocomotion3D` child **before** the game's existing ground-foot and later hit/lean modifiers. The game continues driving movement, collision, multiplayer and the animation target. This modifier only writes configured visual bone-local pose position, rotation and scale. Include the visual root bone (usually hips or a cosmetic root) if it has animation tracks; never attach the node to the authoritative CharacterBody3D, and keep root-motion extraction for game control independent. The Skeleton3D modifier lifecycle restores upstream poses after skinning.

    var locomotion = MathdotLocomotion3D.new()
    skeleton.add_child(locomotion)
    if not locomotion.configure(PackedStringArray(["pelvis","spine","head","thigh_l","thigh_r"])):
        push_error(locomotion.get_last_error())
    # After >=2 ordinary animation/modifier updates:
    if locomotion.begin_transition(0.28):
        player.play("run", 0.0)  # no ordinary cross-fade
    else:
        push_warning(locomotion.get_last_error())
        player.play("run", 0.0)  # input still wins even after refusal

For AnimationTree, disable ordinary transition cross-fade and call begin_transition before selecting the new exclusive state. The test uses the ordinary AnimationNodeStateMachinePlayback.start(name, true) API. AnimationTree still owns state evaluation and signals; the modifier does not inspect or sample the previous animation resource. When a new hit is its own clip, call the same transition API before switching; body-reaction overlays sit later in the modifier chain. If the tree itself mixes several target clips, the modifier sees the resulting target pose and does not prevent that upstream work. Do not infer clip change from pose difference (ordinary fast movement could be mistaken for a switch). Explicit requests are intentional.

Choose 1–256 bones at configuration time. Distant characters can use a subset but changing the list resets history, so reconfigure outside a visible transition; fine automatic distance LOD is not implemented in this part. No writes to shared AnimationLibrary, mesh, skin, materials, LODs, source animation, gameplay position or renderer. A teleport/discontinuous seek should call reset_history(). Reject invalid/duplicate/disabled bones, malformed/nonpositive visual pose scales, partial influence, invalid duration and excessively large deltas, with last_error; no correction if malformed input. Reflection on the actor transform is not used in local-space blending; negative per-bone scale isn't supported. Angular travel of π or more between sampled frames is direction-ambiguous and cannot resolve full revolutions from poses alone. Animation with discontinuities or step keys inside the active target cannot guarantee continuity merely from transition smoothing.

## Mathematics

Published starting point: David Bollo (The Coalition), [Inertialization: High-Performance Animation Transitions in Gears of War, GDC 2018](https://www.gdcvault.com/play/1025331/Inertialization), describes replacing a two-clip cross-fade with a post-process on the new pose. These equations and implementation are original, from the general mathematical idea, not copied source or an Unreal implementation.

At a clip switch we need the previous *displayed* local pose and its estimated rate. Directly subtracting Euler angles is ambiguous and fails around half-turns. For rotations, use the principal SO(3) rotation vector r=log(q_out q_target^-1), and its rate in parent-frame angular coordinates. Quaternion q and -q have exactly the same rotation; normalize both, choose w >= 0 with a deterministic exact-half-turn lexicographic tie, compute log using atan2 and exp via sin/cos. The inverse left Jacobian relates spatial angular velocity to rotation-vector derivative:

    J_l^-1(r) w = w - (r × w)/2 + c r × (r × w)
    c = [1 - |r| cot(|r|/2)/2] / |r|²

The Taylor series near zero avoids cancellation. This directly handles a near-π offset without dividing by sin(π). The desired offset angular velocity is w_out - R_offset w_target, so use the formula above, not merely subtract the two log vectors.

Position and positive scale (in log scale) use additive offsets. For duration T and normalized time s=t/T, a compact-support polynomial

    d(t)=(1-s)^3 [(1+3s)d0 + t v0]

has d(0)=d0, d'(0)=v0, and d(T)=d'(T)=d''(T)=0. Rotation correction is exp(d_rotation(t)) q_target(t). At and after the end, the output is exactly the target.

Because the previous outgoing clip is no longer read and an unknown target derivative cannot be inferred from just one sample, the first two positive-delta transition frames extrapolate the most recent displayed pose and rate. At the second frame estimate the new target rate from its first two samples and initialize the polynomial. This preserves both **sampled** outgoing velocity and continuity at the two transition sample boundaries, then returns to the target within T (plus one sample interval after the first boundary). It does not assert that arbitrary discontinuous authored target velocity can be predicted. At 30 Hz these two visual updates may occupy ~67 ms; at 120 Hz ~17 ms. Game input and authoritative position are never delayed. Repeated switches reset against the last actual output, including mid-switch, not an old clip. While repeatedly switching every frame forever the pose may extrapolate rather than arrive at a stable target; a sustained clip is needed for convergence. Extremely large seed rates/offsets should be avoided; reset on teleport, missing clips, unsupported scaling or invalid time steps.

The SO(3) Jacobian is elementary differentiation of the matrix exponential; finite-difference tests in the native core verify it independently. No copied code, third-party assets or animations. All six clips and every fixture mesh/material are procedurally generated by this module, so no third-party animation attribution is required.

## Tests and demo

Build Mathdot normally with this module; the fixtures require no existing project assets. The first rig comparison has a two-surface LOD mesh, shared Skin and synthetic original clips idle/walk/run/sprint/attack/hit. The native path is used by default. Headless fixture runs both ordinary real AnimationPlayer and AnimationTree state-machine paths, randomized switches at random moments at 30/120Hz and a scale-changing rig, authoritative movement every frame, and a 50-character crowd with shared mesh and some reduced bone lists.

    GODOT --headless --path modules/mathdot_locomotion/demo --script res://test_locomotion.gd
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver vulkan --fixed-fps 60 --max-fps 60 -- --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver d3d12 --fixed-fps 60 --max-fps 60 -- --once --shots=/absolute/existing/output

The demo at ~14m looks at ordinary hard switching (left) and a modifier (right). Arrow keys select movement/attack/hit clips, or the deterministic path switches every half second. `--close` selects the closer camera. Capture output dirs must exist; the demo requests genuine viewport PNGs after rendered frames, no artificial image. Native benchmark and screenshot should run before merging; compare against ordinary cross-fade as well as hard switching in actual game footage. Parts 2 and 3 add directional steering, foot contacts, transition path planning and predicted-path debug. Part 4 adds opt-in motion selection and an independent editor table baker. Visual comparison is now recorded in the acceptance note; native runtime visual fidelity remains untested.

Stock Godot fallback, only for verifying actual scene and mathematical reference behavior:

    godot --headless --path modules/mathdot_locomotion/demo --script res://test_locomotion.gd -- --reference
    godot --headless --path modules/mathdot_locomotion/demo --fixed-fps 60 --max-fps 60 -- --reference --once

Standalone exact compiled numerical core:

    g++ -O3 -std=c++17 -Wall -Wextra tests/core_test.cpp -o core_test && ./core_test

Measured cloud CPU, not a gaming PC. These tests do not substitute for actual native runtime or graphics validation:

- 108,172 exact C++ core assertions: zero failures; 3,000 inverse-Jacobian finite differences and quaternion sign/branch checks, randomized synthetic held-out clip offsets interrupted repeatedly at 30/60/120 Hz, maximum boundary velocity errors 6.67e-15 m/s, 2.79e-14 rad/s, 2.09e-16/s log-scale. All-frame maximum 0.033914 m and 0.247641 rad steps, worst angular velocity change 4.35115 rad/s between adjacent samples. This is not a universal acceleration or displacement bound; the reported switch boundary speed bound is 1e-10 m/s and 1e-9 rad/s in core double precision. Mid-transition decay can require substantial velocity when the next clip is very different.
- Core-only timing including synthetic pose evaluation: 64 bones, 1/10/50 rigs 0.015997/0.155935/0.776208 ms per batch frame; reduced 16-bone selection for 50 rigs 0.200797 ms. No actual GPU time. Native modifier reads/writes at most 256 explicitly configured channels; no allocations per callback after configure. Crowded engine pose propagation and real CPU timings still required. Do not enable all bones indiscriminately across crowds.
- 15,781 actual stock headless reference assertions: zero failures, 56 switches and 6,994 observed correction samples, max switch sampled position speed error 2.24e-7 m/s, angular speed 8.00e-6 rad/s (fixture thresholds 0.006 m/s and 0.012 rad/s). Matched incoming ordinary hard switches had maximum position-rate change 10.861 m/s and angular-rate change 118.280 rad/s; the smoothed sequence's maximum angular-rate change across **all** frames was 4.289 rad/s in this fixture. These highly discontinuous synthetic targets stress transitions, not representative game measurements. Authoritative actor movement remained exactly unchanged. 1/10/50 crowd mean *wall* frame intervals 13.67/13.73/13.95 ms respectively including deferred scheduling; not useful as modifier CPU timing. Shared mesh/skin and explicit reduced selection verified. Actual linked native Godot fixture is unrun.
- Actual stock headless demo executed all six switches and completed without errors. Native C++ archive built warning-free but not linked into engine. See raw logs in tests/.

## Integration notes

Keep one node on the same branch and local module. A raw clip sample -> inertialization -> stride/direction and foot lock -> existing uneven-ground plant -> body reactions pipeline is intended; the game supplies movement trajectory and contact metadata. Parts 2–4 add their own tested APIs and editor controls rather than modifying the authoritative actor transform. The new target selection should always request transition before switching states. Delay from pose history must not hold back responsive game input. No merging or source edits outside this module.

