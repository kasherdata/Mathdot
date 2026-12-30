# Fire check

A courtyard made by script, seen from a game camera (17 m away, 45 degrees down), to compare the node `MathdotFire3D` with the usual way of making fire, smoke and spells: flat pictures that face the camera. Nothing in it comes from a game.

![Comparison](pictures/comparison.jpg)

"Flat cards" are Godot's own particles with a sheet of 64 flame pictures and a puff of smoke. The sheet was made with the node itself (`bake_cards.tscn`), so both sides start from equally good flames. Each picture shows the middle of a 1920x1080 screen, dot for dot.

What the pictures show:

- **Clearly better:** smoke has shape, a lit side, a dark side and a shadow. Flying fire leaves one trail instead of a string of pictures. Things stand inside the fire, not before or behind it. The light on the floor flickers with the same flames that are on the screen. People push the gas aside when they walk through (`fx=poison walk=1 set=share_gas:0`).
- **Walls and people stop it**, with `collision_mask`: the ring leaves the far side of a wall clear and parts around people, smoke gathers under a roof, sparks bounce off. ![Walls](pictures/walls.jpg)
- **Hot air shimmers**, with `heat_haze`. From 17 m that is a few pixels and only shows in motion. The pictures are from 9 m, with `heat_haze` at 1.5. ![Hot air](pictures/shimmer.jpg)
- **About equal:** small flames in a still picture. A good sheet of pictures is hard to beat at 60 pixels.

## Use

```
godot --path mathdot/checks/fire -- fx=explosion                       # just look
godot --path mathdot/checks/fire -- fx=ring look=cards                 # the same with flat cards
godot --path mathdot/checks/fire -- fx=ring block=wall set=collision_mask:1   # stopped by a wall
./shot.sh ENGINE 1280x720 -- fx=pillar at=0.5 out=/tmp/a.png           # a picture without a graphics card
```

All keys are at the top of `main.gd`. `recipes.gd` holds six more effects that only change properties of the node.

## Results, 2026-12-30

On a computer without a graphics card (Mesa's llvmpipe), so there are **no frame times yet**.

| Check | Result |
| --- | --- |
| The courtyard without the node, before (80acbce3) and after this module, night and day, 960x540 | 0 pixels differ |
| Smoke in a shut, turned room whose walls (4 cm) are thinner than a cell (6 cm), seen from outside, against the empty room, 640x480: plain shapes, triangles, convex bodies | 2, 40 and 25 pixels differ, each by 1 of 255. Without `collision_mask` 50,343 differ, by up to 71 |
| Jolt in its own thread, and Godot Physics | same effect, no errors |
| Vulkan's validation layer, an explosion, and a ring with walls and hot air | no message about the node |
| `stress.tscn`: three waves of 27 fires started, changed and freed, half of them with walls and hot air | the same texture memory after each wave |
| Mobile renderer, rendering in its own thread | same effect, no errors from the node |
| Compatibility renderer, `--headless` | draws nothing, no errors |

## For the PC

1. Build this branch as usual. New files only, nothing to merge by hand.
2. `python mathdot\checks\fire\measure.py PATH\TO\ENGINE.console.exe > results.md` measures 20 rows on Vulkan and Direct3D 12, about three minutes for each.
3. Take a picture on both drivers with `fx=explosion times=0.1,0.4,0.9 out=a.png` and `fx=smoke day=1 at=1 out=b.png`. They should look like the ones here, apart from the random shape.
4. The same with `fx=ring block=wall set=collision_mask:1,heat_haze:1 at=0.4 out=c.png`: no fire behind the wall.
5. Watch `fx=pillar`, `fx=fireball` and `fx=ring` live for a minute: does the light flicker too fast, does anything jump, is the shadow of the smoke grainy?

Direct3D 12 and Windows are untested. If a row costs too much, the first things to try are `cell_size` (half as fine is an eighth of the work), `pressure_rounds` and `max_steps`.

## Known gaps

- A lamp still shines through a wall that stops its fire, unless `light_shadows` is on.
- Walls cost their own gas: a fire with `collision_mask` can't share.
- Behind shimmering air, other see-through things such as water are missing.
- The shadow of smoke is made of fine dots in the shadow map. Thin smoke in sunlight can look a little grainy.
- Other see-through things are drawn wholly before or behind a box of gas, not inside it.
- Fog isn't added on top of the gas, so far away in thick fog it looks too clear.
- No burn marks on the ground.
- Blasts differ in size by chance. That looks natural, but a game that needs one exact size would want a switch for it.
