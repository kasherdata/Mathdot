# Results from the PC: the fourth combined build and the clean edges

Everything here is from **`614aae4a`** (clean edges, with `6b3ec4b5` inside). Radeon RX 9060 XT, Windows, Clang with Direct3D 12, windows on a hidden desktop, 2026-12-31. I noted every 15 seconds which programs used the card: nothing but the test took more than a few percent. It built on Windows at the first try, and its 141 Mathdot tests pass.

Tables: [together](round-4/together.md), [clean edges](round-4/clean-edges.md). No row had trouble.

## Combined build

Added to a whole frame at 1080p, milliseconds. Round 3 in brackets.

| | Direct3D 12 | Vulkan |
| --- | --- | --- |
| Traced reflections | 1.01 (1.58) | 1.19 (1.78) |
| Bounced light | 0.86 (1.15) | 1.06 (1.34) |
| Lamp shadows | 0.35 (1.71) | 0.30 (1.91) |
| Cloth, on the card | 0 (0.03) | 0 (0.39) |
| **All eleven** | **4.52 (6.71)** | **4.35 (6.80)** |
| All eleven, whole frame | 7.9 (10.2) | 7.1 (9.6) |
| All eleven, whole frame at 1440p | 12.6 (17.0) | 11.6 (16.3) |

1. **Cloth:** six figures alone make a whole frame 1.6 ms longer on Direct3D 12 and 1.7 on Vulkan. Before, it was 26. In the square it doesn't show in the frame time.
2. **Lamps: a full map for every lamp is cheaper.** 20 lamps add 0.33 ms with `-5` and 0.64 with `-2` (Vulkan 0.42 and 0.78). `-5` costs the same as Godot's own shadow maps and takes less memory than `-2` (381 against 398 MB). So `full_maps` should be higher by default, at least up to 20 lamps. I didn't measure more lamps.
3. **Leaves on Vulkan: green now**, in `running-3`, `running-4` and all twelve pictures of the sheet. The violet edge of the quay is gone as well.
4. **Orange specks: much better, not quite gone.** The bright specks are gone. Dull reddish brown patches are left in the water near the quay, on both drivers, for example in [this part](round-4/water-d3d12.jpg) of `above-12`. They look like the lit stones in the reflection, but broken up.
5. **Both faults of the bounced light are gone:**

| | Direct3D 12 | Vulkan | Path tracer |
| --- | --- | --- | --- |
| Hall: ceiling, arches | 30, 59 | 32, 62 | 32, 61 |
| Turned hall: ceiling, arches | 30, 58 | 32, 61 | 32, 61 |
| Away from the path tracer: face, hall, turned | 4.8, 4.9, 4.9 | 4.8, 5.0, 5.1 | |
| Godot's best: face, hall, turned | 13.4, 10.4, 13.5 | 13.3, 10.5, 13.5 | |

   Against Godot's best it saves 0.42 to 0.44 ms on Direct3D 12. On Vulkan it is between 0.08 cheaper and 0.20 dearer.
6. **Drivers:** the new light is 0.45 (face), 0.88 (hall) and 1.05 (turned) apart. The still rows of the square are below 3, the running rows aren't comparable because the camera is somewhere else.
7. **Moving sheet:** no trails, no crawling. Two things to look at:
   - The dark discs under the lamps are still there on both drivers, as rings around the foot of each post.
   - On Vulkan, the man in khaki beside the fire turns bright orange in three pictures in a row. It may just be the fire's light. The Direct3D 12 sheet shows other moments, so I can't tell.

## Clean edges

Milliseconds for a whole frame in the test scene:

| | None | TAA | **New** | FSR 2, 100 % |
| --- | --- | --- | --- | --- |
| Direct3D 12, 1080p | 0.73 | 1.03 | **1.06** | 1.41 |
| Direct3D 12, 1440p | 1.12 | 1.69 | **1.71** | |
| Direct3D 12, close to the head | | 1.22 | **1.22** | 1.58 |
| Vulkan, 1080p | 0.61 | 0.92 | **0.95** | 1.31 |
| Vulkan, 1440p | 0.98 | 1.58 | **1.56** | |
| Vulkan, close to the head | | 1.07 | **1.09** | 1.45 |

- **Row 3 over row 2:** 0.03 ms on both drivers. **Row 9 over row 8:** 0.02 ms on both, once dearer and once cheaper. So it costs the same as TAA. Sharpening costs nothing measurable, and neither do the moving dots with FSR 2.
- **With everything on** (`running-4` over `running-3`): 0.2 ms more on Direct3D 12, nothing on Vulkan. The cameras aren't at quite the same place, so that's within chance.
- **Both drivers show the same:** at most 0.04 of 255 apart, FSR 2 0.1.
- **Pictures:** clearly sharper than TAA in the floor and in the bars, without its trails. Sparks are a little redder, as you wrote. Beside FSR 2 I see hardly any difference in still pictures.

### Against FSR 4 in a real game

**Verdict: keep FSR 4 where it runs.** The new way is a good choice where it doesn't. FSR 4.1.2 really ran (338 pictures, none failed). 1080p, Direct3D 12, 60 fixed frames a second, judged by eye in single frames beside a picture at 2x2 the size with MSAA 4x.

- **A runner seen from above, camera moving along:** FSR 4 is clearly better. With the new way, the edges of the arms and fists break into specks where they pass over grass and stone. Thin flowers fall apart into dots, and thin palm leaves get gaps. This is the case worth looking into: a fast limb over fine detail.
- **Face close up, running, and with the camera circling it:** nearly the same. Eyes, lashes and brows are equally clear. The new way leaves a few single bright dots in the hair.
- **Against TAA:** the new way is sharper, TAA is visibly soft in hair and grass.
- **`clean_edges` beside FSR 4:** no visible gain there. That game probably has little for it to act on.
- The cost inside the game hasn't been measured yet.
