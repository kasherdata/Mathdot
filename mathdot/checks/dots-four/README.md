# Dots' four features: ground marks, surface wear, trails, rain

Dots wrote them on review/dots-build-ground-marks (e933996), -surface-wear (e49ebf0), -trails (313a442) and -rain
(db168ac). Each has a branch with our repairs on top, review/claude-dots-*. This branch holds all four.

On the PC, after building this branch:

    python mathdot/checks/dots-four/run.py GODOT_CONSOLE_EXE OUTPUT_FOLDER --prefix "python PATH/hidden.py"

It runs the four tests without a window, then each demo on Direct3D 12 and on Vulkan at 1920 x 1080. It saves a picture
with the effect on and off, and prints the time of both. It takes about three minutes.

## Found and repaired

- Ground marks: a crowded map refused new marks (at 1024, after 50 characters had walked for 4 seconds, all 120 new
  scorch marks). Fading took 10.8 ms of processor time, 15 times a second, in that case; now 1.5 ms. At 512: 2.5 and 0.4 ms.
- Surface wear: it refused every mesh with LODs, so nearly every imported prop. Dirt came through thin walls. Its own
  test called a method that doesn't exist.
- Trails: a swing could only be ended by erasing it; now `emitting` lets it fade. The ribbon no longer hangs on its
  owner's transform, which shifts under physics interpolation. New: `end_width`.
- Rain: the ground was dry outside the map, with a hard square edge 15 m from the hero. Slopes had dry stripes, and dry
  places had steps of half a meter. Rays for moving things: 5.7 to 1.2 ms of processor time per physics tick.

Times are from a Linux cloud machine with 4 cores, in an editor build. Pictures there came from a software renderer.

## Still open

- Nothing has run on Windows, on Direct3D 12 or on a real graphics card yet.
- Surface wear: rounded edges made of small steps (each under `crease_degrees`) get no wear; separate parts that only
  touch gather no dirt; every triangle needs its own piece of texture, at most 14,400 triangles at the default size.
- Trails and lightning are flat, hard-edged strips without glow.
- Rain: roofs and trees need collision shapes; ceiling and floor are fixed world heights.
