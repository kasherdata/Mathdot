# A path-traced circle around the main character

Question, 2026-12-31: could the hero and a few meters around them be path traced ("true render", as in Blender Cycles) while the rest of the picture is drawn as usual? Is it worth it, and could it run?

**Answer.** Possible, but not worth building for a camera 10 to 14 m away. The engine with sharp shadows from every light already comes very close to Cycles there. Most of what a viewer would notice is shadows, and the lights that cast none today are the cheap place to win. Path tracing would pay in close-ups, which is where it costs most.

No path tracing was run in the engine or on a graphics card. Pictures come from Mathdot 44b46dd3 (Vulkan, software driver) and Blender Cycles 5.3.1. Costs are estimates.

## What was compared

One street scene (Khronos Sponza cut open at the first floor, three public character models, props), exported once and drawn by both programs with the same camera, sun, sky and lamps. Direct light agrees within about 5 % (1.40 against 1.397 on sunlit ground in the first test). Colors were blended before tone mapping, then one curve and one exposure for all.

- Engine: bounced light by SDFGI with 4 cascades, SSAO, SSIL, screen-space reflections, TAA, best soft shadow filters, cube shadow maps. That is a high setting; a game with less will be further from Cycles.
- Cycles: 128 paths per pixel, 8 bounces, Open Image Denoise.
- Circle: 2.4 m around a point between hero and target, reaching 1.9 m high, soft edge of 0.8 m.
- Camera: 40 degree view, 1080p; 14.2 m away and 40.2 degrees down, and 9.5 m and 34.2 degrees.

Share of pixels inside the circle that differ from Cycles by more than 20 of 255:

| Scene | Engine | 14.2 m | 9.5 m |
| --- | --- | ---: | ---: |
| Day | sun shadow with steps of 38 mm | 9.4 % | 9.5 % |
| Day | 8 mm | 8.0 % | 7.8 % |
| Night, four lamps and one spell light | no light casts shadows | 52.9 % | 57.3 % |
| Night | only the spell light casts none | 8.7 % | not run |
| Night | every light casts shadows | 2.6 % | 3.3 % |
| Polished floor (roughness 0.12), glowing ball | every light casts shadows | 5.7 % | not run |

- Part of the rest is sharpness of textures, because the two programs filter and denoise differently. By day that is a large part, so the day rows say little beyond "close".
- On the polished floor Cycles has a clearer mirror image of the ball and more small glints. It is the only scene where the true render looks better at a glance.
- Lamp shadows alone remove 95 % of the clearly different pixels at night (52.9 to 2.6 %).
- Two paths per pixel with the same denoiser land at 3.2 to 4.1 % from the 128-path picture. That denoiser is slow and works on still pictures; a game's filter also has to survive motion, which was not tested.

**The edge of the circle.** It can't be seen where both sides agree on the light: the brightness step in the soft edge is 6 to 8 % (median). It shows as a dark blotch when the outside lacks lamp shadows (36 %), and could show on polished floors (22 %). So the outside needs lamp shadows anyway, and then little is left to gain inside.

## Does Cycles look better because it splits triangles?

Cycles can split triangles until each covers about one pixel, and move them by a height texture, but only when told to. **The Cycles pictures above use the same triangles as the engine.** So the scene was drawn again: ground, walls and characters split to about one triangle per pixel at the play camera and really displaced (cobbles 30 mm deep, walls up to 30 mm and characters up to 6 mm, heights worked out from their normal maps), by day with a low sun and at night. 960 x 648 pixels at the scale of 1080p. Share of pixels that differ by more than 20 of 255:

| Compared | Ground, low sun | Ground, night | People | Walls and props |
| --- | ---: | ---: | ---: | ---: |
| Cycles, same triangles against split | 30 % | 31 % | 8 to 9 % | 3 to 6 % |
| Engine, flat ground, against Cycles split | 42 % | 36 % | see below | see below |
| Engine with relief on the ground, against Cycles split | 24 % | 6 % | | |

Finer geometry shows on rough ground, where stones rise and cast small shadows. On people and walls it hardly shows from 14 m. `deep_relief` in the engine gets most of the same look without extra triangles. People and walls in the engine differ more from Cycles in low sun because their shaded sides are darker; the cause was not looked for.

Two things to know:

- `mathdot_relief_light()` always reads the sharpest mipmap while the view's hit uses a smaller one. From afar that gives false shadows in bands. The test used its own light ray with the same mipmap for both (`rl` in `ground.gd`). Not repaired in the piece yet.
- The first comparison ran with SDFGI's occlusion on. On this software driver that setting is known to give wrong bounced light, so the later pictures have it off. How much it changed the first table was not checked.

## The polished floor

Nearly all of the difference there is the mirror image of lamps and glowing things in the uneven stone; mirrored people and walls hardly count. Two cheap repairs close it: a corrected formula for lamps with a size (Godot mirrors them twice as wide and far too bright) and a shader piece that keeps the glints of bumps smaller than a pixel. Both are on branch `review/claude-lamp-reflections`, off by default, with numbers and a scene to time in `mathdot/checks/lamp-reflections`. Not timed on a graphics card.

## Could it run?

**What the engine has** (read in the code): `RenderingDevice` can build acceleration structures and trace rays, through ray queries and through ray tracing pipelines, **only with Vulkan**. In `rendering_device_driver_d3d12.cpp` every one of these functions returns "Ray tracing is not currently supported by the D3D12 driver". Nothing in the renderer uses rays yet.

**What is missing:**
1. Direct3D 12 support, including the shader translation. Godot pull request [127028](https://github.com/godotengine/godot/pull/127028) has ray queries for it, with a changed Mesa translator, checked on one RTX 5090. It was closed without merging, because Godot refuses pull requests written by AI.
2. Structures for the scene: mesh buffers lack the needed usage flag, skinned characters need a refit every frame (the drivers only do full builds, even with `ALLOW_UPDATE`), and leaves need their cutouts tested.
3. Materials and lights that a ray can read when it hits something, custom shaders included.
4. The path tracer itself, a denoiser and motion vectors.

The whole scene around the circle has to be in the structure, not only the circle, because light and shadow come from outside.

**A start exists.** [NVIDIA's Godot fork](https://github.com/NVIDIA-RTX/godot) (MIT, based on 4.8 dev, branch `nvidia-pt-dlss`) has a path tracer with skinned characters. It traces the whole picture, switches shadow maps and SDFGI off, uses Vulkan, and its only denoiser is DLSS Ray Reconstruction, which needs an RTX card. Whether it starts on a Radeon is not known.

**Denoisers:**

| | Cards | Direct3D 12 / Vulkan | License | Cost |
| --- | --- | --- | --- | --- |
| [FSR Ray Regeneration 1.2.1](https://gpuopen.com/amd-fsr-rayregeneration/) | Radeon RX 9000 and up, Windows 11 | yes / no | the SDK's general license: free, binary redistribution only | four signals on an RX 9070 XT: 0.99 ms at 960x540, 3.74 ms at 1080p |
| [NVIDIA NRD](https://github.com/NVIDIA-RTX/NRD) | not tied to one maker by its page, speed only given for NVIDIA | yes / yes | NVIDIA RTX SDKs license, not open source | 2.55 ms (ReBLUR) or 3.25 ms (ReLAX) at 1440p on an RTX 4080 |
| DLSS Ray Reconstruction | RTX only | yes / yes | NVIDIA's own | not looked up |

**Estimated cost.** From [Cyberpunk 2077 with path tracing](https://www.techspot.com/news/114194-radeon-rx-9070-xt-really-faster-than-rtx.html), native: RTX 5090 36 frames per second in 4K and 70 in 1440p, RX 9070 XT 12 in 4K. The RX 9070 XT leads the RX 9060 XT by [86 %](https://en.gamegpu.com/news/zhelezo/raznitsa-v-fps-mezhdu-radeon-rx-9060-xt-i-rx-9070-xt-sostavila-do-89-v-cyberpunk-2077) there. That gives roughly 2.9 ms per million pixels on the RTX 5090 and 19 ms on the RX 9060 XT, everything in that game included, with [two bounces](https://www.nvidia.com/en-us/geforce/news/cyberpunk-2077-ray-tracing-overdrive-mode-interview.md). Added to it: the denoiser (scaled from AMD's table) and a guess of 0.5 to 2 ms for refitting characters and rebuilding the scene list.

| 1080p | Pixels | RX 9060 XT | RTX 5090 |
| --- | ---: | ---: | ---: |
| Circle from 14.2 m | 0.20 million | about 5 to 8 ms | about 1 to 2 ms |
| Circle from 9.5 m | 0.41 million | about 10 to 12 ms | about 2 to 3 ms |
| A talk, whole screen | 2.07 million | about 45 ms | about 7 to 9 ms |

These can easily be off by half in either direction: another engine, another scene, and per-pixel cost isn't quite constant.

**What other games do.** We found no game that path traces only a circle around the character. Closest: Call of Duty: Modern Warfare 4 [spends its rays unevenly](https://advances.realtimerendering.com/s2026/content/SIGGRAPH2026%20-%20Micha%C5%82%20Olejnik%20-%20Variable%20Rate%20Ray%20Tracing%20in%20COD%20MW4.pdf), more where the picture is unsettled and toward the middle of the screen.

## What to do instead

1. Give the strongest short-lived light near the hero (a spell, a flash) a shadow. One light at a time, off again when it ends.
2. Give the nearest lamps that have none a shadow, and fade it out with distance.
3. Sharpen the sun's shadow (see `novel-math-2026-12-31/detail`).

None of these three was timed on a graphics card.

If path tracing is wanted later, start with a photo mode or with talks on a card like the RTX 5090, where the whole screen is worth it and 7 to 9 ms fit.

## Run it

`scene.py` (Blender's `bpy` 5.3.1) builds the scene from the public models, `params.py` the lights and camera, `cyc.py` draws in Cycles, `gd.sh` and `render.gd` in the engine, `final.py` compares. Paths are those of the machine it ran on. The models: Sponza, Lantern, Corset, BoomBox and BarramundiFish from Khronos glTF-Sample-Assets, Soldier, Michelle and Xbot from three.js. Their pictures aren't here because Sponza has its own license.

The folder `finer-geometry-and-floor` holds the later scripts: `geo.py`, `cobscene.py` and `tex.py` split and displace, `ground.gd` and `floor.gd` draw in the engine, `cmpf.py` and `flick.py` compare the floor in stills and in motion.

**Found on the way.** Mathdot doesn't compile with `opengl3=no` and the modules CSG, GridMap and others off: `occluder_instance_3d.h` lacks `#include "scene/resources/mesh.h"` and `texture_storage.cpp` lacks `#include "core/config/project_settings.h"`. The usual build isn't affected. Not fixed here.
