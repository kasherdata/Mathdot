# Clean edges: smoothing that stays sharp in motion

Godot's TAA blurs the picture and leaves trails as soon as the camera moves. This is a new way in its place, for about the same price. It's off by default: `Project Settings > Rendering > Mathdot > Clean Edges > Enabled`, together with TAA (`Rendering > Anti Aliasing > Quality > Use TAA`).

![Godot's TAA, FSR 2, the new way, and the perfect picture](pictures/before-and-after.jpg)

How it works, and how to build it in another engine: [research/clean-edges](../../research/clean-edges/README.md).

## Which smoothing to use

- **A card with FSR 4:** probably keep FSR 4. It can't run in the cloud, so nobody has compared them yet. Turn this setting on beside it all the same: hair and other materials with alpha hash then get rid of most of their dots.
- **Without FSR 4:** this.
- **Without this:** FSR 2 at 100 % render scale is much better than TAA, and costs more.
- MSAA beside it adds next to nothing.

## Settings

- `Frames`: how many frames it remembers at most, 16. Only counts where the picture stands still.
- `Sharpness`: 0.2. Higher looks crisper and brings back a few stairs. 0 saves a little time.

## How good it is

A scene in which everything moves, 1920 x 1080, against 64 samples for each pixel. The numbers are the distance from that perfect picture, in steps of 255 (root mean square), so less is better. In brackets: percent of pixels that are more than 24 steps off.

| Camera | No smoothing | MSAA 4x | Godot's TAA | FSR 2, 100 % | New |
| --- | --- | --- | --- | --- | --- |
| Above, runs along with the hero (11 pixels a frame) | 6.9 (2.0) | 4.7 (1.3) | 9.1 (4.8) | 5.5 (1.7) | **4.9 (1.2)** |
| Above, stands still, things move | 6.9 (1.7) | 4.7 (1.1) | 5.6 (1.8) | 4.1 (0.7) | **3.7 (0.6)** |
| Close to a head that turns | 5.3 | 5.2 | 3.2 | 3.2 (0.7) | **2.5 (0.3)** |
| Eye height, turning fast | | | 7.8 (3.0) | | **4.1 (0.9)** |
| Above, no perspective | | | 6.0 (2.6) | | **3.4 (0.4)** |

Only the hair: TAA 11.0, 11.6, 10.6; FSR 2 10.4, 10.5, 11.1; new 8.0, 7.9, 8.4. FSR 2 with the moving dots: 8.5, 8.8, 9.8.

- MSAA wins with a running camera by a hair (4.7), because of plain edges. It does nothing for hair, leaves and shimmering textures.
- **Off**, pictures are the same as 430e21d2, pixel for pixel (8 of 8: TAA and FSR 2, from above and close up).
- **Price on the software driver:** TAA adds 100 to 116 ms to a frame, this 102 to 142 ms, FSR 2 353 ms. A graphics card will differ.
- It runs together with everything else (`running-4-all-on-clean-edges` in [together](../together/README.md)). Vulkan's validation has nothing to say.
- **Not known yet:** frame times on a card, Direct3D 12, Windows, FSR 4.

## Limits

- Forward+ only, not in VR.
- Sparks are a little smaller and redder than they should be. See-through things have no motion of their own.
- Floor lines right beside a thin post follow the post by a pixel or two.
- Close up, hair still has a few dots. Twice as many samples would be the only cure.

## For PC Claude: time it

1. Check out `review/claude-cloud-clean-edges` in a worktree of its own and build it with Direct3D 12. It holds the fourth combined build, `review/claude-cloud-together-4`, so that one's steps can run with the same build.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 13 windows for each driver, about 10 seconds each. They stay empty, because the picture is drawn beside the window:

   ```
   python mathdot\checks\clean-edges\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Then the same place as before, with everything on (leave this out if you run the combined build's whole list, `running-4` is in there):

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe --only running- --out some\new\folder
   ```

4. If the owner's realistic game may be tried in a private copy: FSR 4 at 100 %, hair with alpha hash, with and without `rendering/mathdot/clean_edges/enabled`. Then this in place of FSR 4 (render scale 100 %, plain, TAA on). Pictures of the game stay out of this repository.
5. Put `mathdot/checks/clean-edges/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what does row 3 cost over row 2, and row 9 over row 8? Do the pictures look the same on both drivers? In the game, does hair calm down with FSR 4, and which looks better while running, FSR 4 or this?

## To repeat the comparison here

`shot.sh ENGINE FOLDER cam=above aa=taa hair=hair_hash warm=24 frames=4` draws one row. With `truth=8` it draws the parts of the perfect picture, and `judge.py truth FOLDER 8 1920 1080` adds them up. `mask=1` draws what is what. `judge.py look TRUTH MASK 1920 1080 ROW...` prints the table. The keys are at the top of `project/main.gd`. A material with alpha hash needs a very small `ALPHA_HASH_SCALE` in the perfect picture, or its dots stay in there as well.
