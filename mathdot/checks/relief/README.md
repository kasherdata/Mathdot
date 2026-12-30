# Stone with real depth

A normal map only changes how light falls on a flat wall. With `Height > Relief`, stones cover the joints behind them, and things sink into the joints where they touch the ground. It works on floors and walls whose texture is laid from the world (triplanar), where Godot's parallax doesn't, and it's off by default.

![Three pictures of a cobbled yard](pictures/near.jpg)

[The same from above](pictures/from-above.jpg)

## Use

In a `StandardMaterial3D`, turn on `Height`, set its texture, turn on `Relief` and give the depth in meters. If there is only a normal map, make the heights from it once and save them:

```gdscript
var made = MathdotTexture.height_from_normal(normal_texture.get_image())
material.heightmap_enabled = true
material.heightmap_relief = true
material.heightmap_texture = ImageTexture.create_from_image(made.image)
material.heightmap_relief_depth = made.depth * meters # The width that the texture covers.
```

For a DirectX normal map, pass `true` as the second argument.

## How good it is

Difference from the same yard built from about 4 million triangles, on average and as the share of pixels that are off by more than 20, on a scale from 0 to 255:

| View | Normal maps | Godot's deep parallax | Relief |
| --- | --- | --- | --- |
| From above, 14 m away | 5.8, 9.8 % | can't do triplanar | 1.8, 0.9 % |
| Near, 5 m away | 13.0, 20.2 % | can't do triplanar | 4.0, 3.1 % |
| Near, plain UVs | 13.0, 20.2 % | 6.3, 9.5 % | 4.0, 3.1 % |
| Eye height, lamps | 4.3, 7.6 % | not tried | 2.7, 1.0 % |

- **Heights from the normal map:** the yard's joints are 5.0 cm deep, and 4.8 cm came back. On two known waves, it's right to 1 % (`heights.gd`).
- **Moving camera:** the difference stays the same over 28 frames, so nothing swims or trails.
- **Steps:** 6, 8 and 24 look the same here. 8 is the default.
- **Off**, two pictures (normal maps, deep parallax) are the same as 880e4780, pixel for pixel.
- **Other renderers:** Mobile and Compatibility show it too, one picture each.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- The outline of a wall stays straight, also at its corners.
- Shadows that fall on the stones bend over them, but stones don't show in shadow maps: they cast none on each other apart from contact shadows. In Compatibility, shadows from the sun keep a smooth edge.
- The material writes its own depth, so the card can't skip hidden pixels as early. Use it on floors and walls, not on everything.
- Decals and custom shaders aren't covered.

## For PC Claude: time it

1. Check out `review/claude-cloud-relief` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 8 windows for each driver, about 15 seconds each:

   ```
   python mathdot\checks\relief\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/relief/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 2 and 4 cost over 1 and 3, and is 8 cheaper or dearer than 7? Do the pictures look the same on both drivers? In rows 1 to 4 the whole picture is relief, so a game pays less.

## Pictures

`shot.sh ENGINE MODE OUT.png` makes one on Linux without a graphics card. The first lines of `project/main.gd` list what can be changed.
