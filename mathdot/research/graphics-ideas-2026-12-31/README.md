# Two ideas looked at, not built (2026-12-31)

The tests here ran on a processor. Only the ray steps of the reflections were timed on a graphics card, and that settled the second idea: not worth building.

## Resolution that follows the load

**What it could bring.** A steady frame rate in heavy fights. It helps only where the graphics card is the limit, not where the processor is. A rough guide: most of the card's work grows with the number of pixels, so 85 % of the width and height would save up to about a quarter of that work. A game that runs FSR at 100 % has that room, at the price of a softer picture during the fight.

**What happens if a game simply changes `scaling_3d_scale` today.** Test: a still scene with FSR 2 from Godot, 77 % changed to 70 % (960 x 540). Pixels that differ by more than 16 of 255 from the settled picture:

| Frame | Without a change | With the change |
| --- | ---: | ---: |
| just before | 22 | 22 |
| the change | 29 | 7,923 |
| 5 frames later | 24 | 4,807 |
| 20 frames later | 0 | 3,813 (the lower resolution itself) |

For a few frames, edges are jagged. The reason is in the code: `RenderSceneBuffersRD::configure()` throws away every screen-sized picture and the whole memory of FSR 2, and builds them again. That should also cost time in the very frame that needs help; how much isn't measured. FSR 4 is a plugin of the game, so its behavior has to be tried there.

**What a good version takes.**

1. Make all pictures as large as the highest resolution, and draw into a part of them. Then nothing is thrown away. Every effect that reads the screen has to know which part is valid: ambient occlusion, indirect light, reflections, fog, glow, depth of field, traced effects, and shaders of the game that read the screen texture. This is the large part, and it touches files that Cloud Claude is working on.
2. Tell FSR the size of the part. AMD's FSR allows it to change in every frame without losing its memory, if that is asked for when it starts.
3. A controller that watches the graphics card's time and moves in small steps, slowly up and quickly down.

**A cheaper step:** keep only the memory of FSR through a change, and allow changes rarely, in two or three steps. The jagged frames would go, the rebuilding would stay.

**Advice:** first time fixed 77 % and 67 % in the game, and effects at half size. If fights are then still too slow and the graphics card is the limit, try the cheaper step.

## Planes in the depth pyramid for traced reflections

Rays for reflections look for the first thing they meet by reading a pyramid of depths. Each cell holds only its nearest depth. On a floor that runs away from the camera, a flat cell is a bad guess, so the ray keeps going down to small cells. A cell with a sloped plane fits the floor. (Widmer and others, 2015; Dots measured something similar for refraction.)

**Small test**, `reflection_walk.cpp`: mirror rays from the floor of a hall with pillars and 40 boxes, 1920 x 1080. Both ways find the same hits.

| View | Reads per ray today | With planes | Fewer | Not done after 64 steps, today and with planes |
| --- | ---: | ---: | ---: | ---: |
| from eye height | 34.2 | 20.8 | 39 % | 3.7 % and 1.5 % |
| from above, as in an action RPG | 37.3 | 27.7 | 26 % | 10.2 % and 6.5 % |

A read costs more with planes: three numbers instead of one. The planes also have to be worked out in every frame.

**What it could bring.** Reflections cost about 1.3 ms in the test scene. That includes smoothing, which stays the same. If the walk were half of it, 0.65 ms, a quarter to two fifths less would be 0.16 to 0.26 ms, minus the time for building the planes (a guess: about 0.1 ms). That leaves little.

**What it takes.** One new pass that builds the planes after the depth pyramid, and a changed loop in `traced_reflections_trace.glsl`. That file belongs to Cloud Claude (RT-REFLECTIONS on its board), so it would have to agree or do it.

**Timed on the PC afterwards: not worth building.** Radeon RX 9060 XT, 1920 x 1080, engine at d4d4605f, Direct3D 12, time of the whole frame in ms:

| View | 64 steps | 0 steps | The walk |
| --- | ---: | ---: | ---: |
| palace-3 | 4.82 | 4.55 | 0.27 |
| palace-4 | 4.13 | 4.06 | 0.07 |
| street-2 | 3.49 | 3.40 | 0.09 |
| above-2 | 4.33 | 4.23 | 0.10 |
| above-1 | 3.37 | 3.22 | 0.15 |

Vulkan is similar or less. The walk is far below the assumed half of 1.3 ms. Two fifths of the largest value would be 0.11 ms, about what building the planes was guessed to cost. Whoever wants cheaper reflections has to look at the other parts of the 1.3 ms.

    g++ -O2 -std=c++17 -o walk reflection_walk.cpp
    ./walk 1.7 5 64     # camera height, tilt in degrees, step limit
    ./walk 12 45 64
