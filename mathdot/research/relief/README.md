# Stone with real depth: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **Where the view goes on the texture.** From one pixel to the next, both the place on the surface and the place on the texture change. Comparing the two gives the direction in which the view moves over the texture, and how fast. That works for any mapping, so no tangents are needed.
2. **Search.** The view ray goes down from the surface in equal steps until it is below the relief. The hit is then where a straight line between the last two places crosses the ray.
3. **Triplanar.** Searching on all three sides would cost three times as much. The search only follows the side that the surface faces most, and moves the place in the world by the result, so the other two sides follow.
4. **Depth.** The pixel gets the depth of the hit, so everything later in the frame (contact shadows, SSAO, reflections, fog, temporal anti-aliasing) sees stones and not a flat wall.
5. **Light.** Lights and shadow maps get the place of the hit too, so shadows bend over the stones. For that, the mesh is sunk by the depth of the relief while shadow maps are drawn. Otherwise it would shade its own hollows. Both lines come from a note by the lane of applied research (`review/claude-applied-research-5`, `deep_relief`).
6. **Hollows.** A place that is lower than the blurred heights around it gets a little less light.
7. **Far away**, the relief is smaller than a pixel. It then fades out and the search is skipped.

## Heights from a normal map

Normals give slopes, and noise makes them disagree with each other. The heights whose slopes fit best in the least squares sense have a direct solution with the Fourier transform (Frankot and Chellappa). It takes for granted that the texture repeats, as floor and wall textures do.

## Sources

- Policarpo, Oliveira and Comba, "Real-time relief mapping on arbitrary polygonal surfaces", I3D, 2005.
- Tatarchuk, "Dynamic parallax occlusion mapping with approximate soft shadows", I3D, 2006 (the straight line between two steps).
- Mikkelsen, "Bump mapping unparametrized surfaces on the GPU", Journal of Graphics Tools, 2010 (directions from pixel to pixel in place of tangents).
- Frankot and Chellappa, "A method for enforcing integrability in shape from shading algorithms", IEEE PAMI, 1988.

These are cited from memory of the papers; their ideas were used, not their code.

## Next, if it's worth it

- The same as a shader include, for games with their own ground shaders.
- Rounded outlines at corners.
