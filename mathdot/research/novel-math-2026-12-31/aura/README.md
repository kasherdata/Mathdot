# Light and movement around the hero

**Read this first.** Asad's "aura of quality" meant something else: a zone around the hero in which the scene itself is drawn finer. That is in [../zone](../zone/README.md). This page took the word too literally and looks at light and effects on or near the hero.

Question from Asad, 2026-12-31: besides sharper shadows, what makes the hero and the target look better, moving along with them?

At a following camera's distance (about 14 m, 40 degree view, 1080p) a character is about 170 pixels tall. So only things that change large areas, or that move, are noticed. We drew eight ideas, off and on, in a small WebGL scene with public models. Nothing here ran in Mathdot, and nothing was timed. The order is one Claude's judgement by eye, not a test with players.

![Eight ideas, off and on](hero-aura.jpg)

| | Idea | Noticed? | What Mathdot or Godot has | What is missing | Likely cost |
| --- | --- | --- | --- | --- | --- |
| 1 | **A light the hero carries**, with shadows, in the dark | At once. Things near the hero are lit, and shadows sweep around as they walk | `OmniLight3D` with shadows; `shadow_caster_mask` limits who casts | Nothing in the engine. Light it only in the dark, and give it a source, such as a lantern | One lamp with shadows, drawn again every frame |
| 2 | **Spells that really light the scene** and cast shadows | At once, even at the edge of the eye | `OmniLight3D`. The fire on `review/claude-cloud-fire-magic` brings its own light | Nothing. Limit shadows to the one or two brightest spells | One more lamp for a short time |
| 3 | **The world reacts to the walk**: cape, dust, footprints, grass | In motion, yes. The cape most, then dust and prints; the grass least | `MathdotCloth3D` on `review/claude-cloud-cloth`; spring bones for straps and hair; `bending_grass`; particles; `Decal` | Two small pieces: footprints that place and fade themselves, and grass that knows where people stand | Small. Cloth runs on the processor |
| 4 | **Polished floors that mirror people** | On dark polished floors. In puddles seen from above hardly: water mirrors only about 3 to 4 % at that angle | Screen reflections; traced ones on `review/claude-cloud-reflections-3` | Nothing | Reflections are among the dearest effects |
| 5 | **Raised cobbles near the hero** | Side by side, yes. Alone, hardly | `deep_relief` | Nothing | Some reads per ground pixel |
| 6 | **Calmer picture toward the edges** | Slightly; too much looks like a filter | The film look has a vignette, around the middle of the screen | Following the target instead of the screen's middle, and less color as well as less light | Almost none |
| 7 | **Edge light on the hero** | By day no, even when strong. At night a little | A light with a cull mask that only hits the characters | Nothing | Almost none |
| 8 | **Wide soft darkening under people in shade** (as The Last of Us and Unreal do with capsules) | No. The darkening close to the feet does the work, and ambient occlusion already gives it | Ambient occlusion | Capsules | 0.3 ms on a card of 2012, says [Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/capsule-shadows-overview-in-unreal-engine) |

**Build first:** 1 and 2 with ordinary lamps, then 3. Drop 7 by day and drop 8.

None of this is new. Diablo IV has [plants that move aside, wakes in the water and characters that get wet](https://news.blizzard.com/en-us/article/23964183/iv).

**Where the pictures flatter an idea.** The scene for 1 is almost black without the light; in a level with torches the gain is smaller. In 3 the "off" side has a stiff cape, which few games would ship. The mirror in 4 is a perfect one.

**Run it:** as in [detail](../detail/README.md), with `Soldier.glb` under `dl/`. `stills.js` draws the pictures, `node walk.js on` and `off` the walk, `sheet.py` and `fin.py` put them together. Distances in the scripts are rounded.
