# Smoke and spells at half size

Setting `rendering/mathdot/half_size_effects/mode`: 0 off (default), 1 only while effects cover much of the screen, 2 always. It can change while the game runs. How to offer it to players: [AGENT_GUIDE.md](../../AGENT_GUIDE.md).

## How it works

1. The depth of the scene is shrunk to half the width and height. At edges, every other pixel keeps the nearest of its four depths, the rest the farthest. On flat surfaces it is the average.
2. The effects are drawn into a picture of that size, with the usual lights, shadows and fog.
3. That picture is laid over the scene. Each pixel takes the four small pixels around it, and mostly those at its own depth.

Particles of `GPUParticles3D` take part on their own if they are at least 24 pixels large. Sparks stay at full size. `GeometryInstance3D.mathdot_effect_resolution` overrules this for one node.

## Checked in the cloud (Vulkan, software driver, so pictures only)

| Check | Result |
| --- | --- |
| Off, five test scenes, against `mathdot-4.8` | same, every pixel |
| On, but nothing takes part | same, every pixel |
| Mode 1 with one cloud of smoke | same as off, every pixel |
| Mode 1 with nine clouds of smoke, magic and fire | same as mode 2, every pixel |
| Fight, 1280 x 720: pixels off by more than 32 of 255 | 25 of 921,600 |
| The same with fog, colored glass, a flat camera | 5, 22, 28 |
| The same at 70 % scale (before the repair below) | 19 |
| With TAA, 1920 x 1080 | 0 |
| Shaders built while drawing | 0, also when mode 1 switches on |
| Mathdot's own tests | 137 of 137 pass |

## Timed on the PC

Commit c4e67efd62, this folder's small scene, 1920 x 1080, Radeon RX 9060 XT. Graphics card time in ms, middle values of two rounds. Measured before the repair below, which adds a little arithmetic to the shrinking step.

| Clouds | Direct3D 12, mode 0 | mode 2 | Vulkan, mode 0 | mode 2 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.68 | 0.61 | 0.62 | 0.57 |
| 3 | 1.02 | 0.71 | 0.90 | 0.65 |
| 10 | 2.24 | 1.03 | 1.92 | 0.94 |
| 20 | 4.03 | 1.48 | 3.27 | 1.31 |
| 40 | 5.99 | 2.09 | 4.95 | 1.83 |

- Mode 2 wins from the first cloud on, with both drivers.
- Mode 1 stays at full size with one cloud and matches mode 2 with 10 and 40.
- Pictures: no errors, both drivers agree, 0.09 to 0.15 of 255 off on average.

**Repaired since:** a fine dotted line where a flame meets the ground. The small depth picture changed between nearest and farthest on flat ground too, so the flame was cut at two heights in turn. Now it does that only at real edges, where the distances differ by more than 1 to 3 %. Checked on the same PC at 5480db01a7: the line is gone with Direct3D 12 and Vulkan, 24 pictures without errors, and the gain is unchanged (three rounds with other jobs running: Direct3D 12, 1 cloud 0.73 to 0.67 ms, 10 clouds 2.31 to 1.06; Vulkan 0.68 to 0.62 and 1.96 to 0.97).

## Known limits

- Not timed in a game yet. With no large effect on the screen nothing is shrunk or laid over.
- Not tried: FSR 4. Added light (fire, magic) no longer marks its pixels in the alpha channel, which FSR 2 uses to find effects. Look for smearing behind them.
- Where a hard-edged particle cuts through a body, the cut has steps of two pixels. Soft particles (proximity fade) don't show it.
- MSAA: around very bright effects, edges get some of their steps back (252 pixels off by more than 32).
- All effects are laid over at once. Glass or water between two clouds of smoke is drawn behind or in front of both.

## For the PC

Direct3D 12, Radeon RX 9060 XT, 1920 x 1080, hidden window. With `<engine>` built from this branch, in this folder:

1. Import once: `<engine> --path . --import`
2. For `mode=0` and `mode=2`, in the order 0, 2, 2, 0, with `emitters=1`, `10` and `40`:
   `<engine> --path . --rendering-driver d3d12 --disable-vsync --resolution 1920x1080 -- time=1 mode=0 emitters=10`
   It prints the graphics card's time for the 3D view. The number that decides is where mode 2 begins to win.
3. Pictures with Direct3D 12: `-- mode=0 out=off.png` and `-- mode=2 out=on.png`. Both should look alike, with clean railings.
4. In the game: the heaviest fight, mode 0, 1 and 2, with FSR 4. Compare time and look, moving too.
