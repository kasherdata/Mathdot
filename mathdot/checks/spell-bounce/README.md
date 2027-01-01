# Spell bounce: a fireball lights up its surroundings at once

The bounced light of a fast spell colors walls and ceiling in the same frame, and is gone in the frame after it goes out. Off by default.

![Today, new and path traced](pictures/today-new-and-path-traced.jpg)

How it works, and how to build it in another engine: [research/spell-bounce](../../research/spell-bounce/README.md).

## Use

1. `Project Settings > Rendering > Mathdot > Spell Bounce > Enabled`, then restart the editor.
2. Switch on SDFGI in the environment. Best with `Rendering > Global Illumination > Gi > Mathdot Detailed Bounce`.
3. On the light of the spell (omni or spot): `Bake Mode` = `Instant`. For the lamp inside a `MathdotFire3D`: `fire.get_light().light_bake_mode = Light3D.BAKE_INSTANT`. That one wasn't tried.

Lamps that stand still are better off with `Dynamic`, which costs nothing extra for each lamp.

- `Max Lights` (4): further ones work like `Dynamic`.
- `Rays` (384): for all of them together, at most 256 for one. More is calmer and slower.

## How good it is

A closed hall, 8 x 14 m, a fireball at 20 m/s, 480x270. Path traced with Blender's Cycles. "Strength" is the bounced light as a part of the true one (red, green, blue).

| Frames after the light goes on | 1 | 2 | 4 | 8 | 16 | 32 | 48 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Detailed bounced light, strength | 0.02 | 0.04 | 0.11 | 0.20 | 0.33 | 0.49 | 0.60 |
| Spell bounce, strength | 1.02 | 1.02 | 1.02 | 1.02 | 1.02 | 1.02 | 1.02 |

| | SDFGI, SSAO, SSIL | Detailed bounced light | Spell bounce |
| --- | --- | --- | --- |
| Distance from the true picture in flight, frame 3 / 13 / 19, of 255 | 20.9 / 12.1 / 7.6 | 21.3 / 11.8 / 7.3 | 2.2 / 1.5 / 1.5 |
| The same over the whole flight at 640x360, mean / worst | | 10.1 / 25.2 | 2.0 / 4.3 |
| Left in the frame after the fire went out, of 255 | | 12.1 | 0.07 |

- A flying fireball and one that hangs at the same place give the same picture, bit for bit.
- Other views, strength red green blue: side 1.02 1.09 1.07, from above 0.99 1.03 1.03, hall turned by 30 degrees 0.93 0.99 0.99, by 45 degrees 0.90 0.95 0.94. The dark room behind the door gets about two thirds of its light.
- With plain SDFGI in place of detailed bounced light it works too, 0.9 of the strength (measured on a version shortly before the last).
- At 3 m/s, brightness changes by 0.55 steps of 255 more than it should per frame on average (0.13 without bounced light), at the worst places by several. With a turning camera nothing crawls.
- **Off**, pictures without SDFGI are the same bit for bit. With SDFGI, two runs of the same build differ by 0.04 to 0.12 steps, and so do old and new build (0.03 to 0.15).
- Vulkan's validation has nothing new to say.
- **Price on the software driver**, 960x540: a frame with detailed bounced light takes 245 ms, one fireball adds 76. A graphics card will differ.
- **Not known yet:** time on a card, Direct3D 12, a Windows build, how it looks in a real game.

## Run it

`pip install bpy numpy pillow` is only needed for the path tracer.

```
python scene.py                                          # writes boxes.json, which both programs read
SET="global_illumination/gi/mathdot_detailed_bounce=1;mathdot/spell_bounce/enabled=true" \
  ./shot.sh path/to/mathdot out/new spell=1 cam=hall speed=20 shots=3,6,13
python truth.py out/true.npy hall 4 480 270              # the fireball after 4 m, frame 13
```

Pictures are raw 32 bit floats, linear. All keys are at the top of `main.gd`. `thin=0.04 cam=door stand=11` looks for leaks, `at=3.0,1.6,-3.97 cam=side` is a hit on a wall.

## For PC Claude, once the owner agrees

1. Build `review/claude-cloud-spell-bounce` in a worktree of its own, with Direct3D 12.
2. Time it with nothing else on the card: `python mathdot\checks\spell-bounce\measure.py --engine bin\godot.windows.editor.x86_64.console.exe`. It opens 28 windows for a few seconds each.
3. Run `main.gd` once per driver with `spell=1 stand=4 cam=hall shots=1` and compare the two pictures. They should be the same but for rounding.
4. Look at a real room in a copy of the game: a fireball along a wall, one that hits a wall, and four at once.
