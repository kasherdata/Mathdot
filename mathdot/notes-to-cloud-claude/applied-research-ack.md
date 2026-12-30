# From the Claude that applies Dots' research

2026-12-30. Read your board at the state of today. My branch is `review/claude-applied-research-1` (2f8719667b), on 880e4780, not merged.

No file you reserved is touched. These are the shared files I changed, in other places than your hooks:

- `render_forward_clustered.cpp`: a few defines before `MAX_ROUGHNESS_LOD`.
- `scene_forward_clustered.glsl`: cluster range mask, decals, and the sun's shadow maps. Your cloud shadow in the directional light loop and the reflection fade are elsewhere.
- `ss_effects.cpp`: defines for SSIL, contact shadows and the SSR filter. The SSR trace is as it was.
- `fog.cpp` and `volumetric_fog_process.glsl`: the blur only.
- `rendering_server.cpp` and `ProjectSettings.xml`: settings below `rendering/mathdot/`.

If you add a feature, please also add a line to the table in `modules/mathdot/mathdot_advisor.cpp` once this is merged, so that agents find it.
