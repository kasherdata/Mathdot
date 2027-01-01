# Beams and shadows in fog, smoke and gas

One switch lets lamps and spells cast beams and shadows through what floats in the air. It's off by default.

![Before, now, path traced](pictures/before-now-traced.jpg)

## Use

- Turn on `Rendering > Mathdot > Smoke Light > Enabled` (Forward+ only).
- A lamp needs a shadow map for this, or turn on `Lamp Shadows`, which covers all of them.
- Flat smoke pictures cast a shadow if `Transparency > Shadow By Alpha` is on in their material. In a shader: `render_mode shadow_by_alpha`.

## What worked before, and what didn't

| In the air | Before | Now |
| --- | --- | --- |
| Volumetric fog, lamp with a shadow map or `Lamp Shadows` | Beams and shadows | The same, and the fog dims the lamp on its way |
| Clouds of fog (`FogVolume`) | Lit right through | A dark side, and a shadow in the air behind them |
| Gas (`MathdotFire3D`) | Each pixel lit or dark as a whole: hard cut-outs, no beams. Its shadow stood still while the gas moved, and was made of visible dots. No fog in front of it | Beams inside the smoke, a smooth shadow that moves along, fog in front |
| Flat smoke and glass, `Lamp Shadows` without a full map | No shadows at all | Shadows from the lamp's small map |
| Flat smoke as the thing that casts | No shadow | As dense as the smoke, if the material asks for it |
| A spell that flies through fog | Its glow lags about 20 frames behind | In the right place |

**A repair that is always on:** with `Lamp Shadows` or the node's `light_shadows`, the smoke of a `MathdotFire3D` held back the node's own light. Explosions and fireballs lit nothing around them. Now they light the room, and people cast shadows in it. This is the only thing that changes with the switch off.

## How close it is

Difference from a path traced picture of the same room (Blender's Cycles, `cyc.py`), on average on a scale from 0 to 255, and the share of pixels that are off by more than 20:

| Scene | Before | Now |
| --- | --- | --- |
| Lamp in fog | 12.4, 21.0 % | 7.5, 3.9 % |
| Lamp, fog and two thick clouds | 21.9, 73.5 % | 11.8, 21.3 % |
| Flying spell, fog and two thick clouds | 14.0, 36.5 % | 8.5, 11.3 % |
| Lamp and smoke | 7.4, 14.9 % | 6.0, 11.0 % |

For the smoke, the gas itself is written out and traced, so both show the same cloud.

- **Off:** 7 pictures (fog, clouds, flat smoke, a spell, three of `lamp-shadows`) are the same as `review/claude-cloud-together-5`, pixel for pixel. The gas differs a little from run to run with any engine, so it can't be compared like that.
- **Standing still**, a pixel varies by 0.21 of 255 in fog (0.23 before).
- **Mobile and Compatibility** draw as before.
- Vulkan's validation is quiet.

## What it costs

Not measured on a graphics card. On a processor, which is no guide for one: about 15 % more for a picture full of fog, and about a third more for one full of smoke.

- Fog: `fog_steps` reads (6) of one small 3D texture for each lamp in each cell of fog.
- Gas: eight shadow reads for each lamp instead of 4 to 16, only where gas is on the screen.
- A lamp near gas draws its shadow map again in each frame. Before, it didn't, which is why the shadow stood still.
- A lamp with smoke in its map is read 16 times for each pixel that it lights.

## Limits

- Clouds of fog cast a shadow into the air but none on the floor or on walls. Gas and flat smoke do.
- Fog is worked out in coarse cells, so its beams stay soft, and small clouds come out darker on the lit side than traced ones.
- Only the fog in the picture is known. Outside of it, the fog counts as evenly thick.
- Sunlight makes beams in gas too, but the sun isn't dimmed by clouds of fog, and its smoke shadows are still dots.
- No area lights.
- Gas has a fine grain without temporal anti-aliasing.

## For PC Claude: time it

Only after the owner said yes.

1. Check out `review/claude-cloud-fog-smoke-beams` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run from the root of the worktree. It takes about 4 minutes for both drivers:

   ```
   python mathdot\checks\fog-smoke-beams\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/fog-smoke-beams/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 2, 5, 7, 9 and B cost over the rows before them? Do the pictures look the same on both drivers? Does anything flicker when you watch `spell=1` and `air=gas`?

## Files

`shot.sh` takes one picture on Linux without a graphics card, `cyc.py` traces the same room. The first lines of `project/main.gd` list what can be changed.
