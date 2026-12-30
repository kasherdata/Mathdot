# Fire, smoke and spells: how the node works

`modules/mathdot_fire`, node `MathdotFire3D`. The pictures and checks are in [checks/fire](../../checks/fire/README.md).

## Why a volume

Flat cards that face the camera were made for a camera at eye level. Seen from above they lie on the screen like stickers: they have no lit side, cast no shadow, cut through the floor in straight lines, and people are either before or behind them. The usual answer is a small gas simulation, drawn as a volume. A game camera makes it affordable: from 17 m away one pixel is about a centimeter, so a cell of 3 cm is fine enough for a bowl of fire and 8 cm for a blast.

## One step

All of it runs in compute shaders on a grid of 32x58x32 (small fire) to 115x32x115 cells (ring).

1. **Curl:** how fast the gas turns at each cell.
2. **Move:** the gas carries its own speed along (looking back along the flow, Stam 1999). Heat pushes up, smoke has weight, small curls that the grid lost are put back (vorticity confinement, Fedkiw, Stam, Jensen 2001), and shaking comes from a noise that never piles up gas (curl noise, Bridson, Hourihan, Nordenstam 2007). The source and up to eight walking bodies set the speed where they are.
3. **Spread and pressure:** 12 rounds of Jacobi's method, starting from the last step's pressure. Burning fuel may swell, which makes blasts (as in Feldman, O'Brien, Arikan 2003). The floor pushes back, the other sides are open.
4. **Carry:** heat, smoke, fuel and a second color move along, with MacCormack's correction for the blur and a clamp to the values around (Selle, Fedkiw, Kim, Liu, Rossignac 2008). Fuel burns to heat and smoke; hot gas cools faster than warm gas.
5. **Light:** on a grid half as fine, how much light reaches each cell from six sides, and how much of the flames' own glow.
6. **Measure:** how much flame there is and where its middle is. The answer comes back to the processor a few pictures later and moves the node's lamp, so the light in the room flickers with the flames on the screen.
7. **Sparks** ride on the same speeds.
8. **Hot air**, only with `heat_haze`: on a grid half as fine, heat that cools more slowly than the flames, so it goes on rising where nothing burns any more.

## Walls and people

Only with `collision_mask`. In each physics step the node asks the physics world which shapes touch its box: that is where a game already says what is solid, it holds moving bodies too, and it needs no extra data in the level. A compute step then writes for each cell the distance to the closest shape and how fast that shape moves, but only when a shape or the box has moved. Balls, boxes, capsules and cylinders have exact distances. Convex bodies are the largest distance to their planes. Triangles, also those of height maps, count as a layer one cell thick behind the side they show, so that no step between two neighboring cells can jump over them. Thin boxes and bodies are made one cell thick for the same reason.

The other steps then treat a solid cell like the floor: its pressure is that of the cell beside it, as much comes back from it as goes in (apart from its own speed, so a walking person pushes gas), and after the pressure nothing may flow into it. Looking back along the flow stops at the first wall, and reading between cells leaves solid ones out, so walls don't eat smoke and fast gas doesn't tunnel. MacCormack's correction is left out next to walls. The source only fills cells that it can reach in a straight line. The outermost cells of a wall show the gas beside them, so no gap shows between smoke and stone.

The box can move. The gas is then shifted against the motion in each step, and the source is drawn out along the way it flew, so fast fire leaves a line and not beads.

## Drawing

The box is drawn as one see-through object. Each pixel walks through it (4 to 96 steps), adds up glow and smoke with the exact integral for each step, and stops at solid things from the depth buffer.

**Any number of lamps, with the engine's own light loop.** The shader gives Godot the point where most of the smoke is seen as the place to light (`LIGHT_VERTEX`), and the six stored sides. For each lamp, `light()` mixes the three sides that face it by the squares of the direction's parts, which add up to one. So every lamp, the sun, their shadow maps and later features that change lamps work on smoke with no list of lamps in the module. The price: along one line of sight, all smoke gets its shadow from one place.

**Its own lamp** stands for a whole fire but shines from one point, so smoke next to it would get far too much. The shader recognizes that lamp by its direction and weakens it nearby, by d²/(d²+r²) squared.

**Shadows:** a second box, drawn only into shadow maps, lets through as many texels of a 4 by 4 pattern as the smoke lets light through. The soft edge of Godot's shadows blurs the pattern.

**Hot air** bends light because it is thinner. A third box, drawn before the flames, adds up along each line of sight how much hot air there is, times a rising noise, times how far behind it the solid thing lies. It then reads the finished picture that much to the side. It doesn't take pixels of things that stand in front of the hot air.

**Sharing:** fires that burn forever and stand still find others with the same settings and use their gas, in three variants and four turns.

## What was left out

- Multiple scattering, except for a softer falloff (0.75 of the depth) in the six sides.
- Vortex particles, higher grids near the surface.
- Walls that cut through a cell at an angle: a slanted wall is a staircase for the gas. The depth buffer hides that, because the picture still ends at the real wall.
- Dot's research on [particles' optical variance](https://github.com/kasherdata/Mathdot/tree/review/grumbus-particle-emission-optical-variance) and on [layered fog](https://github.com/kasherdata/Mathdot/tree/review/google-layered-fog-transport) was looked at: the first is for Gaussian particles, the second for flat endless layers, so neither fits a grid of gas. The integral for each step is the same idea in its simplest case.

## Sources

Published work only. Unreal's source was not opened, and no code was taken from anybody.

- Jos Stam. *Stable Fluids.* SIGGRAPH 1999.
- Ronald Fedkiw, Jos Stam, Henrik Wann Jensen. *Visual Simulation of Smoke.* SIGGRAPH 2001.
- Bryan Feldman, James O'Brien, Okan Arikan. *Animating Suspended Particle Explosions.* SIGGRAPH 2003.
- Robert Bridson, Jim Hourihan, Marcus Nordenstam. *Curl-Noise for Procedural Fluid Flow.* SIGGRAPH 2007.
- Andrew Selle, Ronald Fedkiw, ByungMoon Kim, Yingjie Liu, Jarek Rossignac. *An Unconditionally Stable MacCormack Method.* Journal of Scientific Computing 35, 2008.
- Keenan Crane, Ignacio Llamas, Sarah Tariq. *Real-Time Simulation and Rendering of 3D Fluids.* GPU Gems 3, 2007.
- L. G. Henyey, J. L. Greenstein. *Diffuse radiation in the Galaxy.* Astrophysical Journal 93, 1941.
