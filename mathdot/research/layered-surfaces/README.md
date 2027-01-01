# Layered surfaces: how it works

A film, dust and a metal leaf on top of any material. [How to use them, and how close they are](../../checks/layered-surfaces/README.md). The code is in `surface_layers_inc.glsl`.

## Why not clear coat

Godot's clear coat is one fixed varnish (index 1.5). It can't be water, can't have a color, and can't have ripples. It takes its light away from the surface once, on the way in only, and nothing comes back down, so wet stone stays as pale as dry stone. In a room it reflects the sky, because traced and screen-space reflections, SDFGI and VoxelGI have one reflection per pixel, and that is the surface's.

## The film

Light meets the film twice and is bent each time.

- **Its own reflection:** Fresnel's formula for both polarizations, with the film's own normal and roughness.
- **Below it:** the surface is lit with the bent directions, from the lamp and to the eye. With the film's index `n`, what comes back is `through(in) * through(out) * cos(in) / (cos(in, below) * n * n)` times what the surface does there. The `n * n` is there because light spreads when it leaves the film.
- **Why wet things are dark:** of scattered light, water throws 47 % back down and varnish 60 %. The surface gets another go at it and keeps some each time. All bounces add up to `1 / (1 - color * back)`. Egan and Hilgeman's fit gives `back` for any index.
- **Less shine below:** stone in water reflects 0.3 % head-on and not 4 %, since the two are so alike. Metals hardly change, as they reflect by absorbing.
- **Wider highlights:** a highlight that is made below the film leaves it `n` times as wide.
- **Color:** the light is absorbed along the way it really goes, longer at a slant.

Partly covered pixels use an index between 1 and the film's. So nothing jumps at an edge, and a cover of 0 is exactly the bare surface.

## Dust

A cloud of grains that scatter to all sides. The first scattering is exact (Lommel and Seeliger). What bounces between grains, and what gets through to the surface, are short formulas after Hapke. Five numbers in them are fitted to a program that follows single rays (`dust.py`). The user picks the color of a thick pile, and van de Hulst's formula, turned around, gives what one grain does.

## Leaf

A second metal highlight next to the surface's own, each with its own roughness, mixed by cover. Mixing the two roughnesses in one highlight instead gives a third material at every edge, and from afar everywhere.

## Two surfaces in one buffer

Reflections are made in passes of their own, from the normal and the roughness that the depth prepass stores. The film needs its own there, but bounced light still has to fall on the bumpy stone below, so one can't replace the other.

With the first film or leaf in a project, that buffer gets 16 bits per number in place of 8. The upper 8 bits are the surface, the lower 8 the one that makes the sharp reflection. Every other pass reads the numbers as always and is off by less than one step in 256. Passes that make reflections take the lower bits (`normal_roughness_layers_inc.glsl`). Where there is no layer, both halves are written the same. An 8 bit buffer, read as 16 bits, looks just like that (255 is to 65535 as 1 is to 257), so these passes need no switch and no second version.

A pixel still has only one sharp reflection. It follows the film, or the metal below it if there is one, since that is many times brighter. The other one takes the bounced light as its reflection, the more the two differ. That is close for dull surfaces.

## Tried, or left out

- The film always gets the sharp reflection: gold under varnish then looked evenly yellow, without the room in it (error 9.7, now 7.1).
- The film's normal in place of the surface's in the prepass, without a second one: would have lost the bumps in bounced light. Not built.
- Light that bounces between the film and a shiny surface below it, and between dust and surface: too little to see.
- Interference colors of very thin films: `thin_film` in MathdotShaders does that.

## Sources

- Augustin Fresnel's equations. W. G. Egan and T. W. Hilgeman, *Optical Properties of Inhomogeneous Materials*, 1979 (the fit for light thrown back).
- John Lekner and Michael Dorf, *Why some things are darker when wet*, Applied Optics, 1988.
- Andrea Weidlich and Alexander Wilkie, *Arbitrarily Layered Micro-Facet Surfaces*, 2007 (bent directions for the surface below).
- James Blinn, *Light reflection functions for simulation of clouds and dusty surfaces*, 1982. Bruce Hapke, *Bidirectional reflectance spectroscopy*, 1981. H. C. van de Hulst, *Multiple Light Scattering*, 1980.

No code from any of them, and Unreal's source was not opened.
