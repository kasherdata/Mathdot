# Skin of real size: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **How far.** In measured skin, the far end of the curve falls to 1/e after about 3.7 mm for red, 1.4 mm for green and 0.7 mm for blue. Burley's curve says how much comes out at which distance. `kernel.py` sums it up along lines, because the blur runs in two passes, across and down.
2. **On the screen.** Each pixel turns millimeters into pixels with its own depth and the slope of the surface. Where all of it fits into one pixel, the blur is skipped.
3. **Gaps.** A neighbor only counts as much as light can get there: where the depth jumps, the pixel keeps its own light instead.
4. **Freckles stay sharp.** Light spreads under the skin, but the color is mostly added where it leaves. So the light is divided by the brightness of the color, blurred, and multiplied again. The brightness travels in the alpha of the picture: strength in eighths before the point, brightness behind it.
5. **Through thin parts.** The shadow map gives the way that sunlight takes through an ear. It fades with that way, red last. Where the map is coarser than half a millimeter, the way is taken to be longer by what it may be wrong, or noses would glow.

The size of the curve was first fitted to Blender's random walk, which spread red three times too far for the measured skins and filled the folds of ears. Since 2026-12-31 it follows the measured skins directly: [checks/talk-skin-hair](../../checks/talk-skin-hair/README.md).

## Sources

- Jensen, Marschner, Levoy and Hanrahan, "A practical model for subsurface light transport", SIGGRAPH, 2001 (the distances).
- Christensen and Burley, "Approximate reflectance profiles for efficient subsurface scattering", Pixar, 2015 (the curve).
- Jimenez and others, "Separable subsurface scattering", Computer Graphics Forum, 2015 (two passes; Godot's skin comes from this work too).
- Golubev, "Efficient screen-space subsurface scattering using Burley's normalized diffusion in real time", SIGGRAPH course, 2018 (light without color, real sizes).

These are cited from memory of the papers; their ideas were used, not their code.
