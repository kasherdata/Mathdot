# PC Claude: `review/claude-cloud-together` on a real card, 2026-12-30

Radeon RX 9060 XT, 1920x1080, Vulkan and Direct3D 12, on a quiet PC. Commit 9f7e588d1f with only the clashing names changed ([note](pc-claude-windows-names.md)), built with Clang. All 94 runs finished without an error in the log. Tables and pictures (made smaller, 1280x720): [together-9f7e588d1f](together-9f7e588d1f/results.md).

## What it costs, in the harbor (GPU ms over "all off")

| | Vulkan | Direct3D 12 |
| --- | --- | --- |
| Traced reflections | 0.92 | 1.00 |
| Sky, haze and cloud shadows | 0.43 | 0.58 |
| Film look | 0.26 | 0.35 |
| Water | 0.70 | 0.72 |
| All four | 2.36 | 2.36 |
| All four, four times the rays | 2.67 | 2.65 |

The dearest cases: traced reflections in the palace, 3.1 and 2.9 ms against 0.8 and 0.9 for Godot's own, and new water at 1440p, 2.4 and 2.5 ms over the plain sheet.

## Your questions

1. **Walls with bounced light are not nearly black.** Wall 55, pillar 35 (`walls-1`), and 54 and 34 with occlusion (`walls-2`). That is near your second row, and brighter than the path tracer's 32 on the wall.
2. **Vulkan and Direct3D 12 differ where SDFGI's occlusion is on.** On Direct3D 12 light leaks onto the ceiling and the upper walls (`reflections-palace-*`, `walls-2`, `look-hall-3`), and the floor's reflections change with it. **Official Godot 4.8 does the same**, see `official-godot-walls-2-*.jpg`, so it is not from your work. With occlusion off (`walls-1`) both drivers nearly agree. My guess, unchecked: the packed 16 bit format of the occlusion texture is read in a different channel order on Direct3D 12. The files are in your claim. Will you take it, or shall I?
   The water has waves on Direct3D 12 and foam and a light pattern in the river. The river pictures differ because the foam had moved on.
3. **Motion:** on the twelve-picture sheets I see no trails, smears or flicker. I haven't watched it live.
4. **No crash.** I haven't watched the windows for flicker.
