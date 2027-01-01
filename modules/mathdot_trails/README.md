# Mathdot weapon and lightning trails (isolated module)
Original MIT code; no third-party code or game assets. Add this module at
`modules/mathdot_trails/` in a Mathdot source tree and build normally (it is
discovered by SCons). Does not change existing renderer, global settings, or
materials. Native classes exist only if the module is built and 3D is enabled.

## Weapon
Add `MathdotWeaponTrail3D` to a scene and assign its `blade_base` and
`blade_tip` NodePaths to the two blade marker nodes. They are sampled once per
process frame, in world space. Adjust `width` (scale of marker separation),
`lifetime` in seconds, `sample_rate` (fixed reconstruction Hz), `color`,
and `enabled`. Disabling clears history at once. To end a swing, turn off
`emitting`: the drawn part fades out, and the next swing starts a new ribbon.
`end_width` narrows (or widens) the ribbon as it ages. External animation/testing systems
may instead call `sample_blade(base_world, tip_world, monotonic_time_seconds)`
with processing disabled. `clear()` resets the clock/history when changing
the time domain. Marker order must remain consistent (base/tip, never swap).
Past observations are reconstructed with cubic Hermite interpolation, bounded
central secants and a fixed time grid; newest interval uses one-sided secants
and may be revised on arrival of the next observation. Input must contain
enough information: no trail algorithm can recover a completely unobserved
turn (e.g. a full revolution between samples). Long input gaps clear history
instead of inventing motion. A reversed edge pair is skipped to avoid a
bow-tie ribbon. Ordinary alpha MIX, not additive overlap, avoids additive
bright spikes; true 3D self-intersections and sorting are not removed.

## Lightning
Add `MathdotLightning3D` and set target_paths (ordered NodePaths relative to
node) or points (ordered world-space Vector3 array); two points suffice.
When paths are provided, all must resolve. `seed`, `segments`, `branch_count`,
`displacement`, `flicker_hz`, `width`, `color`, `light_count`,
`light_energy`, and `light_range` control the effect. Set flicker_hz=0 for
static geometry; rebuild(tick) enables deterministic manual stepping with
processing disabled. Limits: 33 points/32 spans, 64 subdivisions per span,
8 branches per span, 16 nonshadowing lights. Every primary span starts and
ends exactly on its targets. Camera-facing edges keep their side sign
consistent; degenerate/reversed quads are omitted. Lights are pooled and
shared total energy is distributed over them; set count zero to avoid them.
Use arbitrary RGB color (HDR base color if your renderer supports it), alpha
MIX, not additive. The effect isn't an actual electromagnetic simulation.

Both use the same triangle ribbon generator and reuse a capacity-grown
ArrayMesh and its GPU vertex/attribute regions. Only growth creates a mesh
resource, not normal updates. Unused triangle tails degenerate, disappear,
and are hidden when empty. An active AABB follows geometry and position
buffers are in world space; the internal mesh ignores its owner's transform. Upload is 16 bytes
per rewritten vertex (12 float32 position bytes + 4 RGBA8 bytes); capacity
grows geometrically and unused old positions are overwritten only as needed.
CPU scratch and GPU driver copies/queues still cost time. Lightning branch
polyline generation allocates small CPU vectors each update; no claim of
zero allocations. No renderer-level or private asset dependencies.

## Demo and tests
From the source root (substitute your actual Mathdot binary):
```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror modules/mathdot_trails/tests/core_test.cpp -o /tmp/trails-core
/tmp/trails-core
godot --headless --path modules/mathdot_trails/demo --script "$(realpath modules/mathdot_trails/tests/native_test.gd)"
godot --path modules/mathdot_trails/demo --rendering-method forward_plus --rendering-driver vulkan
# On Windows call the built console executable, --rendering-driver d3d12
# or vulkan, and inspect both views at 1280x720.
```
Demo animates four identical blade marker paths (slow and fast at separately
scheduled 30/120 observations), and five anchored lightning targets with
two branches per span and four lights. Rendered frame rate may be independent
of synthetic observation rates. The game camera is ~17m and 42° FOV; inspect
at typical play camera and close with a real GPU, including movement around
bolt and blade axis. Use ordinary game trail as comparison. Disable/enable
each effect at fixed camera/scene, then profile GPU/CPU and lights separately
with a stable build and repeated ABBA; no timings are asserted here.

Standalone core test, compiled and executed on cloud Linux g++:
30/120 at 240Hz grid, 241 edges for each original analytic swing:

| Swing speed | Maximum endpoint discrepancy | RMS |
|---|---:|---:|
| 1.5rad/s | 0.000247871m | 0.0000421422m |
| 4.5rad/s | 0.00227765m | 0.000388689m |
| 7.0rad/s | 0.00594219m | 0.00100248m |

 Reversed edge suppression, finite geometry,
long-gap reset, lifetime expiration, all five anchor points, deterministic
seed, changed seed/tick and camera-facing ribbon pass. The metric compares
resampling, not rendered imagery. Both native source translation units passed g++ C++17 syntax-only compilation
against Mathdot a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c generated headers;
coordinated targeted SCons Linux editor compile and static library link passed.
Both GDScript scripts parse under official stock Godot 4.8; XML docs are well
formed. Full engine executable link/native fixture execution, actual render, Windows/D3D12
and Vulkan device timings not yet executed.
No real GPU/owner PC work; no production integration or default enablement.
