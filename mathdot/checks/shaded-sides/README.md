# Check: shaded sides in low sun

Reported on 2026-12-31 in [true-render-around-hero](../../research/true-render-around-hero-2026-12-31/README.md): next to Cycles, people and walls come out darker on their shaded sides in low sun, and bounced sunlight looks too white.

**Both are true of those pictures, and there are two causes.**

1. **The software driver, most of it.** Without a graphics card, Mesa's lavapipe rounds filtered 8 bit textures. Each sunlit wall then shades itself in SDFGI's voxels, so the warm light it should give back is missing, and only the bluish light of the sky is left. That is both faults at once. `GALLIVM_PERF=no_aos_sampling` cures it. A graphics card doesn't round like that ([two traps](../detailed-bounce/README.md)), so there was nothing to repair in the engine.
2. **Detailed bounced light, the rest.** Its average over neighbors made round and bumpy things too dark. That was a fault of ours and is repaired here, in `detail_gi.glsl` ([why](../../research/detailed-bounce/README.md)). It needs no switch of its own: with `mathdot_detailed_bounce` at 0 nothing changes.

## Numbers

The scene and the lights of the report: Sponza cut open, three people, sun 34° high from ahead, 960x648. Light on places without direct sun, 1.00 is Cycles. The last number is red divided by blue, where a lower one means whiter.

| | People | Ground | Walls | Walls, red / blue |
| --- | --- | --- | --- | --- |
| Cycles | 1 | 1 | 1 | 1.17 |
| SDFGI as in the report (software driver's fault, feedback 0.5) | 0.43 | 0.80 | 0.27 | 0.65 |
| SDFGI without that fault (feedback 1.0) | 0.82 | 0.93 | 0.67 | 1.28 |
| Detailed bounce 1, before | 0.86 | 0.97 | 0.81 | 1.03 |
| **Detailed bounce 1, now** | **1.02** | **1.01** | **0.96** | **1.05** |

Average difference from Cycles' picture there, 0 to 255: people 6.0 before and 4.3 now, walls 3.8 and 2.5, the whole picture 4.6 and 4.0. Occlusion was off in all rows, because the software driver can't do it. At a third of these pixels and fewer frames, the faulty rows were as low as 0.25, 0.43 and 0.16.

With the same sun 62° high, 480x324, detailed bounce 2: people 0.77 before and 0.92 now, walls 0.84 and 0.97, sunlit ground 1.02 both times.

The places of the [look test](../look-test/README.md), 480x270, detailed bounce 2 (the last three: 1), average difference from Cycles, and the light in the darker half of the picture:

| View | Before | Now |
| --- | --- | --- |
| Hall | 5.23, 0.86 | 4.56, 0.93 |
| Metal | 5.23, 0.94 | 4.65, 1.01 |
| Sofa and cloth | 3.36, 0.79 | 3.02, 0.84 |
| Face in the shade | 4.69, 0.87 | 4.22, 0.95 |
| Yard | 5.95, 1.09 | **6.19**, 1.11 |
| Plants | 9.52, 1.13 | **10.01**, 1.16 |
| Hall, turned by 45° | 5.31, 0.90 | 4.83, 0.98 |
| Yard, sun 16° high | 4.97, 1.04 | 5.00, 1.08 |
| Hall at night, three lamps | 5.98, 1.09 | **6.15**, 1.13 |

The bold ones got a little worse. Those views were too bright before, and the loss had hidden some of that. In the yard, the shadow on the floor did get closer (0.82 0.87 0.96 before, 0.86 0.92 1.03 now), the shaded wall went from 1.01 to 1.07. The tiles on the floor are of another size in Cycles' yard, which is most of the difference there, before and after. In the plants it is the gaps between blades of grass.

Closed rooms leak as much as before (0.005 to 0.129 of white, each within 0.002). With the setting at 0, two engines differ by 0.0008 of 255 on average, two runs of one engine by 0.0007.

## What is left

- Shaded walls are still a little whiter than in Cycles (1.05 against 1.17), people too (4.2 against 4.7). On surfaces of one grey the color is exact, and stone lit only by bounced sunlight has the right color within 2 %. Strongly colored cloth and skin lose most. Cycles takes the shine off the color underneath and Godot adds it on top, which may be the reason; that wasn't tested.
- Blue cloth seen at a flat angle gets about a quarter less red than in Cycles. That is shine from the sunlit ground.

## On the PC

Not run on a graphics card yet. Nothing was added to the shader, one sum fell away, so the time should stay the same.

1. Build this branch, and run `python mathdot\checks\together\run.py --engine PATH\TO\THE\BUILD.console.exe --set light3`.
2. Are the face and both halls as close to the path traced pictures as in round 4, or closer? Is the time the same?
3. In a level with low sun: do the shaded sides of people and bumpy walls look right, and does anything flicker that didn't before?

## Run it again

On Linux without a graphics card. `/tmp/w` is the work folder, as in the report. Get the models and build `scene.glb` with `scene.py` from the report's folder, copy this folder there, then:

```
python params.py
python cyc.py '{"mode":"low","crop":1,"spp":96,"out":"c_low"}'
python cyc.py '{"mode":"low_sun","crop":1,"spp":24,"b":0,"out":"c_dir"}'
python cyc.py '{"mode":"low","crop":1,"op":"geo2","out":"c_geo"}'
RES=960x648 ./shot.sh ENGINE detail.cfg 1 mode=low out=new warm=20 frames=16 fb=1 ssao=0 ssil=0
RES=960x648 ./shot.sh ENGINE - 0 mode=low out=report
python measure.py c_geo c_low c_dir new report
```

The pictures aren't here, because Sponza has its own license.
