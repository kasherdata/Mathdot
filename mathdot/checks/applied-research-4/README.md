# Applied research, batch 4

Two ideas from [Bosun's ledger](../../BOSUN_MATHLAB_LEDGER.md): cutouts that keep their visible area far away, and trees that sway by their own vibrations. Both do nothing until they are used. With the switch off, five scenes and the mipmaps of 18 random pictures are the same as with the untouched engine (`880e4780`).

## Leaves, grass and fences: `rendering/mathdot/match_filtered_cutout_area`

For textures imported with **Preserve Alpha Test Coverage**. Each mipmap's alpha is scaled until the same area passes the cutoff as in the full picture, measured the way the graphics card shows it: with the bilinear filter, in a texture that repeats, after rounding to 8 bits. Every mipmap is made from the plain average of the one before.

How far the visible area is off, in points of the whole area, for six pictures of 256 by 256 (grass, leaves, wire, twigs, holes, soft noise). The reference is worked out in `measure.py` and shares no code with the engine.

| Way | Mean, mipmaps of 128 to 8 texels | Mean, 4 to 1 texels | Overlap with the full shape at 32 texels |
| --- | --- | --- | --- |
| no coverage option | 5.92 | 21.7 | 0.591 |
| Preserve Alpha Test Coverage | 3.26 | 22.4 | 0.673 |
| the same with `correct_cutout_coverage` | 2.65 | 21.4 | 0.676 |
| the same with `match_filtered_cutout_area` | 1.69 | 20.9 | 0.676 |

- Nearly all of the 1.69 comes from three mipmaps that are one even color: wire at 8 texels, holes at 16 and 8. **No scale can fix those**, because all of such a mipmap shows or none of it. Everywhere else the error is 0.76 points or less, and mostly below 0.2. The old way is off by up to 8.3 there.
- After BC3 compression, the error at 128 to 8 texels is 2.18 points on average, against 5.99 without a coverage option.
- The shape gets no better, only the area.
- Making the mipmaps of a 2048 by 2048 picture takes 0.2 seconds, against 0.8 with the old way.

In a rendered picture, screens get smaller from 160 to 18 pixels. Visible area in percent of a picture without mipmaps, 64 times as fine, averaged over 16 small camera moves:

| | 160 px | 128 | 96 | 67 | 48 | 34 | 24 | 18 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| leaves, no option | 97 | 94 | 88 | 72 | 17 | 0 | 0 | 0 |
| leaves, Godot's option | 99 | 98 | 99 | 99 | 93 | 83 | 90 | 65 |
| leaves, new | 100 | 100 | 100 | 100 | 94 | 84 | 99 | 85 |
| grass, no option | 50 | 22 | 0 | 0 | 0 | 0 | 0 | 0 |
| grass, Godot's option | 105 | 111 | 91 | 61 | 63 | 18 | 123 | 180 |
| grass, new | 98 | 100 | 91 | 95 | 98 | 60 | 108 | 130 |
| wire, no option | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| wire, Godot's option | 104 | 103 | 92 | 121 | 132 | 120 | 84 | 0 |
| wire, new | 98 | 101 | 81 | 92 | 96 | **4** | 69 | 1 |

**A weak spot:** the wire at 34 pixels nearly vanishes, and Godot's option does better there. Each mipmap is right on its own, but the graphics card mixes two of them, and their bars, less than 3 texels apart, don't line up. Look at thin fences from that distance before you keep the switch. The gain over Godot's option is small for leaves and larger for grass.

## Trees: `MathdotTreeSway` and the shader piece `swaying_tree`

Works out the natural vibrations of a tree from its branches. The slowest ones are followed one by one, and all faster ones together as a single one.

Error of all branch ends in percent of their real motion, for Bosun's tree under two winds and 12 random trees with 20 to 38 branches, 12 seconds each. The reference integrates every angle of the same model at 1440 steps per second and shares no code with the engine.

| Vibrations | 3 | 4 | 6 | 12 (default) | 20 | all |
| --- | --- | --- | --- | --- | --- | --- |
| median | 25.4 | 11.4 | 5.1 | 0.28 | 0.03 | 0.02 |
| worst tree | 65.1 | 34.6 | 22.0 | 3.0 | 0.49 | 0.03 |
| median without the rest | 39.2 | 22.6 | 10.3 | 2.0 | 0.51 | 0.02 |
| worst without the rest | 79.8 | 53.5 | 24.2 | 8.1 | 2.3 | 0.03 |

- 40 branches take 8 ms to build once, then 4.1 microseconds per tree and frame on one core of the cloud machine, with the texture. The number of vibrations hardly matters: 3 take 3.8.
- The shader gives the same picture as the processor: 18 pixels differ, by 1 of 255.
- The model is a small-angle one, made for looks. It wasn't compared with a real tree.

Engine tests: `modules/mathdot/tests/test_mathdot_tree_sway.h` and `test_mathdot_fixes.h`. Ignoring the switch, leaving out the rest of the vibrations, or a wrong step each make a test fail.

## On a graphics card

2026-12-30, Radeon RX 9060 XT, Windows, Direct3D 12. `run.sh` passed; the sway differs from the processor's in 11 pixels, by 1 of 255.

**Trees.** 200 trees, whole frame on the graphics card, three runs each:

| | ms |
| --- | --- |
| at rest | 0.932, 0.924, 0.917 |
| swaying | 0.963, 0.955, 0.949 |

That is 0.03 ms for 200 trees. The processor needs 0.57 ms per frame for all 200. Coconut palms in a private copy of a real game sway without shader errors and without a measurable cost.

**Real textures.** Four cutout textures of a real game, uncompressed, on a plane that shrinks from 160 to 18 pixels, cutoff 0.3. Visible area in percent of a picture without mipmaps and many times as fine; lowest and highest of the eight sizes:

| | No option | Godot's option | New |
| --- | --- | --- | --- |
| palm frond | 125 to 151 | 94 to 100 | 100 to 103 |
| fan palm | 115 to 147 | 93 to 100 | 99 to 101 |
| ivy | 108 to 116 | 88 to 99 | 97 to 100 |
| hair card | 117 to 133 | 95 to 99 | 99 to 104 |

With the low cutoff of 0.3, leaves without an option get too large far away, not too thin. **Godot's option is the big step.** The new switch is more exact, but beside Godot's option the difference is hard to see. The game has no fence texture, so the wire's weak spot wasn't looked at with a real one.

Otherwise made with the software driver llvmpipe (Vulkan), 960 by 540. **Not known yet:** other compression than BC3. Vertices moved by a shader have no motion vectors, so TAA may smear them a little, as with every wind shader.

## Run it

```
sh run.sh path/to/engine              # about 5 minutes; needs numpy, scipy and pillow
sh run.sh path/to/engine d3d12 time   # 200 trees, without and with sway; a quiet PC
```

In a game, import a leaf and a fence texture again with the switch on, and compare them far away.
