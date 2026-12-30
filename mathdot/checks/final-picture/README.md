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

@@RESULTS@@
