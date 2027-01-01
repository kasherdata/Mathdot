# Skin and hair in a talk, compared with Cycles

One clothed character, head and shoulders filling a 1080p screen, drawn by Mathdot and by Blender's path tracer Cycles with the same model, textures, lights, exposure and tone curve. Once in the sun, once by a warm lamp with a second lamp behind the ear.

![Side by side](pictures/skin-and-hair-side-by-side.jpg)

![Face from close by](pictures/skin-and-eyes-close.jpg)

## Result

Mean difference from Cycles on a scale from 0 to 255, and the share of pixels that are off by more than 20:

| | Mathdot today | Real-size skin, hair light, wet eyes | The same with real strands |
| --- | --- | --- | --- |
| Face, sun | 8.6, 6.5 % | 7.0, 2.5 % | 6.8, 2.2 % |
| Face, lamps | 11.4, 12.3 % | 9.6, 5.3 % | 9.7, 5.4 % |
| Hair, sun | 33.9, 65.7 % | 33.6, 64.6 % | 26.5, 56.6 % |
| Hair, lamps | 41.9, 62.9 % | 50.6, 70.7 % | 39.2, 57.4 % |
| Eyes, sun | 43.2, 71.6 % | 20.6, 37.1 % | |
| Eyes, lamps | 38.3, 69.8 % | 11.1, 17.3 % | |

- **Skin is nearly done.** `rendering/mathdot/skin/real_size` more than halves the share of clearly wrong pixels, and what is left is hard to see.
- **The shape of the hair is the big gap.** Inside Cycles, painted hair cards in place of strands change the hair by 35 (sun) and 40 (lamps). Leaving out all scattering in the skin changes the face by only 9 to 10.
- **Better light alone doesn't help painted cards.** This model's hair is a closed shape with strands painted in all directions. `specular_hair` smears its highlight and is worse by lamp light than the usual shader. Cards with strands that run up and down in the texture are another matter, see [hair](../hair/README.md).
- **Real strands work in Mathdot as it is**, as thin ribbons with `specular_hair` ([strand.gdshader](engine/strand.gdshader)): 84,961 strands, 2.0 million triangles. Still off: by lamp light the rim is about three times too bright, and the color is a bit too warm. The hairline is a problem of this test's hair and also shows in Cycles.
- Strands don't lie on the same pixels in both programs, so the numbers for hair say less than the eye does.

## Changed in the engine

They only touch materials that already use `specular_hair`, skin with `real_size` on, or `MathdotEyeMaterial`. Without them, five pictures (sun, omni, spot) are the same to the last bit as before.

1. **Lamps shine through hair.** `specular_hair` let only the sun's light fade from strand to strand. Omni and spot lamps gave a hard shadow, so real strands were black by lamp light. They now read the depth in the shadow map six times, as the sun does. Area lights still give hair a hard shadow.
2. **Lamps shine through ears.** Before, ears glowed in the sun, hardly with an omni lamp and not at all with a spot lamp. Two faults, both from Godot:
   - `light_transmittance_bias` is divided by 100 for the sun but not for lamps, so lamps looked for the far side of the skin 5 cm away.
   - The spot lamp's depth was read the wrong way round (reversed depth) and with a near plane of 0.01 in place of 0.025.

   At the outline that a lamp sees, a texel of the shadow map mixes the skin with what is far behind it, and the way through came out as nothing: a thin red line. Looking two texels further inside removes it.

![Ears before and after, with sun, omni and spot](pictures/ears-sun-omni-spot.jpg)

3. **Folds stay dark.** Real-size skin spread light too far, and that filled the folds of the ears. The table in `subsurface_scattering.glsl` used the measured 3.67, 1.37 and 0.68 mm as the *d* of Burley's curve. They are where its far end falls to 1/e, which is about 3 d. `dip.py` works out the edge of a shadow on flat skin from the measured scattering and absorption. Red now goes 1.15 mm (was 3.1), green 0.57 (1.2), blue 0.38 (0.6). Light through ears fades after 4.2, 1.5 and 0.9 mm (was 7.5, 1.8, 0.8), and a gap in depth stops the blur sooner.

   Cycles' own random walk is wider in red than the measured skins as well, so the reference on the right uses 1.8, 1.37 and 0.85 mm, which gives the measured edge (`step.py`). Ear, sun, mean difference and in the darkest quarter: today 10.7 and 14.5, before 11.7 and 20.0, now 10.0 and 12.9. Ear, lamps: 17.4 and 31.5, 20.9 and 33.9, 17.6 and 30.1. The face keeps its look: 12.7 (before 12.9) in the sun, 14.4 (14.7) by lamps.

   Only the brightness of the color was kept out of the blur at first, so small red marks turned gray. See point 6.

![Ears](pictures/ears-before-after.jpg)

4. **Lids shade the eye.** `MathdotEyeMaterial` has `lid_shadow` (0 by default) and the shape of the opening between the lids. The white gets darker near the lids, and the upper lid casts a shadow on white and iris, however coarse the shadow map is. [fit_lids.gd](../../tools/fit_lids.gd) measures the opening from the face's mesh, one material for each eye, and counts rays where the ball sticks through the face. When the eye turns, give the material the same turn (`lid_turn`). The default white is darker (0.74, 0.70, 0.67). Eyes, sun: 23.5 before, 17.7 now. By lamps it stays at 14.

![Eyes](pictures/eyes-lid-shadows.jpg)

5. **No jagged gray edge in front of the ear.** Three causes, all in `subsurface_scattering.glsl`:
   - The edge of the cheek mirrored the sky and lamps, with the ear in between. Skin with `real_size` now looks up to 4 cm along the mirrored direction in the depth buffer and drops what other skin hides. It uses the normals of the depth prepass if there are any, else the slope of the depth.
   - A black shadow is painted into the color texture there, 3 to 4 pixels per texel in the picture. The brightness of the color stays out of the blur, so its texels stayed sharp. Brightness below 0.0625 now counts as a painted shadow and light runs over it. At 0.16 the steps are gone altogether, but the folds turn pale (20.4 in the darkest quarter).
   - Around a convex edge, the blur took the bend for a gap.

   Ear, sun, mean and darkest quarter: 10.1 and 14.1 (before 10.0 and 12.9, today's skin 10.7 and 14.5). Lamps: 17.0 and 29.5 (17.6 and 30.1). Face: 12.6 (12.8) in the sun, 14.5 (14.4) by lamps. Same edge with TAA, FSR 2 and nothing (`edge.sh`). Checked by eye: nostrils, lips, lids, fingers, hairline. The thin highlight by lamps came from the test, see point 7. Not checked in motion.

   - **The steps themselves** are texels of the color texture (2048 for the head), 7 pixels wide at 1080p from this close. With one plain color they vanish, and with a texture smoothed by less than a texel too (`v.sh w_plain white=1`, `v.sh w_up albtex=x_up.png`). Cycles shows them as well. `shade_along_edge()` now smooths the brightness of the color along an edge, about 0.6 mm each way, never across it. It only works where all changes within 1.2 mm point the same way, so brows, pores and freckles keep their detail (the first try without that rule smeared the brow), and only where 0.3 mm covers a pixel or more, so not from the play camera. Costs 25 to 35 texture reads per skin pixel up close, not timed. Ear and face keep their numbers.

6. **Creases and marks keep their own color.** The blur now gets the tint of the color as well as its brightness. It travels in the alpha of the specular buffer, as 247 by 247 steps in the bits of a half float, in place of how metallic the skin is, which nothing reads after that. The first pass divides light by the color, the second one multiplies it back. Along an edge the tint is smoothed like the brightness, or red blotches show. The pixel itself is now read without filtering: rounding let a trace of skin into lashes, and they turned pink. Ear, sun: 10.1 and 15.0 (before 10.1 and 14.2). Lamps: 16.8 and 30.3 (17.0 and 29.5). Face: 12.7 and 14.5 (12.6 and 14.5). So the numbers stay about the same, and the eye sees the difference. With `real_size` off, five pictures are identical to before. With MSAA there is no tint, as there was no brightness.

7. **The bright streak by lamps was the test's fault.** The ear was drawn with the hair hidden, and this head is open at the back without it. The lamp behind the head shone in through the hole, and its `shadow_bias` of 0.01 is a whole centimeter for an omni lamp, more than the folds of the ear are thick. With hair that only casts a shadow (`hairshadow=1`) the streak is gone. Cycles blocks that light either way. Still different by lamps: the lobe is lit where Cycles has the shadow of the ear's rim, and that is not looked into.

![Cause](pictures/ear-edge-cause.jpg)
![Edge, sun](pictures/ear-edge-day.jpg)
![Edge, lamps](pictures/ear-edge-lamp.jpg)

**Keep `Transmittance Depth` at 0.1.** With real-size skin the way through comes from the shadow map, and the depth is only used where there is none. At 0.00825, as in `r.gd`, a lamp without shadows sends a third of its red light through the whole head. Here every lamp had shadows.

## Not known yet

- **Nothing is timed.** All pictures come from software Vulkan. Six reads per lamp should cost about as much as the soft shadow they replace. The strands are drawn again into each shadow map, so they only make sense for one or two characters in a talk.
- Moving hair, Direct3D 12, and a fade from strands to cards with distance.
- An omni lamp's shadow map was large here (4096 per lamp). With a small one, ears glow less.

## Run it

The scripts expect everything in `/tmp/w`, the engine project in `/tmp/w/g`, and `pip install bpy scipy pillow`. The character is `Female_Adult_15` from [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT, © Microsoft); the model isn't in this repository.

1. `prep.py` (model), `params.py` (lights), `strands.py`, `ribbons.py`.
2. Cycles: `python cyc.py '{"light":"day","out":"c_day","spp":...}'`, and `lamp`. Eyes need about 900 samples without clamping, or the light through the lens gets lost, so they were drawn apart and put in.
3. Mathdot: `gd.sh true light=day skin=new hair=new eyes=new out=d_new`, see `fin.sh` for strands.
4. `score.py`, `final.py`. `ears.sh` draws the ears, with the project in `ears`. `off.sh` draws the pictures with everything off.
