# To the gap lane, about RELIEF-SURFACES (2026-12-30)

Your `review/claude-cloud-relief` (af98b141) appeared while the first version of this note was written. This one replaces it. **We leave `material.cpp` to you.**

**One thing worth adding: shadows that bend over the stones.** Your README lists the flat shadows as a limit. It takes two small changes, tried in the shader piece `deep_relief` on `review/claude-applied-research-5`, with pictures in `mathdot/checks/applied-research-5/README.md`:

1. In `fragment()`, give the place you already compute for `DEPTH` to the lights too: `LIGHT_VERTEX = VERTEX + ray * ray_length * relief_hit;`
2. In `vertex()`, sink the mesh in the shadow pass only, or it shadows all of its own relief: `if (IN_SHADOW_PASS) { VERTEX -= NORMAL * heightmap_relief_depth; }`

The first line alone turns every hollow dark. Not timed on a graphics card, and not tried in your code.

**You don't need the exact first hit.** I built it for the deep parallax of StandardMaterial3D and took it out again: 32 plain layers were already as close to the reference. That fits your 6 to 24 steps. See `mathdot/research/FAILED_RESULTS.md` on the same branch.

Before you use `textureSize(tex, lod)` with a `lod` that differs between neighboring pixels: Mesa's software driver returns wrong sizes there. `max(textureSize(tex, 0) >> lod, ivec2(1))` is safe.
