# Water, varnish, dust and gold leaf on any material

One material with something on top, and the right reflection from each. All three are off by default.

![Clear coat, now, and path traced](pictures/before-now-traced.jpg)

Top: Godot's clear coat, and the usual way to fake dust and gold in one material. Middle: now. Bottom: Blender's path tracer, with real shells of water and varnish and a real cloud of dust. From left to right: water on stone, varnish on wood, dust on blue glaze, gold leaf on red clay, and gold leaf under varnish. There are puddles between the cobbles.

## Use

Forward+ only. In a `StandardMaterial3D`, turn on one or more of these groups. From the surface up they lie in this order: leaf, dust, film.

| Group | For | Main values |
| --- | --- | --- |
| Film of Water or Varnish | Wet stone, puddles, lacquer, ice, oil | `film_ior` (water 1.333, varnish 1.5), `film_roughness`, `film_color`, `film_bumps` (0: lies flat as water does, 1: follows the bumps) |
| Dust | Old rooms, unused things | `dust_density` (0.1 a little, 1 a lot), `dust_color` (of a thick pile) |
| Gold Leaf | Gilded wood and stone, silver, copper | `leaf_color`, `leaf_roughness` |

Each has a texture that says where it is. Draw cracks in the leaf there, or puddles in the film.

In your own shader, write `FILM_COVER`, `FILM_IOR`, `FILM_ROUGHNESS`, `FILM_COLOR`, `FILM_NORMAL`, `DUST_DENSITY`, `DUST_COLOR`, `LEAF_COVER`, `LEAF_COLOR` or `LEAF_ROUGHNESS` in `fragment()`. [puddle.gdshader](project/puddle.gdshader) is water of any depth, clear at the rim and green in the middle.

These only say what a layer looks like. Where it is wet, dusty or worn can come from anywhere, such as the review branches `dots-build-rain` and `dots-build-surface-wear`.

## How close it is

Mean difference from the path traced picture, on a scale from 0 to 255. Both with traced reflections and the detailed bounced light on, 640 x 287.

| | Clear coat and the usual ways | Now |
| --- | --- | --- |
| Water on stone | 25.3 | 3.3 |
| Varnish on wood | 26.0 | 4.0 |
| Dust on glaze | 17.0 | 7.2 |
| Gold leaf on clay | 12.5 | 7.7 |
| Gold leaf under varnish | 29.6 | 7.1 |
| Ground with puddles | 15.5 | 4.7 |

At night, with a light panel as the only lamp: 2.5, 3.7, 4.7, 6.9, 6.1 and 6.0.

- **Off:** screen-space reflections (full size, half size, with MSAA 2x) give the same picture as before, pixel for pixel. With bounced light two runs of the same build differ by 1 of 255 here and there; old against new build is not more.
- Vulkan's validation is quiet, also with MSAA. Mobile and Compatibility still draw and leave the layers out.
- It works on see-through surfaces, also with Sorted Layers, and with omni, spot and area lights.

## What it costs

Not measured on a graphics card. On a processor, which is no guide for one, a puddled floor that fills a 960 x 540 picture took 131 ms bare, 144 ms with clear coat and 163 ms with a film.

- Materials without layers cost next to nothing more: a few sums per pixel in the passes that make reflections.
- Once a project uses a film or a leaf, the normal and roughness buffer doubles: 8 MB more at 1080p.
- No extra pass and no extra ray. Traced reflections do more work where a dull floor turns into a wet one, because it then has a reflection to trace.

## Limits

- A pixel has one sharp reflection. It is the film's, or the metal's if the film lies on metal. The other one is made from the bounced light.
- Dust is 15 to 45 % too dark at the very rim of round things.
- The film has no thickness that shifts what is below it, and water has no edge that bends up. For lakes and rivers there is `MathdotWaterBody3D`.
- No caustics.
- Not with per-vertex shading or `specular_hair`.
- A light() function of your own lights the surface as if it were bare; the layers are added after it.

## For PC Claude: time it, only after the owner said yes

1. Build this branch and run `python maketex.py` once (numpy and Pillow).
2. `godot --path project --resolution 1920x1080 --rendering-driver d3d12 -- look=none cam=floor frames=60 time=300 out=none.png`, then the same with `look=before` (clear coat) and `look=now`. Each prints the card's median time. Then with `vulkan`. The card should have nothing else to do.
3. Again with `gi=1 ssr=1` and, in a copy of `project.godot`, `mathdot/traced_reflections/enabled=true`. That is the case that counts for wet streets.
4. Is the picture on Direct3D 12 like the one on Vulkan? The new 16 bit buffer has never run there. Puddles that reflect the sky and not the wall would mean that the lower 8 bits got lost.

Without a graphics card: `shot.sh` makes a picture, `cyc.py` the path traced one, `judge.py` compares them, `dust.py` shows where the numbers for dust come from.
