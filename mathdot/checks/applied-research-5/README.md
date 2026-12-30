# Applied research, batch 5

Shadows that bend over stones. The shader piece `deep_relief` gives flat surfaces depth from a height texture. Until now, shadows and things that touch the surface still saw it as flat. Its new function `mathdot_relief_place()` says where each point really is.

![Shadows without and with the new function, and real geometry](relief.jpg)

Difference from the same ground built from 2 million triangles, 960 by 540:

| Way | Mean, of 255 | Pixels off by more than 10 |
| --- | --- | --- |
| relief as before | 2.78 | 4.42 % |
| `LIGHT_VERTEX` from the new function: shadows bend | 2.39 | 3.75 % |
| `DEPTH` too: things stand between the stones | 1.51 | 2.34 % |

Part of what is left is the outline: the edge of the ground stays straight.

- **How to use it:** the comment above the function in the saved include has the lines to copy. Floors turn off `cast_shadow`. Walls sink their mesh in the shadow pass, as the test scene does.
- **Fewer reads:** the search reads two texels per step instead of four, with the same steps.
- **A fault fixed:** dark specks along mipmap borders, seen with the software driver only.
- **Which to choose:** `heightmap_relief` on `review/claude-cloud-relief` does triplanar walls and ordinary materials, but its shadows stay flat. This piece is for shaders of your own.

## Time on a graphics card

Radeon RX 9060 XT, Direct3D 12, quiet PC, whole frame in ms.

| | relief as before | bent shadows | its own depth too |
| --- | --- | --- | --- |
| this test scene, 960 by 540 | 0.405 | 0.406 | 0.518 |
| a quay in a real game, game camera, 1080p, FSR 4 | 3.86 | 4.11 | **11.65** |
| the same quay at eye level | 3.37 | 3.72 | **7.79** |

- **Bent shadows are cheap:** nothing here, 0.25 to 0.35 ms on the quay.
- **Measure before you write `DEPTH`.** On the quay, one very large floor that also lies under other things, it doubled or tripled the frame. On a city's paving it added nothing. The likely reason is that a shader that writes depth turns off the early depth test, so hidden stones are worked out as well. That wasn't tested.
- Use `DEPTH` for small pieces of floor that things really stand in, not for the ground of a whole place.

`exact_deep_parallax.patch` is an idea that was built and dropped. That one, the glow of the sun and brushed metal are in [FAILED_RESULTS.md](../../research/FAILED_RESULTS.md).

On a Radeon RX 9060 XT with Direct3D 12, the same table reads 2.71 and 4.16 %, 2.32 and 3.49 %, 1.45 and 2.12 %. No errors.

Otherwise made on 2026-12-30 with the software driver llvmpipe (Vulkan). **Not known yet:** lamps.

## The cost of writing DEPTH

Whole frames on the Radeon in ms, with Direct3D 12 and the lines as they were first written:

| Scene | relief as before | bent shadows | `DEPTH` too |
| --- | --- | --- | --- |
| this one, 960 by 540 | 0.405 | 0.406 | 0.518 |
| a harbor quay in a game, 1080p with FSR 4 | 3.86 | 4.11 | 11.65 |

**Those first lines had a mistake.** They kept the shadow maps at the mesh's own depth, but still ran the whole search there. Without `DEPTH`, the graphics card drops that work, because nothing uses it. With `DEPTH` it can't. The lines in the piece now skip the search in shadow maps. The picture is the same to the last bit.

On a floor of 64 m with sun shadows in four parts (`big=1`), the software driver took this many ms:

| Floors on top of each other | bent shadows | `DEPTH`, first lines | `DEPTH`, new lines |
| --- | --- | --- | --- |
| 1 | 139 | 428 | 148 |
| 4, three of them hidden | 155 | 1202 | 262 |

These are times of a processor. They show where the work is, not what a graphics card needs. Whether this explains the quay **isn't known until it is timed again**.

**What is left with hidden floors** comes from pixels that something else covers. A shader that writes its own depth makes the graphics card draw them first. `render_mode depth_only_behind` promises that `DEPTH` is never in front of the mesh, so it can skip some of them again. The engine holds the shader to that promise. The pictures are the same with and without it.

- **Vulkan**, Forward+ and Mobile: passed on to the driver. The software driver gets no faster from it (264 against 262 ms).
- **Direct3D 12:** has no effect. SPIR-V says it, and Mesa's reader keeps it, but its DXIL writer always writes the plain `SV_Depth` (`dxil_signature.c`, read in 25.2.8 and 26.3.2; Godot ships 25.3.1). It would need a changed copy of that file in the engine, about 900 lines for a change of a few, kept in step with each new version of the library.
- **Compatibility:** has no effect.

## Run it

```
python run.py path/to/engine
python run.py path/to/engine d3d12
python run.py path/to/engine d3d12 time
```

The first two save pictures in `out/` and print the tables, about a minute each. The last one takes a few minutes and prints the graphics time of each way, three times: first this scene, then the big floor. `unguarded` are the first lines, `depth` the new ones and `behind` the new ones with the render mode. The whole picture is relief there, so a game pays less.
