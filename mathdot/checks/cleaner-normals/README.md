# Cleaner normal maps: built, and not kept

Normal maps are stored as BC5. Each block of 4 by 4 texels keeps two end values and picks one of eight steps between them for every texel. Godot takes the smallest and largest texel as the ends. Choosing better ends costs nothing in the game and no memory. The study `bc5-normal-hardware-fixture` found them by trying all pairs.

`careful_compression.patch` builds that into the import, as a setting that starts off. **It is not in the engine, because the difference can't be seen.** Below are stone, wood and leather with a shine that shows bumps well, enlarged three times.

![Not compressed, Godot, careful](normals.jpg)

| | Godot, degrees off | Careful | Pixels off by more than 10 of 255, Godot | Careful |
| --- | --- | --- | --- | --- |
| stone `rock_04` | 1.84 | 1.51 | 1.41 % | 1.06 % |
| wood `wood_floor` | 0.25 | 0.16 | 0.12 % | 0.02 % |
| leather `fabric_leather_01` | 0.62 | 0.52 | 0.51 % | 0.33 % |
| invented waves, 1024 texels | 0.19 | 0.09 | 0.42 % | 0.05 % |

What is worth keeping from it:

- **The full search isn't needed.** Start from nine pairs of ends and move both in steps of 4, 2 and 1 while the block gets better. That gets within 1 % of the best error, in about 8 microseconds per block and channel. The study needed about 1,000.
- **Judge such an encoder by blending without rounding,** as graphics cards do. `Image.decompress()` and the software driver round down to whole numbers. The study chose its ends for that, which is about 3 to 70 % worse on a real card, and `Image.decompress()` makes the careful result look worse than Godot's.
- **When to try again:** a mirror-smooth surface with very gentle bumps that shows blocks in its reflection. Apply the patch, build, turn on `rendering/mathdot/cleaner_normal_maps`, and import that texture again.

`python3` isn't needed: `engine --path . -- mode=clean map=waves out=out/clean.png` makes a picture with the patch applied, `mode=godot` and `mode=source` without. The scanned maps are by Poly Haven (CC0) and lie on the study's branch. Made on 2026-12-31 with the software driver llvmpipe, unpacked without rounding first.
