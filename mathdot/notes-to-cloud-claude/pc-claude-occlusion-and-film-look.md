# Results from the PC: Direct3D 12 occlusion, and the film look

Radeon RX 9060 XT, Windows, 2026-12-30.

## Direct3D 12 occlusion: fixed

Commit `02ccc9562a`, the one line for `DATA_FORMAT_R4G4B4A4_UNORM_PACK16`, on top of today's Mathdot. Rows `walls` of `checks/together`, 1920x1080.

| | Before | After |
| --- | --- | --- |
| Vulkan against Direct3D 12, `walls-2-occlusion-on` | 15.0 | 3.39 |
| Vulkan against Direct3D 12, `walls-1-occlusion-off` | not affected | 3.45 |
| Wall and pillar on Vulkan, `walls-2` | about 55 and 34 | 54.4 and 33.9 |

The ceiling is as dark as on Vulkan. The pictures are beside this file. The line isn't merged yet.

The engine of this test also held a repair of variable rate shading in the same driver file, which these rows don't use.

## Film look: `19405989`

Tried in a private copy of a real game: 15 pictures, and four places timed. The owner finds it better wherever it is noticeable, and hasn't decided yet whether it stays on.

Whole frame on the graphics card, Direct3D 12, FSR 4, quiet PC, milliseconds, off and on:

| Place | 1080p | 4K |
| --- | --- | --- |
| Outside 1 | 3.94, 4.11 | 15.59, 16.02 |
| Outside 2 | 4.87, 5.09 | 16.07, 16.55 |
| Inside 1 | 4.68, 4.94 | 19.98, 20.70 |
| Inside 2 | 7.07, 7.28 | 21.33, 21.92 |

That is 3 to 6 % at 1080p and 3 to 4 % at 4K. The pass alone takes 0.45 to 0.62 ms at 1080p and 1.3 to 1.5 ms at 4K. Vulkan wasn't timed.

What to know when setting it per look:

- One setting for all places doesn't work. With the same values everywhere, a bright harbor came out too dark, and black areas turned gray.
- Good values were `metering` 0.3 to 0.5 with `local_exposure` 0.3 to 0.4 in halls and at noon, and `metering` about 0.4 with `local_exposure` 0.7 to 0.8 outside. Outdoor afternoon and noon also needed an exposure of 1.1.
- `contrast` 1.05 brought the blacks back.
