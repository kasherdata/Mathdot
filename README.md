# Mathdot

**Godot 4.8 with forty-seven bug fixes and optimizations, and new built-in tools for games, most of them based on published math.**

Mathdot is an unofficial fork of [Godot Engine](https://github.com/godotengine/godot). It is not affiliated with or endorsed by the Godot Foundation or the Godot project. Godot's own introduction is in [README.godot.md](README.godot.md).

## Why this is a fork

- **The code here was written by an AI** (Claude, made by Anthropic). Godot [does not accept AI-written code](https://godotengine.org/article/contribution-policy-2026/), so these fixes can't be offered to Godot, and please don't submit them there either.
- **The person behind this repository is a vibecoder** who took math up to Calculus 2. Most of the math here is utterly arcane to him. He can't explain it line by line, so he won't pretend to in a code review.

That leaves the tests and the sources as the reasons to trust any of it. Each fix comes with a test that fails on official Godot 4.8 and passes here, and [SOURCES.md](mathdot/SOURCES.md) lists the papers. No human expert has reviewed the code.

## Metal reflectance review (brief 119)

This combined integration review adds optional F82 edge reflectance on per-pixel GGX metal materials, with direct, environment and LTC area-light integration. Existing materials are off by default. See the [measurement, implementation, and test status](mathdot/checks/metal-fresnel/README.md); end-to-end GPU rendering and device parity are still required before release.

## Combined review features

Includes matchup decomposition (93), finite-state regex (96), sparse clue search (113), opt-in F82 reflectance (119), closed-mesh grooming (132), and benchmark-only findings for 110/112. Combined native Linux editor/test build passed all 1,618 selected cases and 1,627,472 assertions (six Unix-domain socket cases unavailable here and three default skips). The five public scripting checks and the standalone EGL reflectance reference passed; full graphical engine/device validation is outstanding. The separate review branches document individual evidence.

## What is different

Each fix is one commit, so it can be read, taken or dropped separately.

| Fix | What goes wrong in official 4.8 | Based on |
| --- | --- | --- |
| Position keys | Importing an animation cuts corners that are taken at constant speed | Code from an open Godot pull request |
| Rotation keys | Importing an animation can turn a rotation the wrong way, up to 180° off | [Papers](mathdot/SOURCES.md#2-rotation-keys) |
| Small angles | Rotations up to 0.02° read as 0 | [Lecture notes](mathdot/SOURCES.md#3-small-angles) and an open Godot pull request |
| Segments | The closest points between segments of a few centimetres are wrong. Small capsules in Godot Physics rely on them | Plain bug fix |
| Rays and triangles | Rays pass through triangles of about 3 mm | [Paper](mathdot/SOURCES.md#5-rays-and-triangles) and an open Godot pull request |
| Small polygons | Polygons of about 1 cm are split into overlapping triangles | Plain bug fix |
| Delaunay triangulation | Triangles overlap when points nearly share a circle | [Papers](mathdot/SOURCES.md#7-delaunay-triangulation) |
| Seamless noise | Contrast drops to about 73% in the blended band | [Paper](mathdot/SOURCES.md#8-seamless-noise) |
| Cubic image resizing | HDR images aren't interpolated, and shrinking leaves false patterns | [Paper](mathdot/SOURCES.md#9-cubic-image-resizing) |
| Blending animations | The pose depends on which clip comes first, by up to 27° when two 80° turns are mixed | [Papers](mathdot/SOURCES.md#11-blending-animations) |
| Light on stretched bones | The light on a character is up to 57° off where a bone is stretched or squashed in one direction | [Textbook formula](mathdot/SOURCES.md#18-light-on-stretched-bones) |
| Sound analyzer | Short sounds, such as drum hits, can go almost unseen by the spectrum analyzer | [Paper](mathdot/SOURCES.md#16-sound-analyzer) |
| Paths over roads | Paths miss cheap roads: with roads at half the cost, half of the paths on a grid aren't the cheapest | [Paper](mathdot/SOURCES.md#19-cheap-roads) |
| Spin of small bodies | In Godot Physics, a 3 cm body made of several shapes spins 40% too slowly and around the wrong axis | [Paper](mathdot/SOURCES.md#20-spin-of-small-bodies) |
| Collision shapes | Outlines are cut into about 13% more convex pieces than needed | [Paper](mathdot/SOURCES.md#21-fewer-collision-shapes) |
| Smooth surfaces | Smooth normals made by `SurfaceTool` depend on how a surface is split into triangles, by up to 12° on an uneven sphere | [Paper](mathdot/SOURCES.md#26-smooth-surfaces) |
| Twist along curves | The up vectors of a 3D curve depend on its bake interval | [Paper](mathdot/SOURCES.md#27-twist-along-curves) |
| Faster sound analyzer | Not a fault, but the spectrum analyzer calculates twice as much as it has to | [Paper](mathdot/SOURCES.md#30-faster-sound-analyzer) |
| Particle turbulence | Turbulence pushes particles in directions that are about 2° off, and up to 8° at times | [Paper](mathdot/SOURCES.md#33-particle-turbulence) |
| Visibility checks | Not a fault, but the tree that finds visible objects and lights has boxes that overlap more than they have to | [Papers](mathdot/SOURCES.md#34-visibility-checks) |
| Sorting what gets drawn | Not a fault, but sorting thousands of surfaces for every frame takes several times longer than it has to | [Book and paper](mathdot/SOURCES.md#35-sorting-what-gets-drawn) |
| Sounds at another pitch | Speeding a sound up adds false tones, which can be as loud as the sound itself | [Paper](mathdot/SOURCES.md#36-cleaner-pitched-sounds) |
| Twisted limbs | Wrists and shoulders get thinner where they twist, by 29% halfway through a 90° twist | [Paper](mathdot/SOURCES.md#37-limbs-that-keep-their-thickness-where-they-twist) |
| Eight bones per point | `SurfaceTool` could never make such meshes | [Bug fix](mathdot/SOURCES.md#38-meshes-with-eight-bones-per-point) |
| Navigation routes | Agents sometimes pass an obstacle on the wrong side. Routes were 2% too long on average in the tests, and up to 27% | [Paper](mathdot/SOURCES.md#39-the-shortest-route) |
| Lightmaps | Baked light gets darker with more rays, by 7.5% at the highest quality in a test room | [Paper](mathdot/SOURCES.md#40-lightmaps-that-got-darker-with-more-rays) |
| Baked light on bumpy surfaces (optional) | Directional lightmaps are off by 15% on average on strong bumps in a test, and too dark on flat walls | [Paper](mathdot/SOURCES.md#41-baked-light-on-bumpy-surfaces) |
| Crossing glass and smoke (optional) | Where transparent objects cross, one covers the other everywhere. In a test with crossing panes, 57% of the pixels were wrong | [Paper](mathdot/SOURCES.md#42-crossing-glass-and-smoke) |
| Clear voices at another pitch (optional) | The pitch effect made voices hollow. In a test, they were 10% to 65% off from the right sound, and are now 1% to 5% off | [Paper](mathdot/SOURCES.md#43-clear-voices-at-another-pitch) |
| Searches that give up say so | `RegEx` reports "not found" for text that is there, when a pattern takes too long | [Plain bug fix](mathdot/SOURCES.md#44-searches-that-give-up-say-so) |
| Less work for flat areas (optional) | Skies and plain walls are shaded in as much detail as everything else. In a test scene, less than half of the shading work gives nearly the same picture | [Paper](mathdot/SOURCES.md#45-less-work-for-flat-areas) |
| Name patterns | `match()` and `find_child()` can freeze for seconds when a pattern has several `*` | [Known method](mathdot/SOURCES.md#46-name-patterns-that-cant-freeze-a-game) |
| Similar texts | `similarity()` can be above 1, and changes when the texts are swapped | [Plain bug fix](mathdot/SOURCES.md#47-similarity-between-0-and-1) |
| Spot lamp shadow softness (optional, brief 141) | Corrects perspective and blocker-distance math for sized spot lights; the blur no longer depends on the range setting in the geometric check | [Plain geometry fix](mathdot/SOURCES.md#spot-lamp-shadow-softness-brief-141) |
| Spring bones (optional) | Hair and tails on spring bones move differently at 30 and at 120 FPS | [Worked out here](mathdot/SOURCES.md#17-spring-bones) |
| Weight and balance of 2D shapes (optional) | 2D polygons and capsules turn as if they were rectangles, and polygons balance around the wrong point | [Paper](mathdot/SOURCES.md#12-weight-and-balance-of-2d-shapes) |
| Springs that keep swinging (optional) | In Jolt Physics, springs of a generic 6DOF joint lose their swing even with zero damping | [Papers](mathdot/SOURCES.md#13-springs-that-keep-swinging) |
| Hanging objects that keep swinging (optional) | In Jolt Physics, a 1 m pendulum loses 73% of its energy in a minute without any friction. Here it loses less than 1% | [Papers](mathdot/SOURCES.md#14-hanging-objects-that-keep-swinging) |
| Particles that spread evenly (optional) | Half of the particles from a sphere start in the inner half of its radius, where 12.5% belong, and a 45° spread reaches up to 60° | [Book](mathdot/SOURCES.md#15-particles-that-spread-evenly) |
| Drag (optional) | Bodies slow down more at a low physics tick rate than at a high one | [Worked out here](mathdot/SOURCES.md#22-drag-at-any-tick-rate) |
| Sound filters (optional) | Low-pass and high-pass filters are twice as steep as they say, and muffle more the steeper they are. Band-limit filters do almost nothing | [Paper](mathdot/SOURCES.md#23-sound-filters) |
| Equalizers (optional) | Equalizers change the sound by up to 5.9 dB with all sliders at 0 | [Paper](mathdot/SOURCES.md#24-equalizers) |
| Even lines of text (optional) | Not a fault, but the last line of a text is often a single word | [Paper](mathdot/SOURCES.md#25-even-lines-of-text) |
| Tumbling objects (optional) | Long and flat objects spin steadily around any axis, where real ones tumble and flip over | [Paper](mathdot/SOURCES.md#28-tumbling-objects) |
| Cleaner distortion (optional) | Distorted high notes get false tones that don't belong to them | [Paper](mathdot/SOURCES.md#29-cleaner-distortion) |
| Even cones for VoxelGI (optional) | Light from one side is spread too evenly over a surface | [Worked out here](mathdot/SOURCES.md#31-even-cones-for-voxelgi) |
| Reaching far targets (optional) | Arms and legs that are almost stretched out need dozens of `FABRIK3D` iterations | [Paper](mathdot/SOURCES.md#32-reaching-far-targets) |
| Corrected SDFGI (optional) | Directional light probes have biased sampling and normalization | [Brief 138](mathdot/research/picture-quality/briefs-135-to-141.md#138-live-bounced-light-equal-areas-and-true-directions) |
| Sharper TAA in motion (optional) | Repeated history interpolation blurs moving detail | [Brief 136](mathdot/research/picture-quality/briefs-135-to-141.md#136-anti-aliasing-that-stays-sharp-in-motion-repeated-interpolation) |
| Mipmaps (optional) | Detailed color textures darken with distance | [Standard](mathdot/SOURCES.md#10-mipmaps-that-average-light) |

Some of them are also faster. Triangulating 8,000 points takes 4 ms instead of 370 ms, and enlarging a 1024 px image to 2048 px with cubic filtering takes 63 ms instead of 230 ms. Shrinking with cubic filtering is slightly slower, because it now does the work it skipped. In rough timings, turbulence takes a bit over a third of the graphics time, and finding what a line hits takes 12 to 35% less time. On a quiet computer, sorting 20,000 visible surfaces takes 0.14 ms instead of 0.96 ms, and 2,000 surfaces 0.013 ms instead of 0.081 ms, with identical pictures.

## What is new

These tools are part of the engine. Any script can use them, and each has a page in the editor's help. They don't change anything in existing projects.

| Class | What it is for |
| --- | --- |
| `MathdotSpring` | Smooth following for cameras and menus that is the same at any frame rate and can't blow up |
| `MathdotMove` | Lifts, cranes and cameras that speed up, brake and stop exactly at their end, as fast as their limits allow |
| `MathdotSway` | Natural random sway, such as breathing or a handheld camera, of the same size at any frame rate |
| `MathdotTracker` | Steadies a shaky signal, such as a VR hand, without trailing behind it |
| `MathdotGait` | Walks for creatures with any number of legs, that recover from stumbles and lost legs |
| `MathdotSpin` | Thrown objects that tumble and flip over as in reality |
| `MathdotMotion` | Aiming at moving targets, the shortest drive with a turning circle, balls that curve, keeping balance, and staying out of pits |
| `MathdotRandom` | Fair mazes, caves that always connect, shuffles of huge lists, evenly spread points, true loot odds, opponents that can't be out-guessed, fair sharing of loot, bird calls or thunder in natural bursts, cards of which any two match once, sliding puzzles that can always be solved, frost, and rare events among a million things |
| `MathdotLootTable` | Draws from huge loot tables with exact odds, in the same time as from short ones |
| `MathdotSchedule` | Regular updates for hundreds of enemies that never bunch up in one frame |
| `MathdotSequence` | Random orders of rooms, waves or cards that always obey your rules |
| `MathdotTiles` | Tile maps whose sides fit, that never get stuck halfway |
| `MathdotGraphs` | Circuits, choke points, traffic that avoids jams, the smallest barricade, routes from different sides, formations without collisions, where to put cameras, rooms where a player can dodge forever, and wobbly frames |
| `MathdotCrowdFlow` | Crowds of thousands that jam at doors and flow around walls |
| `MathdotTerrain` | Mountains with real rivers, the important peaks and passes, small files for heights that keep cliffs sharp, and spots and stripes for skins |
| `MathdotWind` | Wind that goes around buildings |
| `MathdotWater` | Floods, broken dams and waves on a map of heights, and lakes that stay still |
| `MathdotShapes` | Hanging cables, a check for ropes that slip through each other, dice that land on a chosen number, tiles that never repeat, square tiles around a ring, fewer tiles to draw, and smaller texture sheets |
| `MathdotSurface` | Walking distances and directions over any mesh, such as a planet or a cave ceiling |
| `MathdotStateCoder` | Sends where things are in about 2 bytes per character instead of 36 |
| `MathdotStateDiff` | Finds which of thousands of objects differ between two computers, with about 18 bytes for each difference |
| `MathdotRepair` | Extra packets that can stand in for any others that get lost |
| `MathdotExact` | `sin`, `cos`, `exp` and others that give the same bits on every computer, and sums whose order doesn't matter |
| `MathdotScentTracker` | Searches for a stationary hidden game object from sparse clues, balancing likely locations against unexplored ones |
| `MathdotRegex` | Tests whether a regular text pattern matches without exponential backtracking; optional, existence only |
| `MathdotGroom` | Extends sparse grooming strokes over a clean closed mesh as tangent directions (review candidate) |
| `MathdotText` | Finds the right name in spite of typos |
| `MathdotStatistics` | Waiting lines, balance tests that stop early, few test runs that cover every pair of settings, how long to keep unused things loaded, fair votes on the next map, and separating character strength from counters |
| `MathdotSkill` | How good a player is, after a few games |
| `MathdotSound` | The sound of struck bars and planks, from their size and material |
| `MathdotTexture` | Large floors from one texture, without visible repeats and without getting gray |

[SOURCES.md](mathdot/SOURCES.md#built-in-tools) lists where the math comes from.

## Before you use it

- **Animations change when they are imported again.** The angular error in the import settings is now a real limit, in radians. The default of 0.01 is about 0.6°.
- **Blended animations look slightly different.** Two mixed clips now meet exactly halfway. Adding and subtracting animations works as before.
- **The spectrum analyzer updates twice as often**, for about the same work as before. Steady sounds read the same as before, but short ones now always show up.
- **Mipmaps are off by default.** Turn on `Mipmaps > Linear Light` in the import settings of a color texture. Leave it off for normal maps, roughness and masks.
- **Exact 2D weight and balance is off by default**, because it changes how a game feels. Turn on `Physics > 2D > Exact Mass Properties` in the project settings (with advanced settings shown).
- **Springs that keep swinging are off by default**, because they change how a game feels. Turn on `Physics > Jolt Physics 3D > Joints > Springs Keep Energy`. It works for springs that swing up to about 5 times per second at 60 physics ticks. Stiffer ones gradually get the extra damping back, because they need it to stay stable.
- **Hanging objects that keep swinging are off by default** for the same reason. Turn on `Physics > Jolt Physics 3D > Joints > Swings Keep Energy`, and set the damping of the objects to 0. Long chains and fast whips still lose some energy, and a chain with a much heavier weight at its end behaves mostly as before.
- **Particles that spread evenly are off by default**, because existing effects would look emptier in the middle and narrower. Turn on `Rendering > Particles > Even Distribution` and restart the editor.
- **Spring bones that ignore the frame rate are off by default**, because they change how hair moves in existing games. Turn on `Animation > Spring Bones > Frame Rate Independent`. It looks the same as before at 60 FPS. At 30, 120 and 240 FPS, the difference from 60 FPS shrinks to about a fifth, but not to 0.
- **Seamless noise textures look different**, because their contrast is now even.
- **Drag that ignores the tick rate is off by default**, because objects with a lot of drag slide a little further with it. Turn on `Physics > 2D > Exact Damping` or `Physics > 3D > Exact Damping`.
- **Exact sound filters and equalizers are off by default**, because existing sounds would get brighter or a little quieter. Turn on `Audio > Effects > Exact Filters` and `Exact Equalizers`.
- **Tumbling is off by default**, because it changes how thrown objects move. Turn on `Physics > 3D > Realistic Tumbling`.
- **Cleaner distortion is off by default**, because the highest frequencies become slightly weaker. Turn on `Audio > Effects > Smooth Distortion`.
- **Sharper TAA is off by default.** Turn on `Rendering > Anti Aliasing > Quality > Mathdot Sharper TAA` and restart. Moving detail may be clearer, with slightly more temporal noise. FSR 2 is unchanged.
- **Corrected SDFGI is off by default.** Turn on `Rendering > Global Illumination > SDFGI > Mathdot Correct Directions` and restart. Existing lighting may need energy retuning.
- **Correct spot lamp softness is off by default.** Turn on `Rendering > Lights and Shadows > Positional Shadow > Correct Spot Softness` and restart. Sized spot lights can become visibly softer; lights without a size, directional, omni and area lights are unchanged. Applies to the RD Forward+ and Mobile shader when soft shadow filtering is enabled. Rendered-image and GPU timing checks remain outstanding.
- **Even cones for VoxelGI are off by default**, because they change the look of a scene. Turn on `Rendering > Global Illumination > Voxel GI > Even Cones` and restart the editor. They work with the `High` quality setting, and for the second bounce of light. In a test with one bright wall in eight directions, the light on a ball was off by 26% on average instead of 39%.
- **Reaching far targets sooner is off by default.** Turn on `Accelerated` on a `FABRIK3D` node. It works best with 6 or more iterations and a high angular delta limit, and only for limbs without limited joints.
- **Clean resampling is off by default**, because it takes several times more processing power for each sound with a changed pitch. Turn on `Audio > General > Clean Resampling`.
- **Limbs that keep their thickness are off by default**, because existing characters were painted to look right without it, and limbs bulge a little at strong bends. Turn on `Keep Volume` on a `Skeleton3D` node.
- **The shortest route is an option**, because agents would walk differently in existing games. Set `Pathfinding Algorithm` to `Shortest Route` on a navigation agent. It is exact on flat ground where every region costs the same and there are no links.
- **Lightmaps that are baked again are slightly brighter**, most of all at the `Ultra` quality, because no light gets lost while it is added up.
- **Accurate directional lightmaps are off by default**, because scenes look different with them. Turn on `Accurate Directional` on a `LightmapGI` node and bake again. Such bakes look wrong in official Godot.
- **Transparent objects that can cross are off by default**, because they are drawn twice and need more video memory. Turn on `Rendering > Transparency > Order Independent`. It only works in Forward+, and it is an estimate, so a few pixels can be off where many layers overlap.
- **Clear voices at another pitch are off by default**, so that existing games sound the same. Turn on `keep_phases` in the pitch shift effect.
- **Less work for flat areas is off by default**, because it changes a few pixels slightly. Set `Rendering > VRS > Mode` to `Adaptive`. It only works in Forward+ with a graphics card that supports variable rate shading, and it helps most with heavy materials and high resolutions.
- **Text searches that take too long now print an error**, and `sub()` returns the original text instead of nothing.
- **`similarity()` gives lower numbers for texts in which the same two letters repeat.** If a game compares the result with a fixed limit, check that limit.
- **Smooth surfaces that are made again look slightly different**, because `SurfaceTool.generate_normals()` weights triangles in another way.
- **Even lines are a wrapping mode of their own**, `Word (Even)`, for labels, buttons and other finished text.
- **Collision shapes can be made of other pieces**, because outlines are cut in fewer places. They cover the same area.
- **The editor is called Mathdot and has its own logo.** New projects start with that logo as their icon. The program file is still called `godot`, and it shares its settings folder with an installed Godot 4.8.
- **Only the editor has been built and tested**, on Windows and, without graphics and sound, on Linux. There are no downloads and no tested export templates yet.

## How it was checked

- All 1,447 of Godot's own tests that run by default pass, the same as on official 4.8. One of those tests had a typo in its tolerance (`001` instead of `0.001`), which the small angles fix also corrects.
- The built-in tools have 81 tests of their own, which compare them with exact answers or with a slow but simple method. All pass.
- Of the 87 tests added for the fixes, 60 fail without the fixes. All 87 pass here. The faster analyzer and the faster sorting give the same results as before, so no test can fail without them. VoxelGI, particle turbulence, twisted limbs, lightmaps, crossing glass and the shading of flat areas run on the graphics card, where they were compared with exact or more precise calculations instead.
- The mipmap and particle options, and the light on stretched bones, were checked on a graphics card in all three renderers.

## Spatial pages (experimental application helper)

[Spatial pages for static opaque MultiMeshes](mathdot/tools/spatial-pages/README.md) is an explicitly called GDScript helper for deterministic, bounded spatial grouping with conservative transformed bounds. It does not change the renderer or engine defaults. [Checks and measurements](mathdot/checks/spatial-pages/README.md) report 1,225,850 assertions per headless engine and the geometry submission/batch-count tradeoff; physical GPU timing and visual parity remain gates.

## Convex power cells (experimental offline application tool)

[Prescribed-volume convex power-cell fragments](mathdot/tools/convex-power-cells/README.md) is a standalone Python tool with deterministic numerical geometry checks and explicit refusal of invalid, degenerate or low-compactness fragments. It exports independent closed convex meshes and has headless mesh/shape creation fixtures. It is not a renderer or engine modification and is not intended for dynamic fracture. No seam welding, physical motion or visual claim.

## Tangent spheres (experimental offline application tool)

[Four-sphere external tangency solver](mathdot/tools/tangent-spheres/README.md) is a double-precision offline Python helper, with explicit fallback precision, residual checks and degeneracy status. It can return up to two valid positive-radius solutions or abstain. Optional obstacle filtering is not a global packing solver. No engine or graphics dependency.

## Tools for AI agents

Local programs that an agent can use through MCP. Each has limits and tests in its README, and none of them listens on a network.

- [Import assets](mathdot/tools/agent/assets/README.md): publishes a model, texture or sound as a version that never changes, and says when it is ready.
- [Test a game](mathdot/tools/agent/game-test/README.md): plays a plan in a game that describes its own actions, and checks what happens.
- [Build small scenes](mathdot/research/native-owned-scene-stdio-host/README.md): makes a new scene in the editor, now also with [3D shapes, collisions, a camera and a light](mathdot/research/native-owned-scene-3d-primitives/README.md).

## Building

[HANDOVER.md](mathdot/HANDOVER.md) is for anyone who continues the work: rules, what is done, what is left, and how Mathdot compares with Godot 4.9.

Building works [the same way as for Godot](https://docs.godotengine.org/en/4.8/engine_details/development/compiling/index.html). On Windows, with Python, SCons and Visual Studio installed:

```powershell
mathdot\build.ps1
mathdot\test.ps1
mathdot\templates.ps1
```

The last line builds the two programs that finished games are exported with. Choose them in `Project > Export` under `Custom Template`.

`mathdot\test.ps1 -Filter '*[Fork]*'` runs only the tests added here.

## License

Mathdot uses Godot's [MIT license](LICENSE.txt), and the changes are offered under the same terms. Godot's [copyright list](COPYRIGHT.txt), [authors](AUTHORS.md) and third-party notices are kept. [NOTICE.md](mathdot/NOTICE.md) covers credit for borrowed code, the Godot name and logo, and what to include when you share a build.

If you find a bug while using Mathdot, check it in official Godot before you report it to them.
