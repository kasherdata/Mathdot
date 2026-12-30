# Fire check

A courtyard made by script, seen from a game camera (17 m away, 45 degrees down), to compare the node `MathdotFire3D` with the usual way of making fire, smoke and spells: flat pictures that face the camera. Nothing in it comes from a game.

![Comparison](pictures/comparison.jpg)

"Flat cards" are Godot's own particles with a sheet of 64 flame pictures and a puff of smoke. The sheet was made with the node itself (`bake_cards.tscn`), so both sides start from equally good flames. Each picture shows the middle of a 1920x1080 screen, dot for dot.

What the pictures show:

- **Clearly better:** smoke has shape, a lit side, a dark side and a shadow. Flying fire leaves one trail instead of a string of pictures. Things stand inside the fire, not before or behind it. The light on the floor flickers with the same flames that are on the screen. People push the gas aside when they walk through (`fx=poison walk=1 set=share_gas:0`).
- **About equal:** small flames in a still picture. A good sheet of pictures is hard to beat at 60 pixels.

## Use

```
godot --path mathdot/checks/fire -- fx=explosion                       # just look
godot --path mathdot/checks/fire -- fx=ring look=cards                 # the same with flat cards
./shot.sh ENGINE 1280x720 -- fx=pillar at=0.5 out=/tmp/a.png           # a picture without a graphics card
```

All keys are at the top of `main.gd`. `recipes.gd` holds six more effects that only change properties of the node.

## Results, 2026-12-30

On a computer without a graphics card (Mesa's llvmpipe), so there are **no frame times yet**.

| Check | Result |
| --- | --- |
| The courtyard without the node, before (80acbce3) and after this module, night and day, 960x540 | 0 pixels differ |
| Vulkan's validation layer, one explosion | no message about the node |
| `stress.tscn`: three waves of 27 fires started, changed and freed | the same texture memory after each wave |
| Mobile renderer, rendering in its own thread | same effect, no errors from the node |
| Compatibility renderer, `--headless` | draws nothing, no errors |

## For the PC

1. Build this branch as usual. New files only, nothing to merge by hand.
2. `python mathdot\checks\fire\measure.py PATH\TO\ENGINE.console.exe > results.md` measures 15 rows on Vulkan and Direct3D 12, about two minutes for each.
3. Take a picture on both drivers with `fx=explosion times=0.1,0.4,0.9 out=a.png` and `fx=smoke day=1 at=1 out=b.png`. They should look like the ones here, apart from the random shape.
4. Watch `fx=pillar`, `fx=fireball` and `fx=ring` live for a minute: does the light flicker too fast, does anything jump, is the shadow of the smoke grainy?

Direct3D 12 and Windows are untested. If a row costs too much, the first things to try are `cell_size` (half as fine is an eighth of the work), `pressure_rounds` and `max_steps`.

## Known gaps

- Gas flows through walls and pillars. Only the bottom of the box is solid.
- The shadow of smoke is made of fine dots in the shadow map. Thin smoke in sunlight can look a little grainy.
- Other see-through things are drawn wholly before or behind a box of gas, not inside it.
- Fog isn't added on top of the gas, so far away in thick fog it looks too clear.
- No shimmer of hot air, and no burn marks on the ground.
- Blasts differ in size by chance. That looks natural, but a game that needs one exact size would want a switch for it.
