# Living plant clothing

`MathdotLivingClothing3D` lets plants live on what a character wears. It does nothing unless a scene has the node. Its class reference explains every property.

| What | How |
| --- | --- |
| Growth | Shoots climb from a few roots to bare places, put out leaves, then flowers and berries. A cut closes again. |
| Withering | Set `gloom` from the wearer's state of mind, 0 to 1. Over `wither_time` (30 s), in patches from the heart outward, leaves curl, droop and darken. At least `least_leaves` (85 %) of them stay on, so the garment never goes bare. A lack of `sap` does the same from the tips inward. |
| Woven vines | Name the garment's own surfaces in `vine_surfaces`. They are drawn as a mat of vines, without textures or texture coordinates, so no cloth shows between the leaves. |
| Sunlight | A leaf turns toward the sun as fast as the light that misses its sides pulls it, so one that faces the sun stays. It never turns into the garment. |
| Wind and movement | Every leaf and flower is a damped spring at its stalk, solved exactly for each frame, so it can't blow up at a low frame rate. |
| Moods | `joy` opens flowers. `guard` closes them, folds leaves and grows thorns. Both spread from the heart. |
| Bark | `brace(place, seconds)` grows it before a strike lands. `hit(place)` breaks it and says how much of the hit it took. |
| Clothes with modeled leaves | Name their surfaces in `leaf_surfaces`, `petal_surfaces` and `thorn_surfaces`. Each leaf then gets a bone of its own. Materials stay as they are. |
| Cloth | Set `cloth` to a node such as `MathdotCloth3D`. Grown plants then follow the folds. Modeled leaves follow only the bones. |

## What was checked

In the cloud, on Linux with a software Vulkan driver, 2026-12-30 and 31:

- Eight engine tests (`--test --test-case="*LivingClothing*"`): the garment gets covered and nothing leaves it, a cut closes, withering and regrowth, sun at 20 and 120 frames a second, folding, modeled leaves whose stalks are found and whose mesh is given back, and vines on a garment that a cloth has already taken.
- Gloom of 1 for 40 s on the test robe of 2,325 leaves: about 1,990 stayed, and the first brown patches showed after about 10 s.
- Plants and vines on a robe that `MathdotCloth3D` moves, running and in wind of 3 m/s, looked at in pictures with the version on `review/claude-cloud-together-4`. That node isn't on this branch. The vines used to copy the mesh that the cloth had made for itself. Its movement then counted twice, and bare vines came through the leaves. Now the cloth lets go of the garment while the copy is made.
- Pictures and films of each row in the table, looked at by eye.
- The resting pose of modeled leaves against the same garment without the node: under 0.1 % of the pixels differ, along edges.
- On a private garment of 3,541 modeled pieces, the stalks of all 2,552 leaves and petals were found within 0.1 mm of the ones that its maker had written down.

**Not checked:** the Mobile and Compatibility renderers, movement on a graphics card, a real game, and moving cloth since the savings below.

## Time

On an RTX card at 1080p, 2026-12-31, one run each of 8 seconds while other programs shared the PC, so less than 0.05 ms means nothing. This is what the living part adds, **before** the savings below:

| | Graphics card, Direct3D 12 | Graphics card, Vulkan | Processor |
| --- | --- | --- | --- |
| 1 robe with grown plants | 0.36 ms | 0.33 ms | 0.61 to 0.76 ms |
| 9 of them | 4.2 ms | 3.6 ms | 7.6 to 7.8 ms |
| 1 robe with modeled leaves | 0.00 ms | 0.00 ms | 0.10 to 0.12 ms |
| 9 of them | 0.01 to 0.02 ms | 0.01 to 0.02 ms | 0.88 to 1.03 ms |

Both drivers ran without errors, and their pictures match.

Saved since then, for grown plants:

- The simpler meshes for far leaves only came into use 20 times too far away, because the engine took the leaves for 1 meter long. A robe a few meters away now draws its leaves with a quarter of the triangles, and farther away with an eighth or less.
- Stems and berries cast no shadow. They are too thin, or hidden in the flower.
- Far away, fewer and larger leaves cover the robe, and flowers have fewer petals. `detail_bias` moves these distances. Updating them in every second frame was tried and dropped: the legs of a running figure came out through the leaves.
- All wearers are updated together on all processor cores.

Processor time in the cloud (4 cores, `--headless`, `wind=3`):

| | Before | Close up | Small on the screen |
| --- | --- | --- | --- |
| 1 robe | 1.5 ms | 1.6 ms | 0.48 ms |
| 9 robes | 16 ms | 6.9 ms | 3.4 ms |

So a single robe close up isn't cheaper for the processor. **The graphics card hasn't timed these savings yet.**

## Limits

- The vines look woven but are drawn on the garment's surface: its edges stay smooth, and there are no holes to see through. They cost nine strands per pixel at most, which no graphics card has timed yet. Compare `vines=0` with the default.
- It works on the processor, leaf by leaf. Use it for a few characters near the camera.
- Plants grow on the side to which the triangles face. If they grow inside, flip the mesh.
- Plants grow on hidden parts of the garment too, and leaves then come out through the skin. Cut those parts away, or paint them black with `use_vertex_colors`.
- Give the garment a color not much darker than leaves in the shade. Between the leaves, dark cloth looks like black holes.
- Bark and plants find their place by the nearest vertex, so a very coarse garment places them roughly.
- Modeled leaves that share vertices count as one piece. Their garment can't also be moved by `MathdotCloth3D`, because both replace the mesh.
- The withering color of modeled leaves needs a `BaseMaterial3D`, and changes for the whole surface at once.

## Run it

```
bash shot.sh ENGINE show=gown grown=40 quick=1 out=/tmp/gown.png
bash shot.sh ENGINE show=warrior cam=chest frames=70 quick=1 out=/tmp/bark.png
bash shot.sh ENGINE show=modeled gloom=1 gloom_at=0.1 frames=2400 quick=1 out=/tmp/gloom.png
```

All keys are at the top of `project/main.gd`. For the time on a graphics card, open `project` with the engine and `-- people=1 seconds=10`, then again with `living=0`, with `people=9`, and with `show=modeled`. Compare the GPU times that it prints.
