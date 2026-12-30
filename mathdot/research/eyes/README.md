# Eyes: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **Shape.** The front of an eye is part of a smaller ball, the cornea, with a radius of about 7.8 mm on an eyeball of 12 mm. The shader moves the points of any ball onto this shape, and finds the exact place and normal for each pixel, whatever the mesh is.
2. **Looking in.** The ray from the camera bends at the cornea, as into water, and goes on to the iris about 3.6 mm behind its tip. So the iris looks deep, moves against the white when one walks by, and looks a little larger.
3. **Light going in.** For a place on the iris, the shader finds where on the cornea the light came in: a guess, corrected three times. The cornea is also a lens. How much it gathers the light there follows from the two radii of the light front after it bends (Coddington's equations, 1829). This gives the bright edge on the far side of the iris and the dark one on the near side. `iris_light.py` compares it with six million rays: the mean is right within 1 % up to 60 degrees and 7 % at 75.
4. **Color.** The color of the iris is meant as one sees it from the front. The losses at the cornea and the spread of light that leaves water are taken into account once, so that pictures of irises can be used as they are.
5. **Wet surface.** Reflections use the round, clear surface and never the iris. A small eye far away gets a wider highlight, so it doesn't sparkle.
6. **White.** Red light goes a little farther in the white than blue, so its shadow edge is soft and warm. Fitted to Blender's path tracer.

## Sources

- Le Grand and El Hage, "Physiological optics", 1980 (the measures of an eye).
- Born and Wolf, "Principles of optics" (Coddington's equations).
- Jimenez and others, "Next-generation character rendering", GDC 2013 (what eyes in games need).
- Kaplanyan and others, "Filtering distributions of normals for shading antialiasing", HPG 2016 (small highlights).

These are cited from memory; their ideas were used, not their code.

## Next, if it's worth it

- A line of tears where the ball meets the lower lid.
- Eyes that are painted on a face that is one mesh: only the wet surface could be added there.
