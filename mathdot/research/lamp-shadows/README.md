# Lamp shadows: how they work

No Unreal source was opened. The idea of one shared budget for all lamps is public knowledge (MegaLights, and Wyman's work before it); the code here was written from the papers below.

1. **Pick.** Each pixel goes once through the lamps in its cluster, computes how much light each would give, and keeps one by chance, brighter ones more often. One pass over a list of unknown length is enough for that (Chao, 1982; Vitter's reservoir, 1985).
2. **Trace.** From the pixel, a ray goes to a random point on the lamp and is compared with the depth buffer at 24 places, denser near the pixel. Something counts as in the way if the ray passes behind it by less than `thickness`.
3. **Share, not light.** The result isn't light but the part of the light of all these lamps together that arrives, for red, green and blue. It's 1 minus what is blocked: the light of the picked lamp, divided by its chance and by the light of all lamps. On average that's exact for any mix of colors, so the shadow of a blue lamp is orange if the others are orange. Counting what is blocked, and not what arrives, keeps places without shadows free of noise, and textures and highlights never blur.
4. **Ask the map.** A small shadow map for each lamp says what stands between it and the pixel, seen or not. If the depth buffer found nothing, the map decides. If it found something farther than a few map pixels away, the map has to agree within four of its pixels, because the depth buffer can't tell how thick things are. Close to the pixel, the depth buffer decides alone, since the map is too coarse there. Of the maps that something moved in, those that have waited longest are drawn again first, two in a frame. Godot's volumetric fog reads the same maps.
5. **Smooth.** The share is blended with the last 16 frames, kept within what the neighbors see now, and smoothed three times between pixels on the same surface.
6. **Light.** The forward pass lights as always and multiplies lamps without a map by the share.
7. **Half the size.** Steps 2 to 5 run for one of four pixels, another one in each frame. Each pixel of the frame then takes the share from the four around it that lie on the same surface.
8. **Skip.** Tiles of 8 by 8 rays note whether any ray was blocked. Where nothing was, there and next to it, blending and smoothing are skipped. The limit in step 5 would have cut off what is left there anyway, so the picture stays the same.
9. **Real maps for the brightest.** Lamps are ranked by strength and by how large their reach looks from the camera. The first eight are treated like lights with a shadow map. One that already has a map counts 1.25 times, so that two equal lamps don't take turns. If no lamp is left, steps 1 to 8 don't run at all.

## Sources

- Chao, "A general purpose unequal probability sampling plan", Biometrika, 1982.
- Shirley, Wang and Zimmerman, "Monte Carlo techniques for direct lighting calculations", ACM TOG, 1996 (one ray for many lights).
- Heitz, Hill and McGuire, "Combining analytic direct illumination and stochastic shadows", I3D, 2018 (light without noise times a noisy share).
- Kopf and others, "Joint bilateral upsampling", ACM TOG, 2007.
- Dammertz and others, "Edge-avoiding a-trous wavelet transform", HPG, 2010.
- Jimenez, "Next generation post processing in Call of Duty: Advanced Warfare", SIGGRAPH course, 2014 (the noise pattern).

These are cited from memory of the papers; their ideas were used, not their code.

## Next, if it's worth it

- Where the screen can't tell, follow SDFGI's distance fields, so that walls hold back light from the next room.
- Leave things that don't move in the small maps, and draw only people again.
