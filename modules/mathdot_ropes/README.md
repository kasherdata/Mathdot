# Mathdot Ropes (opt-in)

Ropes, chains and hanging lamps: they sag by their real length, swing, blow in the wind, get pushed aside by people, and cost nothing while they hang still. One node, `MathdotRope3D`. A scene without it is unchanged.

![A lantern pushed aside by a walking character, and a chain](pictures/lantern-and-chain.jpg)
![A rope close up](pictures/rope.jpg)

## Use

Add a `MathdotRope3D`. It hangs from its own place, or from `start_node`.

- `rope_length`, `radius`, `look` (Rope or Chain). Lengths are in metres of the world, whatever the scale of the parents.
- `fixed_end`: on, the other end is held at `end_node`, or at `end_offset` if there is none. Off, it hangs free. Both nodes may move; the rope notices by itself.
- `hanging_node`: a lamp, a hook, a bucket. Its origin is tied to the free end, its authored turn and scale are kept, and everything under it, lights too, swings along. `hanging_weight` is how much heavier it is than the whole rope; `hanging_radius` lets people bump into it.
- `wind` (acceleration, m/s²) and `gusts` (0 steady, 1 strong). A steady wind lets the rope come to rest; gusts never do.
- `collision_mask`: the physics layers of the people who push it aside. 0 (default) makes no sensor at all.
- `damping`: 0.5 keeps a lamp swinging for about 20 s.
- `material_override`: the demo's `rope_fiber.gdshader` draws three twisted strands. Without one the rope is plain.
- From code: `apply_impulse(place, velocity)` for a hit, `configure()` and `advance()` for a rope without nodes.

A player who is teleported, or a door that jumps, takes the rope along without whipping it.

## Demo

A ship's rigging in the wind, a chain railing, and a lantern that a walker bumps into.

    GODOT --path demo
    GODOT --path demo -- --close          # the lantern
    GODOT --path demo -- --railing        # the chain
    GODOT --path demo -- --rigging        # a rope close up
    GODOT --path demo -- --once --shots=/existing/folder
    GODOT --path demo -- --body=res://your_character.tscn

Add `--rendering-driver d3d12` or `vulkan` before the `--`.

## How it works

Fixed steps of 1/120 s, so 30 and 120 pictures a second move alike; at most 0.1 s is caught up after a stall. The lengths of all pieces are solved together as one band matrix instead of by many passes, so a rope doesn't stretch and a step stays cheap. A rope with two ends starts as the exact hanging curve. Drawing blends between physics ticks. The tube and the links have coarser versions, chosen by size on screen like any imported mesh.

## Checked

Built into the full editor on Linux, drawn with Forward+ on software Vulkan.

- `GODOT --headless --path demo --script res://test_ropes.gd`: 375 checks, no failures. Largest length error 0.0007 %; 30 and 120 pictures a second end at the same place; 20 pictures a second and teleports stay stable; 200 sleeping ropes do no step.
- `g++ -O3 -std=c++17 tests/core_test.cpp -o core_test && ./core_test`: 2,352 checks. Under deliberately hard cases (almost taut, heavy weight, 32 pieces) the largest length error is 1.01 % in one frame.
- A lamp swings with the period that physics gives (2.98 s, pendulum formula 3.01 s).
- 50 moving ropes: 0.06 to 0.07 ms a tick for the simulation on the cloud's processor, and about 1.7 ms a frame altogether for ropes in gusty wind (0.5 ms for chains), mostly for building the tubes.

**Not run yet:** Windows, Direct3D 12, a real graphics card. For times there: `GODOT --path demo --script res://time_ropes.gd` and the same with `-- --chain`.

## Limits

- Ropes don't touch walls, the ground or each other, only the people on `collision_mask`, as upright capsules. The person isn't slowed down.
- A wind-blown rope gives no motion vectors, so temporal smoothing may blur fast thin ropes slightly.
- Keep gusts for ropes that can be seen; every rope in gusts is rebuilt each frame.
- A chain's links are drawn, not simulated one by one.

## Changed from Dots' version (6bfd551d)

Dots' version passed its tests but wasn't drawn. Drawn, it showed: a pushed lamp stopped dead instead of swinging; every rope began as a V and flailed on load; chain links were stretched; the curve had kinks; motion was jerky; and 50 ropes took 2 to 9.5 ms. Simulation, drawing and node were rewritten, and the GDScript assembly was replaced by the one native node.
