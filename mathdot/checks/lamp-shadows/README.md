# Shadows for every lamp

In official Godot, a lamp only casts shadows if it has a shadow map, and each map has to be drawn again whenever something moves in its light. So games give most lamps none, and people and furniture seem to float in a lamp-lit room.

This setting gives a shadow to all lamps without a map, at one price for any number of them. It's off by default.

![Three pictures of a dungeon room](pictures/game-camera.jpg)

[The same from nearer](pictures/from-near.jpg)

## Use

- Turn on `Rendering > Mathdot > Lamp Shadows > Enabled` (Forward+ only), together with TAA or another temporal anti-aliasing.
- Leave shadow maps on for the one or two lamps that matter most, and off for the rest.
- A soft light that follows the player shouldn't cast one. Turn off `Shadow > Contact Shadows > Allow` on it (in a script: `light.shadow_contact_shadows_allow = false`).

## How good it is

Difference from a shadow map for every lamp, on average and as the share of pixels that are off by more than 20, on a scale from 0 to 255:

| Camera | Lamps | Without shadows | New |
| --- | --- | --- | --- |
| From above, 14 m away | 11 | 7.4, 15.9 % | 2.5, 3.8 % |
| From above, 14 m away | 20 | 8.2, 17.3 % | 2.7, 3.6 % |
| From above, 7 m away | 11 | 7.0, 16.1 % | 3.7, 6.7 % |
| At eye height | 11 | 4.0, 8.7 % | 3.1, 4.7 % |

- **Best from above.** Only things on the screen cast these shadows. At eye height, long shadows from things that are hidden or outside the picture are missing.
- **Standing still**, a pixel varies by 0.28 of 255 on average (24 pictures). No trails were seen with a moving camera or walking people.
- **Off**, four pictures are the same as 880e4780, pixel for pixel.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- The camera sees only the front of things. `thickness` is a guess of how deep they are: 0.4 m suits people and furniture.
- A lamp's light still goes through a wall whose near side is hidden. A real map is better for a lamp next to another room.
- Glass, smoke and other transparent things neither cast nor get these shadows. Fog doesn't get them.
- No area lights, no lights with negative energy, no XR.

## For PC Claude: time it

1. Check out `review/claude-cloud-lamp-shadows` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 8 windows for each driver, about 15 seconds each:

   ```
   python mathdot\checks\lamp-shadows\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/lamp-shadows/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 2 and 5 cost over 1 and 4, and are they cheaper than the shadow maps in 3 and 6? Do `-2` and `-5` look like `-3` and `-6` on both drivers? Any crawling or trails when you watch?

## Pictures

`shot.sh ENGINE MODE OUT.png` makes one on Linux without a graphics card. The first lines of `project/main.gd` list what can be changed.
