# Mathdot set dressing (opt-in editor tool)

**No native Forward+ screenshot or linked Mathdot run.** The cloud has no permitted display; earlier Xvfb local socket binding was denied. Below are actual Godot 4.8 headless instantiated geometry recordings, rendered independently with a simple CPU z-buffer. Native translation units compile against pinned Mathdot headers; standalone C++ layout and actual Godot resource/reference tests ran. Native ClassDB calls and editor button interaction need the linked-engine pass.

## Install and use

Build with `module_mathdot_set_dressing_enabled=yes`. Copy `demo/catalog_item.gd` and `demo/dressing_editor.gd` into an editor project. Attach the latter to an empty Node3D placed at a room's floor corner, with local X/Z directed along the walls and unit scale. The designer supplies the actual prop PackedScenes, stable IDs, semantic kinds, and front convention (-Z or +Z). Each catalog item is a `MathdotDressingProp` resource. Bounds come from the actual transformed LOD0 mesh instances, aggregating all triangle surfaces (including nested non-origin and scaled props), not the name or a guessed primitive size. The original PackedScene, mesh, LOD, material and asset components remain unchanged; instantiate in the authored scene and place the wrapper at the solved center/bottom. Nontriangle or skinned geometry explicitly refuses. Setup assumes static prop contents do not run scripts that move/resize their meshes.

Choose a purpose, width/depth, doors, clearance radius, triangle budget and seed. The door coordinates are in the room's X/Z plane, at the boundary opening center; openings assumed at least twice the clearance radius. Bake button calls native `MathdotSetDressing.bake` in the **editor only**. There is no _process, runtime autoload, renderer edit, automatic node hook or background thread. Save the generated ordinary scene children. Move/rotate a generated wrapper manually and add its child name to `locked_names` before rebaking. Quarter turns and unit wrapper scale only; nested catalog assets may be scaled arbitrarily. Lock a supporting table before its cups so that locked support indices remain valid. Invalid locked layouts return before replacing children; missing rule slots are reported explicitly. Undo is not integrated; save a scene revision before rebaking. Generated children only are replaced; ordinary existing children remain untouched, but are **not automatically treated as obstacles**. Represent immovable obstacles as catalog placements and lock them.

Preset recipe kinds: bedroom bed/cabinet/table/chair/cup/rug, kitchen counter/cabinet/table/chair/cup/pot, tavern counter/table/chair/cup/crate, storeroom cabinet/crate/barrel/table/pot, study cabinet/table/chair/book/cup. Exterior recipe: workshop counter/tools, crates, pebbles/leaves/straw along walls, puddles and moss at **designer-supplied low/shade points**, not an automated light or terrain analysis. The exterior tool currently dresses a rectangular flat yard, and does not create broken models, liquids, grime or physical weather. Bring the appropriate asset. Floor must be a horizontal support plane.

Readable custom rules replace the preset:

```gdscript
[{"kind":"table","count":2,"anchor":"floor"},
 {"kind":"chair","count":4,"anchor":"seat"},
 {"kind":"cup","count":4,"anchor":"top"}]
```

Anchors: floor, wall, seat (face table), top (table or counter), low (authored spots), shade (authored spots). Rules are ordered; make supports before their dependents. Use one rule per kind when locked counts are important. Supports assume a flat rectangular top at the actual mesh AABB maximum Y; tables with above-top lamps, unequal surfaces or hollow geometry need a separate authoring proxy/asset. This is not arbitrary collision shape seating, or a rigid-body gravity simulation. Exact bottom-to-floor or bottom-to-authored-top support and conservative AABB separation are enforced; props with holes may be refused unnecessarily. Door access is a conservative 2D grid, not a guarantee for every navigation agent, all furniture interaction points, or the project's real collision/navmesh.

## Algorithm

Independent bounded rejection sampling via a platform-independent unsigned-integer SplitMix sequence, quarter rotations, 96 attempts per requested slot, 128 output cap, 256 catalog entries, 64 rules, 32 doors, 64 low/shade annotations, 30,000 navigation cells. Each admitted placement respects room envelope, actual input triangle cost, disjoint 3D boxes, support top, central door-connected free-space component. The conservative clearance raster covers the whole sampled cell against inflated obstacles; four-neighbor flood-fill forbids diagonal corner cutting. A door-to-interior clearance corridor is checked separately. Table layouts require extra 55 cm table-table spacing; chairs and tabletop items favor the least populated compatible supports, preventing an empty table beside an overcrowded table. When constrained, the tool returns missing slots rather than moving locked props or creating intersections. No continuous optimization or optimal guarantee.

Published background: Merrell, Schkufza, Li, Agrawala, Koltun, [Interactive Furniture Layout Using Interior Design Guidelines](https://graphics.stanford.edu/projects/furniture/), SIGGRAPH 2011. Their functional and visual layout criteria motivate circulation and furniture relation rules; our code is an independently implemented seeded hard-constraint sampler, not their Monte Carlo optimizer or their models. Original synthetic fixture geometry only. No third-party code/assets licensed or committed.

## Actual visual check

![Twelve distinct rooms recorded from headless Godot](visual/room-grid.jpg)

![Tavern closer view](visual/tavern-close.jpg)

[Actual geometry camera movement](visual/tavern-camera.gif)

The exact Godot scene recordings (all box world transforms, shape sizes, material colors) are in `visual/recorded-scenes.zip`; `draw.py` is a separate CPU perspective rasterizer. The renderer's artificial gray background/simple one-direction face shading is not Forward+, lighting, shadows, texture or LOD fidelity. The camera at the gameplay overview is about 13.7 m from center, FOV 40°. The closer view is about 9 m and exposes placement; camera movement samples the same fixed baked room, no regenerated objects.

I inspected the Library of Congress 2019 photograph [Common room inside Wetherburn's Tavern, Carol M. Highsmith](https://www.loc.gov/pictures/item/2020724449/) (image not copied). It shows wooden chairs aligned to tables, a large cabinet/wall focus, visible objects on tabletops and carefully arranged functional spaces. Our first generated images had an empty table beside overcrowded seating; adding table separation and least-filled seat/top anchor ranking fixed that visible distribution issue. Final pictures have separated table groups with seating and mugs on every table, but the block demo still looks sparse and artificial relative to the real photo: no authored architecture, molding, contents, realistic chair/cup meshes, or texture detail. The tool generates plausible spatial arrangement, not photo-realistic room content. Real supplied assets, author annotations and art direction are decisive. Do not claim Unreal-quality graphics or visible LOD behavior from this fixture.

## Tests

From module root:

```
g++ -std=c++17 -O2 -Wall -Wextra tests/core_test.cpp -o core_test
./core_test demo/layouts.json
g++ -std=c++17 -O2 -Wall -Wextra tests/stress.cpp -o stress
./stress
godot --headless --path demo --script res://test_dressing.gd -- --reference
godot --headless --path demo -- --room=4 --record=/absolute/path/room4.json
```

Without the reference flag, the fixture requires the linked native MathdotSetDressing class and asks it to independently produce placements from the same room/seed catalog; test parity against the standalone results. This native ClassDB path was not run. For demo, compiled fixture `layouts.json` is loaded by actual stock Godot so that the exact native-core placements feed real MeshInstance3D geometry; no alternate layout algorithm. For real native visuals run the same demo using a linked executable with `--rendering-method forward_plus --rendering-driver vulkan` or `d3d12` (Windows), `--room=0` through `--room=11`, and `--close`.

Actual measured results:
- 245 C++ assertions/controls across 12 rooms, 194 placements, zero missing. Same seed byte-equivalent values, preserved locks, no intersections, both doors reach the center. 303 additional standalone controls over 300 independently seeded rooms, 4,850 placed props, zero unfilled slots; moved locked bed stayed fixed, blocked doorway refused, unavailable exterior annotations reported.
- 2,221 actual Godot stock headless checks: independent AABB support/overlap, finer 10cm navigation flood-fill for both doors, distinct 12 layouts, triangle counts, actual transformed two-surface shared material asset with indexed LOD fixture, source resources unchanged. Exact reference path only, not linked native.
- Actual 12 instantiated demo rooms ran cleanly, 194 props from one catalog, six purposes in two distinct seeds. See tests/demo.log and visual record archive.
- 300 standalone editor solves took about 481 ms total on this cloud run (about 1.6 ms per room average; does not include actual mesh snapshot or scene creation). Synchronous **editor** action only; avoid invoking a heavy bake in play mode. Native archive compiled warning-free against pinned headers. No runtime CPU or GPU measurements, no actual PC run.
- Remaining: native editor/lock/scene ownership interaction, real assets with topological irregularities, custom room footprints, floor heights and terrain attachment, uninterrupted editor work for very large rooms, actual navigation mesh integration, actual game camera/LOD and both Forward+ Windows drivers. Preset rooms intentionally require explicit authored semantics rather than guessing their use from meshes.
