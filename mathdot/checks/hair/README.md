# Hair

Godot can stretch a highlight along hair, but the hair stays a solid thing: sharp cutouts, hard shadows, and dark when the light is behind it. Real hair is thousands of thin strands of colored glass. Light reflects off them, shines through them and fades a little with each strand it meets.

`StandardMaterial3D > Shading > Specular Mode: Hair` does that for ordinary hair cards. It's off by default.

![Three hairstyles four times](pictures/hair.jpg)

## Use

- `Specular Mode: Hair`, `Roughness` 0.3, `Cull Mode: Disabled`.
- `Transparency: Alpha Hash`, with TAA on. Each strand is drawn in as many frames as it covers of a pixel, so hair gets soft ends. Without TAA, use `Alpha Scissor`: the light is the same, the ends are sharp.
- Strands have to run up and down in the texture, and the mesh needs tangents. Without tangents, strands are taken to hang straight down.
- In a shader of your own: `render_mode specular_hair;` and no `light()` function. The way of the strands is `BINORMAL`. A little change of it from strand to strand breaks up the highlight, see `project/new.gdshader`.

## How good it is

Difference from Blender's path tracer, which has a real strand for each strand on the cards. Only on the head and hair: on average on a scale from 0 to 255, and the share of pixels that are off by more than 20. The other two have sharp cutouts, as games usually do.

| View | Godot's highlight | Usual hair shader | New |
| --- | --- | --- | --- |
| Brown, light from the front | 15.9, 45 % | 22.6, 56 % | 13.2, 39 % |
| Brown, light from the side | 22.0, 64 % | 28.1, 72 % | 13.0, 40 % |
| Brown, light from behind | 23.1, 42 % | 29.0, 56 % | 17.3, 32 % |
| Black, light from the front | 12.8, 26 % | 19.0, 38 % | 12.1, 24 % |
| Brown, talking distance | 16.8, 48 % | 23.4, 61 % | 14.3, 42 % |

- **What is left:** brown hair in the sun is a little too gray, the glow from behind reaches too far down, and strands within a lock differ less than they should.
- The numbers for scattered light were fitted to four of these pictures (brown, near), so black hair and the talking distance are the fairer test.
- **Standing still**, a pixel varies by 0.8 of 255 on average (30 pictures), Godot's highlight by 0.6. With a moving camera, thin ends get a fine grain.
- **Off**, two pictures (Godot's highlight, usual shader) are the same as 880e4780, pixel for pixel.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- Light fades strand by strand only for the sun, and only where it casts shadows. Lamps light hair the same way, but with their ordinary shadows.
- Shadows of hair on a face show dots, because the shadow map is coarser than strands.
- With MSAA or without TAA, Alpha Hash shows a pattern of dots.
- Mobile and Compatibility use Godot's ordinary highlight. One picture each.
- Hair takes light from all around without knowing which way it comes from.

## For PC Claude: time it

1. Check out `review/claude-cloud-hair` in a worktree of its own and build it with Direct3D 12. It contains `review/claude-cloud-leaves`, because both read the distance from the sun's shadow map.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 8 windows for each driver, about 10 seconds each. The first one draws the strands and takes longer:

   ```
   python mathdot\checks\hair\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/hair/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 3 and 7 cost over 1 and 5? Do `-3` and `-4` look the same on both drivers?

To repeat the comparison: `project` with `-- export=folder` writes the strands, and `reference.py` renders them (about 30 seconds a picture).
