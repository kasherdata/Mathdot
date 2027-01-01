# For agents that build a game with Mathdot

Many of Mathdot's features only help under certain conditions, or change how a game looks. They start switched off, so that a project keeps its look. Speedups that never lost in a measurement and keep the picture are on already. You decide which ones fit. This page says how.

## Find what fits

Run this in the game, once a level has built its lights and enemies:

```gdscript
for feature in MathdotAdvisor.scan(get_tree().root):
    if feature.fits:
        print(feature.name, " | ", feature.found, " | ", feature.effect, " | ", feature.cost)
```

`MathdotAdvisor.get_features()` lists everything it knows, with `fits_when`, `effect`, `cost`, `current` and `suggested`. That includes classes whose use can't be seen in a scene, such as `MathdotLootTable`. It is the list to trust; this page doesn't repeat it. The scan changes nothing.

## Switch it on

1. Set the project setting to its `suggested` value. Most are read when the game starts, so restart it.
2. If `changes_picture` is `true`, compare pictures of the same view, before and after.
3. Measure a busy scene of the real game, before and after, more than once: off, on, on, off. Look at the graphics time if the graphics card is the limit, at the processor time otherwise.
4. Keep it only if it helps there. A feature can fit and still not pay off.
5. Write down what you kept, where, and the numbers.

## Use a shader piece

Ground without repeats, sand between stones, puddles, deep brick walls, bumps on cliffs, grass in the wind, glowing leaves, velvet, soap bubbles, lively eyes: the engine carries tested shader code for these. Its first lines show how to use it.

```gdscript
ResourceSaver.save(MathdotShaders.get_include("random_tiling"), "res://shaders/random_tiling.gdshaderinc")
```

Then `#include` that file in a spatial shader. `MathdotShaders.get_pieces()` says what there is, when it fits and what it costs. The saved file belongs to the game.

A shader that writes `DEPTH` should put its costly work inside `if (!IN_SHADOW_PASS)`, or it runs in every shadow map too. If `DEPTH` never lies in front of the mesh, add `render_mode depth_only_behind`. It never changes the picture then, and saves time with Vulkan where other things hide much of the mesh (18 % in a test). It has no effect with Direct3D 12.

## Leaves, fences and trees

- **Cutouts far away:** import leaf, grass and fence textures with `mipmaps/preserve_alpha_test_coverage` on and the material's `alpha_scissor_threshold` as `mipmaps/alpha_test_threshold`. **This import option is the big step.** Without it they swell, thin out or vanish. `rendering/mathdot/match_filtered_cutout_area` adds only a little on top: with palm, ivy and hair textures of a real game, 97 to 104 % of the true area stayed visible, against 88 to 100 % with the import option alone. To use it, switch it on and import them again. Look at thin wire fences from afar, where it can be worse.
- **Trees near the camera:** if you know the branches, from a tree generator or a skeleton, `MathdotTreeSway` moves them. Its class reference has the code. To switch it off, don't call `advance()`. Use a plain wind shader for trees far away.

## Stained glass

`MathdotStainedGlass` lets the sun throw the picture of a window into a room. It fits halls, chapels and palaces with sun, and painted screens or patterned grilles too. **Use one node for a whole row of equal windows** (`columns`, `spacing`): it needs one light and one shadow map, however many windows there are.

1. Put the node in the middle of the row, +Z into the room, and set `size` and `height_above_floor`.
2. Turn off `cast_shadow` on the visible glass. Make that glass opaque and unshaded: see-through glass costs more and shows nothing more in a bright window.
3. With volumetric fog, turn on `rendering/mathdot/projectors_in_volumetric_fog`, or the haze stays white. It also colors the haze below any other spot light with a projector and a shadow.
4. With SDFGI, give the visible glass an emission texture. Then the room gets bounced light in the colors of the glass.

5. **Turn on `follow_daylight`**, or the room gets nothing from the window unless the sun shines straight in. Real glass always passes on some light from the sky. Set `wall_depth`, and give the node the `glass_material` so that the visible glass is as bright as its light. Also turn on `rendering/mathdot/correct_area_light_pictures`.
6. Clear skylights get a node of their own without a texture, pointing down, with `follow_daylight` on. White light from above washes out the colors on the floor, as it does in nature. Don't make the colored light stronger to win against it: raise the exposure, or make the skylight smaller.

The glass, the soft light, the picture on the floor and the haze then come from the same sun and sky. Never fake the direction of the sun for one window: people notice when two windows disagree. To light an `AreaLight3D` by hand as strongly as a surface of brightness L, set `area_normalize_energy` off, `area_attenuation` 2 and `light_energy` L / pi.

[checks/stained-glass](checks/stained-glass/README.md) and [checks/stained-glass-daylight](checks/stained-glass-daylight/README.md) have pictures, numbers and scenes to copy from.

## Clothes with living plants

Add `MathdotLivingClothing3D` under the worn `MeshInstance3D`. Leaves and flowers grow, wither, turn to the sun and sway, on plain clothes or with the leaves that are already modeled into them. With `bark` on, call `brace()` when an enemy starts a swing and `hit()` when it lands. The game drives it: set `wind` from its own wind, lower `sunlight` indoors, and set `gloom` from the character's state of mind to let the plants wither slowly. `vine_surfaces` turns the cloth underneath into woven vines. Use it for a few characters near the camera. What it costs and what isn't tested: [checks/living-clothing](checks/living-clothing/README.md).

## Bodies of flesh

Characters look like plastic in a close talk or cutscene because their skin follows the bones exactly. Put a `MathdotFlesh3D` under the `Skeleton3D`: arms, thighs, belly, chest and cheeks then wobble a little after sudden movements and give way where they are touched. Switch it on for the shot only (`active`), and use `cell_size = 0.05` for people in the background and `touch_cell_size = 0.0084` for a close view of a hand pressing into skin (flesh then rises between the fingers; it builds 2 seconds longer). The animation has to lay the hand on the skin, at most 1 cm deep. For bare arms, legs or backs in a close view, set `muscles = 1` too: muscles then bulge and get firm by what the body does and by `load_left` and `load_right`, and `set_muscle_tension()` overrides them. Set `body_fat` to how the character is built (0 lean and muscular, 0.5 average, 1 heavy; `body_fat_upper_arms` and others for one part), or arms of a warrior jiggle like those of a heavy person. Without it, the build is guessed from the model's shape. Not for a view from far above. [checks/soft-flesh](checks/soft-flesh/README.md) has settings and limits.

## A finished look for each level

`Environment.mathdot_look` replaces the tone curve, glow and auto exposure of a level: Film for realistic games, Painted for toon shaded ones. It is off by default. [looks/README.md](looks/README.md) has starting points for halls, caves, nights and dusk. Set the environment's own contrast and saturation back to 1 first, or colors get too strong. To let players choose, leave `mathdot_look` at 1 (Off) or set it to 2 (Film) from the game's graphics menu. In a real game it cost 3 to 6 % of the frame at 1080p and 3 to 4 % at 4K.

## Reduced spell effects in heavy combat

`rendering/mathdot/half_size_effects/mode` draws smoke, fire and spells at half size, with clean edges at everything solid. It can change while the game runs, so a graphics menu needs one line:

```gdscript
# 0: off, 1: only while effects cover much of the screen, 2: always
ProjectSettings.set_setting("rendering/mathdot/half_size_effects/mode", 1)
```

Save the player's choice in the game's own settings file, and set it before the first level loads. Then the shaders for it are ready in time. Keep `visibility_aabb` of particles close to them, because mode 1 judges by it. Lightning, runes and other sharp shapes look better with `mathdot_effect_resolution = EFFECT_RESOLUTION_FULL`. Smoke on meshes or from `CPUParticles3D` only takes part with `EFFECT_RESOLUTION_HALF`.

## Older repairs that the advisor doesn't list

These are merged, off by default and tested again on 2026-12-30 ([results](checks/earlier-tests/README.md)). They repair a picture or an import. None is a speedup, and their cost in a full game isn't known. Judge them by pictures of your own game.

| Setting | Try it when |
| --- | --- |
| `rendering/global_illumination/sdfgi/mathdot_linear_bg_color` | SDFGI is on and the background is a plain color, not a sky. Bounced light is too bright without it |
| `rendering/reflections/sky_reflections/mathdot_warped_dfg` | smooth surfaces reflect a sky or probe at a grazing angle, in Forward+ |
| `rendering/mathdot/rd_affine_tangent_frame` | a skinned mesh with a normal map has a mirrored bone (negative scale) |
| `Viewport.vrs_mode = VRS_ADAPTIVE` | materials are costly and much of the picture is plain, in Forward+. Making the rates costs about 0.13 ms at 1080p. In a real game it lost time at the default threshold and gained 5 to 8 % in a palace at 0.2, so measure, and look at the picture. Works on Direct3D 12 since 2026-12-30 |
| `metallic_f82_enabled` on a material | you know the metal's color at the edge. It isn't better for every metal |
| `GLTFDocument.mathdot_exact_skin_weight_packing` | you need exact skin weights. The difference was too small to see on game characters |

## Three kinds of conditions

| The condition is | Who checks it | Examples |
| --- | --- | --- |
| visible to the engine while it draws | the engine, once the setting is on | samples that add no light, lamps behind a surface |
| visible in the scene | `MathdotAdvisor.scan()`, then you | sun with a light size, more than 32 lamps |
| a choice of the game | you | long loot tables, many enemies that think at once |

## Add a feature

Give it a setting that is off, or a class. Add a line to the table in `modules/mathdot/mathdot_advisor.cpp`, and a condition in `scan()` if a scene can show it. Without that line, no agent will find it. Add a case to a check project that proves the shortcut runs, and an entry in [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md), or in [research/FAILED_RESULTS.md](research/FAILED_RESULTS.md) if it didn't work.
