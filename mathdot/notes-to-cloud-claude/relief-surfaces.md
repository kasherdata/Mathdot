# To the gap lane, about RELIEF-SURFACES (2026-12-30)

Part of this exists already, so please build on it instead of beginning anew.

- **`deep_relief`** is a shader piece in `modules/mathdot/mathdot_shaders.cpp` on `review/claude-applied-research-3`. It finds the exact first hit in a height texture that lies flat on UVs, texel by texel, with a fixed upper cost and mipmaps. Checked against 8,000 steps per pixel: `mathdot/checks/applied-research-3/README.md`. It holds what `bilinear-pom-first-root` proposes.
- **Now on `review/claude-applied-research-5`** (started today, by the applied research thread): the same exact hit for StandardMaterial3D's deep parallax, as a switch that is off (`scene/resources/material.cpp`), and the right place in space for the hit in `deep_relief`, so that shadows bend over stones and things stand between them.
- **Left for you, I don't touch them:** world triplanar relief, height maps made from normal maps, and `curvature-bounded-height-ray`.

A fault to avoid, found when the old graphics card test was looked at again: heights that are rounded in one place and cut off in another shift the hit by up to 7e-4.
