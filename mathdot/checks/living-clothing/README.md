# Living plant clothing

`MathdotLivingClothing3D` lets plants live on what a character wears. It does nothing unless a scene has the node. Its class reference explains every property.

| What | How |
| --- | --- |
| Growth | Shoots climb from a few roots to bare places, put out leaves, then flowers and berries. A cut closes again. |
| Withering | Set `sap_rate` below zero. The tips go first: leaves droop, turn yellow and brown, and fall. With sap they come back. |
| Sunlight | A leaf turns toward the sun as fast as the light that misses its sides pulls it, so one that faces the sun stays. It never turns into the garment. |
| Wind and movement | Every leaf and flower is a damped spring at its stalk, solved exactly for each frame, so it can't blow up at a low frame rate. |
| Moods | `joy` opens flowers. `guard` closes them, folds leaves and grows thorns. Both spread from the heart. |
| Bark | `brace(place, seconds)` grows it before a strike lands. `hit(place)` breaks it and says how much of the hit it took. |
| Clothes with modeled leaves | Name their surfaces in `leaf_surfaces`, `petal_surfaces` and `thorn_surfaces`. Each leaf then gets a bone of its own. Materials stay as they are. |
| Cloth | Set `cloth` to a node such as `MathdotCloth3D`. Grown plants then follow the folds. Modeled leaves follow only the bones. |

## What was checked

In the cloud, on Linux with a software Vulkan driver, 2026-12-30 and 31:

- Six engine tests (`--test --test-case="*LivingClothing*"`): the garment gets covered and nothing leaves it, a cut closes, withering and regrowth, sun at 20 and 120 frames a second, folding, and modeled leaves whose stalks are found and whose mesh is given back.
- Pictures and films of each row in the table, looked at by eye.
- The resting pose of modeled leaves against the same garment without the node: under 0.1 % of the pixels differ, along edges.
- On a private garment of 3,541 modeled pieces, the stalks of all 2,552 leaves and petals were found within 0.1 mm of the ones that its maker had written down.

Processor time of the node in the cloud: about 1.5 ms for a robe with 2,385 leaves and 200 flowers, and about 2.2 ms for that private garment.

**Not checked:** time on a graphics card, Direct3D 12, the Mobile and Compatibility renderers, a real game.

## Limits

- It works on the processor, leaf by leaf. Use it for a few characters near the camera.
- Plants grow on the side to which the triangles face. If they grow inside, flip the mesh.
- Bark and plants find their place by the nearest vertex, so a very coarse garment places them roughly.
- Modeled leaves that share vertices count as one piece. Their garment can't also be moved by `MathdotCloth3D`, because both replace the mesh.
- The withering color of modeled leaves needs a `BaseMaterial3D`, and changes for the whole surface at once.

## Run it

```
bash shot.sh ENGINE show=gown grown=40 quick=1 out=/tmp/gown.png
bash shot.sh ENGINE show=warrior cam=chest frames=70 quick=1 out=/tmp/bark.png
bash shot.sh ENGINE show=modeled wither=0.1 frames=540 quick=1 out=/tmp/dry.png
```

All keys are at the top of `project/main.gd`. For the time on a graphics card, open `project` with the engine and `-- people=1 seconds=10`, then again with `living=0`, with `people=9`, and with `show=modeled`. Compare the GPU times that it prints.
