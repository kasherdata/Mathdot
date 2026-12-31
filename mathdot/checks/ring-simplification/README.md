# Simplifying round shapes: three ways at the same triangle count

2026-12-30. Research only, no engine file changed. Pictures traced on the processor; nothing timed on a graphics card.

- **Dots' way** (`review/nested-curve-lod-geomorph`): keep every ring, drop every second or fourth sample along and around it. Needs the author's curves.
- **Godot today**: meshoptimizer as `ImporterMesh.generate_lods()` calls it (normals weighted 1, borders locked, halved step by step). It may only choose among the points that are there.
- **Points may move**: `meshopt_simplifyWithUpdate`, in our `thirdparty/meshoptimizer` but not used by Godot. It puts the remaining points where they fit best.

Difference from the full model (RMS of the tone-mapped picture, lower is better; mean of four views, close / middle / distant):

| Dots' ring ornament, from 304,256 | Dots' way | Godot today | Points may move |
| --- | --- | --- | --- |
| 76,064 | .0196 .0194 .0245 | .0191 .0214 .0268 | **.0122 .0131 .0137** |
| 38,032 | .0288 .0315 .0377 | .0311 .0368 .0420 | **.0205 .0231 .0266** |
| 19,016 | .0573 .0605 .0684 | .0512 .0567 .0624 | **.0336 .0381 .0417** |

Dots' way doesn't apply to other models (close / distant, borders locked in both):

| Model | Godot today | Points may move |
| --- | --- | --- |
| Scanned bunny, 3,674 to 918 | .0379 .0339 | .0320 .0304 |
| Scanned bunny, 3,674 to 228 | .0910 .0872 | .0790 .0759 |
| Teapot, 992 to 248 | .0747 .0717 | .0463 .0417 |
| Turned column, 30,720 to 7,680 | .0060 .0055 | .0033 .0026 |
| Turned column, 30,720 to 1,920 | .0181 .0173 | .0127 .0106 |

Limits: no texture coordinates, skin weights or colors were carried along; an importer would have to. Each level needs its own points, while Godot's levels share one set, so files and graphics memory grow. Few shapes, one lighting.

Run: build `meshopt.so` and `tracer.so` in Dots' folder, set `DOTS_CURVE_LOD` to it, build `w.cpp` with `simplifier.cpp` and `allocator.cpp` as `w.so` here, then `rings.py` and `ordinary.py` (npm packages `bunny` and `teapot` unpacked under `npm/`; the locked runs pass option 1 instead of 0 in `moved()`).
