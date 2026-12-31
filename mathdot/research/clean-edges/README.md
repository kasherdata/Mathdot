# Clean edges: how it works

One picture can't tell how much of a pixel an edge covers. Many pictures can, if each looks at a slightly different place in the pixel. So the camera shakes by parts of a pixel, 16 places in turn, and the pictures are averaged. That's what every TAA does. The work is in moving the old average along with the things in it, and in knowing when it is wrong.

These notes are meant to be enough to build the method again in another engine. No Unreal source was opened, and the code was written from the ideas below.

## What it needs

For each pixel of the frame: the color before tone mapping, the depth, the step to where the same point was a frame ago, and which part of the color comes from see-through things. Also the camera now and a frame ago, and where in the pixel this frame looked. It keeps two pictures from frame to frame, each with four half floats: the average color and how many frames are in it; and the motion, one over the distance, and a lock (see 6).

## The steps

1. **Squeeze the colors:** `c / (1 + max(r, g, b))`, and undo it at the end. Otherwise one bright sample fills a whole pixel.
2. **Whose motion?** The pixel takes the motion of the nearest thing in its 3 x 3 neighborhood, so that the smooth border of a thing travels with it. **Only across real edges though**, where the two motions differ by more than a tenth of a pixel. On a floor seen at an angle, the nearest neighbor is always the pixel below, which moves a hundredth of a pixel more. That adds up, and floors creep and blur.
3. **Motion at full precision.** A motion buffer with half floats rounds to about a hundredth of a pixel, at even speed always the same way. What stands still in the world doesn't need the buffer: its motion follows from the depth and the two cameras. Written with one over the distance and three rows of a matrix made with doubles (`clean_edges.cpp`), because the inverse of a projection matrix loses just those digits. The buffer counts where it says something else by more than 0.03 pixels.
4. **Is the memory about the same thing?** No, if what was there moved differently, if it was more than 4 to 10 % nearer, or if it lay outside the picture.
5. **How long to remember.** Reading the old picture between two pixels blurs it, and that happens again in each frame. So the memory is short when the step ends between pixels (2 to 3 frames) and long when it ends on one (16). A slightly sharper filter than Catmull-Rom (0.75 in place of 0.5) makes up for part of the loss. **This one rule did more than all the others:** with a running camera and a memory of 16 frames, the picture was worse than without smoothing.
6. **Pull back what looks wrong.** The old color has to lie in the range of the 3 x 3 colors around it (mean and spread, in YCoCg), or it is moved to the border of that range, and most of the memory is dropped. Thin bars and hairs are the exception. In some frames all samples miss them, and then the range says that they aren't there. So a pixel whose sample is brighter or darker than both sides is locked for 10 frames, and keeps its memory. A shadow's border isn't thin, so moving shadows don't trail.
7. **See-through things** have no motion of their own. Where they are and the memory shows something else, the memory is dropped, and they never lock. Sparks stay bright and leave no specks.
8. **The new color** is an average of the 3 x 3 samples, weighted by their distance from the middle of the pixel. Wide when there is no memory, so that new places have soft edges at once, narrow otherwise. A frame that looked at the border of the pixel weighs less than one that looked at its middle.
9. **A little sharpening** at the end, never past the colors of the neighbors.

## Dots in hair

Godot's alpha hash compares the opacity with a number that sticks to the surface, so the same dots are there in all frames, and no averaging removes them. Now the number moves on by the golden ratio in each frame. 16 frames together reach the right opacity to about a sixteenth. It works with FSR 2 as well.

## Tried and dropped

- One rule for thin things and shadows, "wait for three frames before you believe a change": shadows behind a runner were torn to pieces.
- A narrower filter for the new color: thin bars got stairs again.
- A longer memory for locked pixels in motion: more blur, hardly fewer dots.
- MSAA with it: no gain worth its price in this scene.

## Sources

- Karis, "High-quality temporal supersampling", SIGGRAPH course, 2014 (nearest neighbor's motion, squeezing colors, clipping, weights around the middle).
- Salvi, "An excursion in temporal supersampling", GDC 2016 (range from mean and spread).
- Yang, Liu and Salvi, "A survey of temporal antialiasing techniques", 2020 (what makes memories blur; how motion can tell that something was hidden).
- AMD's public description of FSR 2 (that thin things need a lock). Its code is in Godot, and was not used here.
- Jimenez, "Filmic SMAA", 2016 (a cubic filter from 5 reads).
- Wyman and McGuire, "Hashed alpha testing", 2017 (the dots, and moving them from frame to frame).

These are cited from memory; their ideas were used, not their code.

**Dot's research:** `direct-clip-delta-motion` says that a better formula for motion mostly drowns in the buffer's rounding. That's right, and why step 3 goes around the buffer. `temporal-signed-reactive-mask` says that the picture's alpha isn't a reliable measure of how see-through something is. That's right too: subtractive and multiplying materials aren't recognized here either. `temporal-coverage-history` and `rank-one-history-gamut` weren't tried.

## Next, if it's worth it

- Motion for sparks, water and other see-through things.
- At edges with little difference in depth, floor lines next to a thin bar follow the bar and wobble. Reading the memory twice there would cure it.
- Compare with FSR 4 on the PC.
