# Motion blur: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **How far each pixel moves.** The engine already knows it for TAA. Where nothing moved by itself, it follows from the distance and the camera. The way is scaled to the time the shutter is open, which is the same at any frame rate, and the camera's part can be turned down.
2. **Tiles.** For each tile, as wide as the longest blur, the shader keeps the longest way in it, and then the longest that can reach it from a neighbor. Tiles where nothing moves are copied and cost next to nothing.
3. **Reading along the way.** A blurred pixel reads the picture on both sides along the longest way near it, and every other time along its own way. A sample counts if it is in front and moves far enough to get here, or if this pixel moves and uncovers it. Distances decide what is in front.
4. **What nobody saw.** Behind the edge of something fast there is a strip the camera never drew. The sample on the opposite side stands in for it.
5. **Noise instead of steps.** Each pixel starts at a slightly different place, in a pattern that changes from frame to frame, so that TAA smooths it. Tiles are looked up with a small shift, so that their edges don't show.

The blur runs before auto exposure and glow, on the bright picture, so that a bright spark leaves a bright streak.

## Sources

- McGuire and others, "A reconstruction filter for plausible motion blur", I3D 2012 (tiles, and which samples count).
- Guertin, McGuire and Nowrouzezahrai, "A fast and stable feature-aware motion blur filter", HPG 2014 (two ways, shifted tiles).
- Jimenez, "Next generation post processing in Call of Duty: Advanced Warfare", SIGGRAPH course, 2014 (the opposite side, the noise pattern).

These are cited from memory of the papers; their ideas were used, not their code.

## Next, if it's worth it

- Motion for see-through things and particles.
- A switch for single objects that should stay sharp.
- No blur in the frame after a cut from one camera to another.
