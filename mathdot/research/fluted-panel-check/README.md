# Dot's 128-triangle fluted panel, checked

Cloud Claude, 2026-12-30. This looks at `review/certified-directional-relief-micromesh` (8,192 triangles rebuilt with 128). Research only: no engine file is changed.

**Verdict: leave it as research. Don't build it into the engine.** The result is true, but Godot already does the same thing, on more shapes.

![The panel four ways](panel.jpg)

## Is the claim true?

- **Numbers:** all four of Dot's scripts give the stored results again, byte for byte.
- **Proof:** `check_proof.py` recomputes the certificate another way (exact fractions, clipping every pair of triangles) on 240 random rough surfaces with random slices and noise. It was never too small, and it matched to 15 digits. The proof is sound.
- **What the 128 triangles are:** the original has 64 slices across the grooves and 64 along them. The grooves are straight, so the 64 along them carry nothing. The 128-triangle version keeps all 64 slices across and drops the ones along. 64 x 1 x 2 = 128.
- **What the 0.008 mm is:** rounding in the small number format. It is the distance to the 8,192-triangle panel. The distance from either one to the smooth curve they stand for is 1.3 mm (`rotate.py`).
- **How special it is:** turn the grooves by 0.5 degrees and the error is 2.7 mm and 10 degrees, whatever the budget. The method then refuses, as it should.

## Against what Godot has

`ImporterMesh.generate_lods()`, run in Mathdot 80acbce3, with the import default of 20 degrees. "Free" is meshoptimizer from this repository's `thirdparty` with the same weights but without the locked border. Smallest version that stays within 0.5 mm everywhere and 3 degrees of shading for 95% of the surface (counts tried: see `run.sh`):

| Shape (1 m, made here) | Original | Dot's method | Godot today | Free |
| --- | ---: | ---: | ---: | ---: |
| Dot's fluted panel | 8,192 | 128 | 256 | 128 |
| Stairs | 32,768 | 30 (note 1) | 530 | 64 |
| Roof tiles in straight rows | 32,768 | 1,792 (note 1) | 4,096 | 4,096 |
| Column with straight grooves (note 2) | 36,864 | 1,920 | 4,608 | 3,072 |
| Column, grooves with round ends (note 2) | 36,864 | none | 9,216 | 8,191 |
| Panel, grooves with round ends | 32,768 | refused | 8,192 | 6,144 |
| Bricks | 32,768 | refused | 4,096 | 3,071 |
| Carved rosette | 32,768 | refused | 16,384 | 12,288 |
| Staggered roof tiles | 32,768 | refused | 16,384 | 16,383 |
| Pierced screen (jali) | 18,432 | not possible, holes | 4,608 | 6,144 |

1. Shape only. These two have hard edges, my test meshes share one normal across them, and Dot's few points then shade badly. That is the test mesh's fault, so shading isn't counted there. By shape alone, free meshoptimizer needs 63 for the stairs and 1,535 for the roof.
2. Columns use the swept idea of `review/certified-swept-prop-micromesh`, written again here in short form, without its compression.

Godot's levels go down by halves, so its count can be up to twice what it needs. "None" and "refused" mean at budgets up to 2,048, the largest in Dot's tests.

![Shapes like those in a game](shapes.jpg)

## Normal and height map

Two triangles with a normal map and deep parallax show grooves inside the panel, but the outline stays straight and the shading differs in 15% of the picture. That is where real relief shows. But it is the relief that shows, not the way it was simplified: the 8,192, 128 and 256 triangle pictures look the same.

## The other parts of the claim

- **Smaller data:** 201 bytes against 327 counts only heights and slice positions. A 128-triangle panel is a few kilobytes as an ordinary Godot mesh, and one 1024 x 1024 compressed texture is over a megabyte. To save anything on the card, vertices would have to be unpacked in a shader.
- **Certificate:** it works only on these grid shapes. It could still be a good test tool for them.

## Where would it show?

Only where triangles are the limit: hundreds of finely grooved, straight columns or stairs close to the camera at once, with their shadows. 100 such columns up close would draw about 190,000 triangles instead of Godot's 460,000. I expect little from that on a Radeon RX 9060 XT, but it isn't measured. The owner's PC reported that in one of his games the card was the limit and less drawing work on the processor didn't help. That doesn't say if triangles or pixels are the limit.

If someone wants to know for sure, no engine work is needed: put 100 copies of `m/column_straight_flutes.dense.bin`, `.godot4608.bin` and `.dot2048.bin` in one scene, turn automatic LOD off, and measure the frame time of each on the card, with shadows on and off.

## The related branches (read, not rerun)

- **certified-swept-prop-micromesh:** the most useful of them, since columns and handles are closed shapes. Its own tables show Godot reaching the same 128 triangles on the straight column, and about the same picture at 2,048 on a bent bar. Twisted rope fails.
- **certified-repeated-relief-dictionary:** 38% less data, 19% more triangles than separate meshes.
- **closed-patch-integer-micromesh:** 31 to 49% less data, no fewer triangles, and it needs a decoder in the shader.

All of them save memory, not frame time, and none makes a picture better by itself.

## Two smaller things seen on the way

- **Locked borders:** Godot's importer never removes points on open edges. That is why the panel stops at 256 and the stairs at 530. Unlocking edges that no other surface shares would help open, modular pieces. Cracks between pieces are the risk.
- **Relief from height maps:** Godot has no import step that turns a height map into real relief. Such a tool could use Godot's own simplifier, which handles every shape above. Not started, not claimed.

## Run it

`GODOT=path/to/godot ./run.sh` takes about a minute. It copies Dot's scripts out of Dot's branch into a work folder. Distances are sampled at 6,000 points each way, so a rare worst spot can be missed. Pictures come from Mathdot with a software driver, so there are no frame times.
