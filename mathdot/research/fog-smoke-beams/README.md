# Light in fog and smoke: how it works

No Unreal source was opened. The code was written from what follows from the equation for light in fog, and from the papers below.

1. **Eight places instead of one.** The gas shader walks through the smoke along the line of sight anyway. It now also notes, for each eighth of the way, how much of the smoke that is seen lies there, and where. The new shader output `LIGHT_SPOTS` (a `mat4`: eight distances from `LIGHT_VERTEX`, eight shares) hands that to the engine. For each lamp, the engine reads the shadow map and the falloff at each place and adds them up by their share. That sum is what a beam in smoke is.
2. **Fog over smoke.** The fog is taken at the depth where most of the smoke is seen, and counts as much as the smoke covers.
3. **Lamps dimmed by fog.** Between a cell of fog and a lamp, the density is read in a few places from the last frame's fog, and the light falls off with Beer's law. The last frame is used because the density of this one is still being written.
4. **No trail.** The fog keeps 90 % of the last frame. In each cell, the part of the light that comes from lamps that just moved now lowers that. It's counted without shadows, so the place that a spell has left forgets as well. Moving lamps are read at the middle of the cell without jitter, and their light is averaged over the size of the cell, or the cell they fly through would flash.
5. **Smooth shadows from dots.** Smoke is drawn into shadow maps as dots in Bayer's order, which repeats after four. Sixteen reads, one dot apart, see every dot of the pattern once, wherever they start. Omni lights are drawn into a cube first and then copied into two round maps, which changes the size of a dot. `omni_dot_size` works it out from the direction: both maps' pixels for each angle are known. A lamp is only read like this if smoke was drawn into its map.
6. **Shadows that move.** A lamp draws its map again only if something in it changed. The gas changes inside a texture, which the engine doesn't see. The caster now uses `TIME`, which tells it.
7. **Own light.** The light of a `MathdotFire3D` is one point that stands for flames all over the gas. Seen from that point, its own smoke casts no shadow.

## Sources

- Max, "Optical models for direct volume rendering", IEEE TVCG, 1995.
- Wronski, "Volumetric fog", SIGGRAPH course, 2014 (fog in cells of the view, kept over frames).
- Bayer, "An optimum method for two-level rendition of continuous-tone pictures", 1973.
- Brabec, Annen and Seidel, "Shadow mapping for hemispherical and omnidirectional light sources", 2002 (the two round maps).

These are cited from memory; their ideas were used, not their code.

## Next, if it's worth it

- Shadows of fog clouds on floors and walls: the same reads of last frame's fog, in the forward pass.
- The sun through clouds of fog.
