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

Both only touch materials that already use `specular_hair`, or skin with `real_size` on. Without them, five pictures (sun, omni, spot) are the same to the last bit as before.

1. **Lamps shine through hair.** `specular_hair` let only the sun's light fade from strand to strand. Omni and spot lamps gave a hard shadow, so real strands were black by lamp light. They now read the depth in the shadow map six times, as the sun does. Area lights still give hair a hard shadow.
2. **Lamps shine through ears.** Before, ears glowed in the sun, hardly with an omni lamp and not at all with a spot lamp. Two faults, both from Godot:
   - `light_transmittance_bias` is divided by 100 for the sun but not for lamps, so lamps looked for the far side of the skin 5 cm away.
   - The spot lamp's depth was read the wrong way round (reversed depth) and with a near plane of 0.01 in place of 0.025.

   At the outline that a lamp sees, a texel of the shadow map mixes the skin with what is far behind it, and the way through came out as nothing: a thin red line. Looking two texels further inside removes it.

![Ears before and after, with sun, omni and spot](pictures/ears-sun-omni-spot.jpg)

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
