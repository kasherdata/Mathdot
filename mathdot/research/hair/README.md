# Hair: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **One strand** is a rough glass thread with color inside. Three kinds of light leave it: a reflection off the surface (white), light that goes through (strongest with the light behind), and light that comes back after a bounce inside (colored, seen from the front). Around the strand, each kind has its own shape; along the strand, each is a bell curve that small scales tilt by a few degrees. `mathdot/checks/hair/lobes.py` works out the shapes from the geometry of a thread and fits a short formula to each.
2. **Color** goes in as what a whole head of such hair looks like. How much one strand takes is worked out from it with the published fit of Chiang and others.
3. **On the way in.** The sun's shadow map knows where its light first hit hair. From there on, light meets a strand every 3 mm on average and each lets part of it through. Half of what goes on went past the strand and has no color yet.
4. **From behind**, the eye sees the far side of a lock, so the light also comes through the lock itself: up to five strands.
5. **From strand to strand.** A small, even part stands for light that went back and forth. Light from the sky gets deeper into hair than into gaps between solid things, so the shade from SSAO counts half.
6. **Soft ends.** Each pixel of a card is drawn or left out by a pattern that changes from frame to frame, and TAA adds up the frames. The pattern also depends on the distance, so cards behind each other don't all miss the same pixel. The shadow map does the same.

The numbers for 3 to 5 were fitted to pictures from Blender's path tracer, not taken from an engine.

## Sources

- Kajiya and Kay, "Rendering fur with three dimensional textures", SIGGRAPH, 1989 (the usual hair shader).
- Marschner and others, "Light scattering from human hair fibers", SIGGRAPH, 2003 (the three kinds of light).
- Zinke and others, "Dual scattering approximation for fast multiple scattering in hair", SIGGRAPH, 2008 (light that passes many strands, split from light around each).
- Chiang and others, "A practical and controllable hair and fur model for production path tracing", EGSR, 2016 (color and roughness, also in Blender).
- Jimenez, "Next generation post processing in Call of Duty: Advanced Warfare", 2014 (the noise pattern).

These are cited from memory of the papers; their ideas were used, not their code.

## Next, if it's worth it

- The way through hair for lamps with shadow maps.
- Finer shadow maps around a head that is talked to.
- Light from the sky that knows its direction.
