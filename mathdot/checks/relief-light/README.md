# Shadows inside relief, from afar

`mathdot_relief_light()` in the shader piece `deep_relief` drew false shadows, in wide bands, on ground seen from a game's camera. They are gone. Close up, the shadows stay as they were.

![Before and after, from the game's camera and close up](relief-light.jpg)

Cobbles 2 m wide (1024 pixels, 3 cm deep), camera 14 m away at 50 degrees, 40 degrees wide over 1080 pixels. "True" is the same view with eight times as many pixels each way (four close up), averaged.

| View | Sun's height | Lit, before | Lit, after | Lit, true |
| --- | --- | ---: | ---: | ---: |
| game camera | 12 degrees | 35.9 % | 69.9 % | 70.6 % |
| game camera | 25 degrees | 43.7 % | 84.2 % | 85.9 % |
| game camera | 45 degrees | 49.5 % | 94.0 % | 95.6 % |
| close up, 1.6 m | 12 degrees | 69.9 % | 69.9 % | 69.9 % |
| close up, 1.6 m | 25 degrees | 85.7 % | 85.7 % | 85.7 % |

Close up, 0.01 % of the pixels changed.

## The cause

From afar, `mathdot_relief()` finds its point on a smaller mipmap, whose stones are flatter. The way to the light is then followed on the sharpest one. Where the sharp stones rise above the smooth ones, that way starts inside a stone, and everything counts as shaded. Each change of mipmap starts a new band.

## The repair

The way to the light now starts on the surface of the sharpest mipmap. That is four more texel reads per light. The function is called as before.

**Tried and dropped:** following the light on the view's mipmap. The bands go too, but small shadows vanish with the smoothed gaps: 89.7 % lit where 86.6 % is true, with the sun at 25 degrees, and 99.5 against 95.0 % at 45 degrees. It also needs a new argument. (Measured on a slightly different pattern of stones.) It reads fewer texels from afar, so it is the thing to try if the time on a graphics card is a problem.

**`heightmap_relief`** on `review/claude-cloud-relief` and the combined builds doesn't have this fault. It follows no way to the light inside the relief. Its shader, pasted into this scene without its `DEPTH` and triplanar parts, showed no bands from the game's camera.

## What it means for a game

- A shader file that was saved from the piece belongs to the game. Save it again to get the repair.
- Nothing in this repository calls `mathdot_relief_light()`, apart from this check.

## Cost

Whole frame with the software driver llvmpipe at 1080p, the picture filled with relief: 370 to 397 ms from the game's camera, 364 to 377 ms close up. **Not timed on a graphics card.** There, the difference from afar may be larger: a false shadow ended the search at once, and now it runs.

## Run it

```
python run.py path/to/engine
python run.py path/to/engine d3d12
python run.py path/to/engine d3d12 time
```

Needs numpy and pillow. The first two save pictures in `out/` and print the table. The last prints the graphics time without shadows, before and after, three times each. Still to confirm on a real card: that time, and that the bands are gone with Direct3D 12 too.

Made on 2026-12-31 with llvmpipe (Vulkan), on top of a3d52a8b.
