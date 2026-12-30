# Final picture: metering, local exposure, glow, tone curve

Everything that happens between the lit scene and the screen, as one optional chain.
Off by default. The project setting is `rendering/mathdot/final_picture/look`:

| Look | For | What it does |
| --- | --- | --- |
| Off | | The picture is exactly as it was. |
| Film | Realistic games | Meters the scene, lifts dark areas and holds back bright ones, spreads light like a lens, bends highlights softly, light grading. |
| Painted | Toon shaded games | Colors come out exactly as painted. Only what is brighter than paint glows and turns white. |

`metering`, `local_exposure`, `glow` and `grading` next to it are strengths; 1 is what the
look was made with. They can be changed while a game runs, for example with
`ProjectSettings.set_setting("rendering/mathdot/final_picture/look", 1)`.

While a look is on, it takes the place of the Environment's tone mapper and glow and of the
camera's auto exposure. `tonemap_exposure`, brightness, contrast, saturation and color
correction still work. Forward+ only; not in XR.

## How it works

Seven compute shader modes in `shaders/effects/final_picture.glsl`, run by
`effects/final_picture.cpp`. The regular tone mapping pass still runs afterwards with its
linear curve, so FXAA, SMAA, debanding, adjustments and encoding are untouched.

1. **Grid.** The screen is cut into 34 rows of square tiles. Each tile gets a 32 step
   histogram of log brightness from 256 samples, at any resolution.
2. **Smooth.** The histograms are blurred into a bilateral grid, and into a coarse map of
   average brightness.
3. **Meter.** All histograms are added up, the middle of the screen counting more. The darkest
   10 % and the brightest 12.5 % are left out. The rest gives an average, and the exposure
   goes part of the way there: less upward than downward, so that a night stays a night.
4. **Glow.** Six halvings and back up, with fixed shares that add up to 1. No threshold in the
   film look: a part of all light is spread, none is added. A weight by brightness on the first
   step keeps single glittering pixels from flickering.
5. **Composite.** For each pixel, the large scale brightness around it comes from the grid,
   without crossing edges. That is pulled toward middle gray; detail keeps its contrast.
   Then glow, the curve and the grading.

The film curve is `scale * x^n / (x^n + k)` per channel, solved so that middle gray stays
where it is and 16 reaches white. Three separate channels push orange to yellow and blue to
cyan, so 60 % of the hue is taken back from the scene, in Oklab. Colors that don't fit the
screen lose strength instead of clipping.

## Where the ideas come from

Published work only. Unreal's source was not opened for this.

- Bilateral grid: Chen, Paris, Durand, "Real-time Edge-Aware Image Processing with the
  Bilateral Grid", SIGGRAPH 2007. Base and detail: Durand and Dorsey, "Fast Bilateral
  Filtering for the Display of High-Dynamic-Range Images", SIGGRAPH 2002.
- Mixing the grid with a plain blur against halos: Jasmin Patry, "Real-Time Samurai Cinema",
  SIGGRAPH 2021.
- Glow without a threshold, 13 tap halving, tent filter: Jorge Jimenez, "Next Generation Post
  Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014. Weight against sparkles:
  Brian Karis, "Tone Mapping", 2013.
- Curve per channel mixed with a hue preserving one: Uchimura and Suzuki on Gran Turismo 7,
  SIGGRAPH 2025. The code here is a different, simpler formula.
- The bend of the painted look: Khronos PBR Neutral tone mapper (Apache 2.0), without its
  offset. Oklab: Björn Ottosson, public domain.
- That Godot's auto exposure leaves out a part of the picture was found on paper by Grumbus
  (`review/auto-exposure-coverage-arithmetic`). `metering/` confirms it in the real engine.
  The study on protected glow (`review/authored-emission-protected-bloom`) is why the film
  look has no threshold.

## Try it

`./shot.sh ENGINE OUT.png scene=hall look=lit fp.look=1 frames=20`. The keys are explained at
the top of `project/main.gd`. The scenes are made by script, without assets.

## What was checked

Made on a computer without a graphics card (Mesa's software Vulkan), so there are no frame
times here.

- **Off is off.** With the look on Off, pictures are identical to a build of 80acbce3 without
  this change, every pixel, in a realistic and a toon scene (AgX with glow, AgX with glow and
  auto exposure).
- **Painted keeps paint.** In the toon scene, 98.5 % of the painted pixels away from the glowing
  spells differ from the painted color by at most 2 of 255 steps; the median is 0. With AgX,
  99 % differ by more than that (median 16), with ACES all of them (median 28).
- **Dark halls.** In the shared test place (`checks/look-test`) and in the hall here, the shaded
  parts are readable and the windows keep their sky. With Godot's own best settings on the same
  light, either the room is black or the windows are white.
- **Sunny places** look about the same as a hand-set AgX exposure. The gain there is only that
  nobody has to set it by hand.
- **Night street:** clearly brighter and more readable. Whether that is wanted is taste; set
  `metering` or `tonemap_exposure` lower for a darker night.
- **Godot's auto exposure misses the right and bottom edge.** `metering/` shows a gray picture
  with one bright strip per edge. At 1920x1080 a strip on the left makes the picture four times
  darker, the same strip on the right does nothing. At 1280x720 the bottom is missed as well.
  The film look meters the whole picture. Godot's own code was left as it is.
- Switching looks, window sizes, 3D scaling, FXAA, SMAA, FSR 2 and see-through viewports while
  running gives no errors, and going back to Off gives the first picture again
  (`scene=toon switch=1`).

## Known limits

- Lifted shadows also show flaws of the bounced light underneath: SDFGI's color stains on walls
  become visible.
- One look for the whole project. For different looks per level the settings have to move into
  the Environment.
- Not tried in Direct3D 12, on a real graphics card, or in HDR output.
- No depth of field work in this version.
- The painted look has no metering and no local exposure, on purpose.

## To measure on the PC

Debugger > Visual Profiler shows a line "Mathdot Final Picture" (GPU). Compare Off and Film at
the game's real resolution in one bright and one dark place, on Vulkan and on Direct3D 12. With
Off, look at "Glow", "Auto exposure" and "Tonemap" together, because the look replaces them.

