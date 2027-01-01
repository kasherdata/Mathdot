# Opt-in Mathdot ropes and chains

**Validation status: no graphical screenshots and no linked native Godot runtime.** The cloud has no active X11/Wayland display; the immediately preceding work order's ordinary Xvfb/Mesa attempt was denied its local/unix display sockets, so this order did not attempt to bypass that restriction. Here the native module's C++ translation units compiled without warnings, its exact C++ solver ran in standalone tests, and the actual demo and assembly ran in stock Godot 4.8 headless using a separately identified GDScript oracle. The latter is NOT native ClassDB, worker scheduler, Forward+, hardware, or visual verification.

## Use

Build Mathdot with the new module enabled. The optional authored assembly is `demo/rope_receiver.gd` with its test-only `rope_reference.gd` dependency. Attach the assembly script to a Node3D, configure its exported properties, then call `start()` after nodes are in the scene. Native `MathdotRope3D` does the simulation. The reference is never selected without the explicit `start(true)` argument. No other module, existing renderer shader, project default, asset, or Godot physics solver is changed.

    var rope = preload("res://rope_receiver.gd").new()
    add_child(rope)
    rope.anchor_start = rope.get_path_to(mast_marker) # default is own origin
    rope.anchor_end = rope.get_path_to(second_marker) # optional, or local_end
    rope.both_ends = true                            # false: free hanging tip
    rope.rope_length = 3.0                           # world metres
    rope.segments = 16
    rope.radius = 0.025
    rope.chain = false
    rope.material = existing_material               # shared, never edited
    if not rope.start():
        push_error(rope.last_error)
    rope.wind(Vector3(0.5, 0, 0))                    # acceleration m/s^2
    rope.bump(hit_world_position, Vector3(1, 0, 0))  # change of velocity m/s
    print(rope.solver.is_overstretched())

For a hanging lamp choose `both_ends=false` and set `payload` to a separate existing Node3D, with the lamp mesh and light as its children. Its origin follows the last point and local up points up the last segment; the original scale is retained. It must not be an anchor or an ancestor of an anchor. The authored payload offset/orientation is placed in child nodes. The rope does not edit the lamp material or light energy. Physical payload mass/torque and chain-link individual rigid body contacts are not simulated.

Set `contact_mask` to the actor collision layer(s), or call `bump()` explicitly via the game's hit/contact logic. The opt-in Area3D has segment capsule sensors, not solid colliders; body-entry wakes the rope and applies a bounded local velocity impulse using the player's velocity (or a fallback). It does not push the actor or calculate force pairs; no rope-rope/self/terrain collision solver. Contact sensing stays enabled while motion sleeps and therefore still has physics broadphase cost. Use the explicit game contact API for very large populations and disable sensor masks where interaction is unnecessary.

The endpoints are node-relative, so scaled parents, moving platforms and normal scene node transforms are supported; length/radius are explicit world units. A child transform-notification watcher on external anchor nodes wakes the rope only on motion, including when its solver is sleeping. Free the assembly to change topology. Set wind via the API, not a polling wind field. All calls can fail explicitly (bool return; wrapper start/wind/bump provide rejected signal and last_error). Native bounded queue capacity 64 input commands per in-flight snapshot. Handle a false return and retry/coalesce according to game semantics.

## Simulation and rendering

The pure C++ core runs 120 Hz fixed substeps with Verlet damping and a bounded alternating distance-constraint projection (4–32 segments, odd rounds up, up to 48 forward/back sweeps with early exit on 0.2% segment residual). Two anchors initialize a length-matched sagging V then relax; one anchor initializes a vertical hanging line. Gravity is 9.81 m/s². For a physically impossible distance between pins, points span the anchors straight, `is_overstretched()` is true, and actual length exceeds rest length; we do not silently move fixed pins. Teleports larger than max(0.25 m, 0.35 × rope length) explicitly reset velocities/path. Long pauses catch up at most 100 ms per solve, dropping excess time to avoid unbounded stalls. Extreme impulse magnitude >100 m/s or wind >100 m/s² is refused.

Automatic native updates snapshot the solver into one in-flight `WorkerThreadPool` task per active node. Pure numeric worker work never accesses scene objects; main thread checks completion, consumes the result only after finished, replays any bounded/in-order input commands received while pending, emits `points_changed`, and submits another snapshot. This adds normal asynchronous latency (usually at least a physics tick; no latency measurement yet). Inputs are applied at publication boundaries, not retroactively. Calls to `advance()` or `configure()` while busy explicitly refuse. Manual mode is intended for deterministic tests, not crowds. Deletion may briefly wait for its in-flight bounded worker to complete; no physics frame waits on an unfinished worker. Test real scheduler overhead and application-frame latency on native engine before using 50 active high-segment ropes. No claim that per-frame time is guaranteed below 1 ms.

Settled threshold is max point displacement <0.025 m/s equivalent for 0.75 seconds. A sleeping native solver disables physics processing; no per-frame timer, solver tick, geometry rebuilding or camera polling in the assembly. Animation resumes on anchor/contact/wind change. Stable impossible pinned spans also sleep and wake on anchor change. A fixed nonzero constant wind can settle; changing it wakes. Users must distinguish zero rope processing callbacks from whole-engine cost of drawing visible ropes and contact sensing.

The native tube builder transports a frame along the simulated centerline, uses smooth radial normals, seam UVs and twisted rings; the original procedural demo material adds three helical fiber bands. It creates 10-side and 5-side geometry. Chain draws linked oval tori, alternately rotated 90°, using two reused MultiMeshes, detailed links and lower-detail doubled-length links with fewer vertices. Both distances use Godot Forward+ visibility-range self-fade with 3 m transition margins at the authored boundary; no per-frame rope LOD controller, including when asleep. Whether the actual transition is visually invisible requires Forward+ inspection; no claim it has been measured. Lower link LOD is a geometric approximation, not individual links stretched physically. Tubes are initially allocated on start and recreated only on queued motion updates; shared materials always belong to the caller. For a normal-mapped material author a tangent-supported variant; the original fixture uses smooth radial normals and procedural albedo only.

Main-thread geometry publication is queued centrally with at most four updates and a 0.75 ms soft budget per frame, no polling once empty; multiple simulation results coalesce while pending. It can lag under crowd load, and a single mesh/resource update or payload transform can still exceed the soft budget on some platforms. Chain mesh resources and MultiMeshes are reused. Capsule sensors are attached to the update path and may lag the latest solver positions. Payload transforms update immediately on completed simulation, independently of render queue. Do not use for latency-critical rigid collision or massive dense moving ropes without native profiling.

## Demo

Original geometry only: dock/ship rigging, chain bridge railing, a suspended lantern whose own omnidirectional light follows it, and a capsule character that walks into its sensor, with an additional labeled direct bump input. Play camera around 14 m from center; `--close` focuses the lamp. The demo uses bounded original geometry without game assets.

    GODOT --headless --path modules/mathdot_ropes/demo --script res://test_ropes.gd
    GODOT --path modules/mathdot_ropes/demo --rendering-method forward_plus --rendering-driver vulkan -- --once --shots=/absolute/existing/output
    GODOT --path modules/mathdot_ropes/demo --rendering-method forward_plus --rendering-driver d3d12 -- --once --shots=/absolute/existing/output

Create distinct output folders and add `--close` for the close-up runs. Use Xvfb/Mesa software Vulkan on a cloud host that permits its display sockets; the commands capture actual viewport images at three stages. **No screenshots are claimed here**. Do not generate substitutes. Recheck actual native worker, contact and LOD transitions with these commands before merge.

Stock-only fixture:

    godot --headless --path modules/mathdot_ropes/demo --script res://test_ropes.gd -- --reference
    godot --headless --path modules/mathdot_ropes/demo --fixed-fps 60 --max-fps 60 -- --reference --once

## Measured evidence (cloud CPU)

- Exact standalone compiled C++ core: `g++ -O3 -std=c++17 tests/core_test.cpp -o core_test && ./core_test` from module directory. 2352 checks; maximum observed relative total-length error 0.121102% on the ordinary cases, 30/120 Hz maximum static-anchor position difference exactly 0 in the tested trajectory; 20 Hz and teleport checks pass. 200 settled ropes executed zero additional solver steps. A first 50-active 16-segment ordinary step batch measured 0.495 ms on one run, not an integrated frame.
- Independent adversarial moving anchor sweep: `tests/stress.cpp`, 18 combinations of segment count and span including coincident, 2.97 m tight and impossible >3 m spans, 120 frames each. Feasible worst relative error 0.593025%, zero >1% cases. Infeasible samples are explicitly excluded from 1% checks; no physically impossible claim.
- Raw synchronous crowd stress `tests/perf.cpp`, 60 batches at 50 active ropes, 16/32 segments and 2/2.97 m spans: mean 2.03–9.53 ms, peak 17.31–18.31 ms on this run; these are individual-host timings, variable under concurrent load. This adverse result motivated actual native automatic worker offload. Do not interpret as automatic worker or GPU speed.
- Official Godot 4.8 headless **reference**: 1674 checks, zero failures; actual transform watcher, actor body entry, shared material, 50 simultaneous assemblies whose render jobs drain, actual separate lamp light follows moving payload, no per-frame callbacks on 200 sleeping solver nodes over 10 physics frames. Static-anchor comparison 30/120 Hz difference zero; relative length error 0.121095%. Native-only test path additionally drives 50 high-segment worker nodes with moving anchors, checks progress/length; that path remains unrun.
- Headless demo ran end to end with accepted explicit bump, final hanging length 2.251454 m vs 2.25 m target (0.065% relative); no script errors. Actual sensor wake validated separately. Raw logs under tests/.
- Native module compile+archive succeeded warning-free; see `tests/native-compile.txt`. No linked native engine run or actual graphics readback. Resume with Windows Vulkan/D3D12 and valid graphical cloud host.

All source code, arrays and geometry in this module were authored specifically for Mathdot. No external asset or engine code imported.
