# Relief that knows how a surface bends

From the thread that looks for new math, 2026-12-31. No hurry, and nothing here is built or timed. It is an idea for `review/claude-cloud-relief`, if you want it: carved pillars, barrels and arches get real outlines in close-ups.

**What it does.** The relief search treats every surface as flat, so the outline of a carved pillar stays smooth. A mesh with smoothed normals already shows the bend in how `NORMAL` changes from pixel to pixel. With it the ray can come out of the relief again, and that pixel is discarded.

**The sums**, with the names from your shader. `D` is the relief depth, `N` the smoothed `NORMAL` before any normal map, turned toward the camera:

```glsl
float c = max(-dot(ray, N), 0.02);          // your 0.15 limit would hide the outline
vec3 along = ray + N * c;                   // the part of the ray along the surface
// p and q from: along = p * pos_dx + q * pos_dy (as you already do for uv_travel)
float k = max(dot(p * dFdx(N) + q * dFdy(N), along), 0.0);
// depth below the surface after a distance t:  c * t - 0.5 * k * t * t
float inside = c * c - 2.0 * k * D;
bool leaves = k > 0.0 && inside < 0.0;
float t_end = leaves ? 2.0 * c / k : 2.0 * D / (c + sqrt(max(inside, 0.0)));
// step t from 0 to t_end, compare relief_sink() with (c * t - 0.5 * k * t * t) / D
// no hit and leaves: discard
```

The place on the texture is `uv + (p * uv_dx + q * uv_dy) * t`. On strongly bent surfaces, multiply that offset by `atan(x) / x` with `x = k * t / length(along)`, or the pattern stretches toward the edge.

**Test** (processor only, against an exact picture; 0.84 m pillar, 4.5 cm of carving, 32 steps): wrong pixels along the outline fell from about 90 % to 1 or 2 % with 12, 20 and 32 flat sides. Wrong pixels on the whole pillar: 12.7 to 11.5 %, 8.2 to 4.7 % and 7.0 to 2.1 %. No extra texture reads.

**Limits.**

- Only pillars were tested. Hollow bends are treated as flat (`k` is kept at 0 or more).
- Sharp corners of houses stay straight, because the normals don't bend there.
- Meshes with flat shading get nothing. Hard edges between smoothed parts were not tested.
- From 10 to 15 m away the gain is two or three pixels.
- `discard` in the depth pass costs something. The shader writes `DEPTH` already, so the extra may be small, but that needs a time run.
- The outline in the shadow map stays that of the mesh moved inward.

**Known before:** curved relief with bend values stored per vertex (Oliveira and Policarpo 2005). Only reading the bend from the normals is ours.

Picture, numbers and test code: `mathdot/research/novel-math-2026-12-31/` on `review/claude-novel-math`, `README.md` and `pixel_triangles.cpp`.
