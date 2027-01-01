# Mathdot Overgrowth (opt-in)

Click a wall in the editor, and ivy climbs it: around corners, over edges, along arches, up pillars and statues. The result is ordinary meshes saved with the scene; nothing runs in the game except the leaves' wind in their shader.

![Wall, arch, pillar and statue](pictures/ruin.jpg)
![Close up](pictures/leaves.jpg)
![The same places with young plants](pictures/young.jpg)

## Use

1. Copy `demo/addons/mathdot_overgrowth` into the project's `addons` folder and switch the plugin on. It needs a Mathdot editor with this module; the finished plants don't.
2. In the Overgrowth dock turn on "Grow on click" and click a surface in the 3D view. Undo works.

Settings: length, age, density, branching, upward pull, hanging, leaf size, thickest stem, autumn colors, direction of the light, most triangles, seed. The same seed and settings give the same plant. "Roots" grow downwards without leaves. Above the triangle limit the plant gets thinner, and the dock says so.

It grows on every visible static mesh of the scene within reach: turned, scaled, mirrored, instanced in a MultiMesh, or CSG. Characters and other skinned meshes are left out, and the dock names them.

From a script: see `demo/demo.gd` (`pick`, `grow`, `build` in `baker.gd`).

## What it makes

One mesh of stems, thick where they feed much and green at the ends, with simpler versions from Godot's own simplifier. Leaves in MultiMeshes of about 2 m each, so that parts out of sight are skipped; a leaf has 12, 4 or 2 triangles depending on distance. Young leaves are small and light, leaves deep in the plant are darker. A 5 m plant with the default limit has up to 30,000 triangles at the finest level.

## Demo

    GODOT --path demo
    GODOT --path demo -- --close      # also --arch --statue --far --young --clean
    GODOT --path demo -- --once --shots=/existing/folder

Add `--rendering-driver d3d12` or `vulkan` before the `--`.

## Checked

Built into the full editor on Linux, drawn with Forward+ on software Vulkan. The editor tool was run in the real editor by a script (grow, save, undo), not by hand.

`GODOT --headless --path demo --script res://test_overgrowth.gd`: about 37,000 checks, no failures. Same seed, same plant; no stem crosses a surface or lies deeper in it than its own thickness; every plant stays under its limit; corners are crossed and edges rounded; scaled, mirrored and far away surfaces work; plants are saved and loaded as ordinary nodes. Growing a 5 m plant takes about 26 ms, longest 40 ms, in the editor only.

**Not run yet:** Windows, Direct3D 12, a real graphics card, a real level. The cost of many plants in one picture isn't measured.

## Limits

- Save scenes with much ivy as `.scn`, or the leaves as their own `.res` files: one plant adds about 860 KB to a text `.tscn`, 275 KB compressed.
- Stems of one plant avoid each other, but not those of another plant.
- Leaves are kept out of the wall, but not out of each other.
- The plant doesn't follow if the wall is moved later; undo or delete it and grow it again.

## Changed from Dots' version (41c25910)

Dots' way of following surfaces and checking every stem against the triangles is kept. Drawn, the plants were a few thin strings with diamond-shaped leaves, and one object had to be selected before each click. Growth (many stems that compete for room), leaves, shaders, editor tool, demo and tests are new, and plants have many times more stems and leaves.
