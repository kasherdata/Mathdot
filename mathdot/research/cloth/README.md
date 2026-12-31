# Cloth: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **Points and threads.** Each place on the cloth is a point with a speed. Threads between them don't stretch; soft links across each fold resist bending. A frame is cut into five small steps, and in each step every thread pulls its two ends back to its length once in order and once in reverse order.
2. **Why once there and once back.** With one pass per step, the sheet in `test_solver.cpp` slowly shook itself apart. What a pass leaves over depends on the order of the threads, comes back as speed in the next step, and grows. There and back is the same in both directions, and what is left over fades.
3. **Tethers.** Each point knows how far it is along the cloth to the nearest place that is held, and never gets farther away. A long cape can't stretch even with few steps.
4. **Held to the animation.** Each point also knows where the bones would have it. It may leave that place only so far, and is drawn back softly. This keeps a cape in its shape and untangles it.
5. **The body** is one capsule for each larger bone, wider at one end if the limb is. The width is measured from the vertices that belong to the bone. Cloth is never pushed farther out than it was modeled.
6. **Air** pushes against the broad side of each triangle, not along it.
7. **One cloth over another.** From the mesh as modeled, the node finds which side of the robe the cape is on. In each frame, a point of the cape looks for the nearest point of the robe that faces the same way, and stays on its side. The part of a push that only undoes an overlap doesn't turn into speed.
8. **Back into the mesh.** The graphics card adds up the bones of each vertex, each times its weight. The mesh gets one bone more for each point of the cloth, that holds only the difference between where the cloth is and where the bones have it. So bones plus cloth come out of the usual skinning, and nothing of the mesh is written again. Shadows, motion vectors, TAA and all three renderers work without knowing about cloth.
9. **Nobody waits.** While a frame is drawn, other cores work out the cloth of the next one, for where the bones will be if they go on as they do. What is kept is the difference from the bones, so it still fits when they do something else. Before the next step, the cloth is moved to where the bones really came to be. Without that, every wrong guess shook it.
10. **Four threads at a time.** The threads are sorted, 48 at a time, into groups without a common point, and pulled in fours. Sorting all of them at once would be a little faster, but then a pull reaches only a few points on in each pass: shaken cloth stretched 28 % instead of 15 %. With 48 it is 19 %.
11. **Fewer points than the mesh has** (`most_points`). Points are chosen at an even distance along the cloth: corners first, then open edges, then where it is held, then the rest. Each vertex belongs to the nearest one; where three of these areas meet is a triangle. A vertex follows up to four points around it, with weights that end smoothly. Tried as the default and not taken: a cape of 700 points instead of 1968 is five times cheaper but stiffer, and loses the fine folds.
12. **Rest.** Cloth that hangs still or is out of sight costs next to nothing.

`test_solver.cpp` checks the solver alone: a hanging sheet, the time a strip takes to swing (against Bernoulli's hanging chain), the angle in wind, a sheet over a bar, and hard shaking. The first line of the file says how to run it.

## Sources

- Müller and others, "Position based dynamics", 2007.
- Macklin, Müller and Chentanez, "XPBD: position-based simulation of compliant constrained dynamics", 2016 (links that give a little).
- Macklin and others, "Small steps in physics simulation", 2019 (many small steps instead of many passes).
- Kim, Chentanez and Müller, "Long range attachments", 2012 (tethers).

These are cited from memory of the papers; their ideas were used, not their code.

## Next, if it's worth it

- A piece of cloth that doesn't go through itself.
- Capsules that follow fast limbs between two steps.
- Moving in the editor, to see the settings at once.
