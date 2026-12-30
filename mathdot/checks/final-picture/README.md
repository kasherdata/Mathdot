# Final picture: metering, local exposure, glow, tone curve

Everything that happens between the lit scene and the screen, as one optional chain.
Off by default. It is set per level, in the group **Mathdot Look** of an Environment, or for
the whole project with `rendering/mathdot/final_picture/look`. See `mathdot/looks/README.md`
for what to set where.

| Look | For | What it does |
| --- | --- | --- |
| Off | | The picture is exactly as it was. |
| Film | Realistic games | Meters the scene, lifts dark areas and holds back bright ones, spreads light like a lens, bends highlights softly, light grading. |
| Painted | Toon shaded games | Colors come out exactly as painted. Only what is brighter than paint glows and turns white. |

`metering`, `local_exposure`, `glow` and `grading` next to it are strengths; 1 is what the
look was made with. An Environment has the same four, multiplied with the project's, and also
`contrast` and `warmth`. All of it can be changed while a game runs:

```gdscript
environment.mathdot_look = Environment.MATHDOT_LOOK_FILM
environment.mathdot_look_metering = 0.5 # A darker night.
```

When another Environment becomes active, the exposure is right in the first picture. Within
one it adapts over a second or two.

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

`levels=1` checks the looks set in an Environment, `switch=1` changing everything while running.

## What was checked

Made on a computer without a graphics card (Mesa's software Vulkan). Frame times are from the
owner's PC, below.

- **Off is off.** With no look set, pictures are identical to a build of 80acbce3 without this
  change, every pixel, in a night and a toon scene (AgX with glow; the toon one also with auto
  exposure). In a hall with SDFGI both builds differ from each other by up to 3 of 255 steps in
  some pixels, and so does either build from itself: SDFGI isn't the same in each run.
- **Per level** (`levels=1`): Film in an Environment gives the same picture as Film in the
  project settings; Off in an Environment wins over the project; the values are saved in the
  .tres file; after a change to another level's Environment and back, the exposure is right in
  the first picture (0.7 of 255 on average from the settled one).
- **Painted keeps paint.** In the toon scene, 98.5 % of the painted pixels away from the glowing
  spells differ from the painted color by at most 2 of 255 steps; the median is 0. With AgX,
  99 % differ by more than that (median 16), with ACES all of them (median 28).
- **Dark halls.** The shaded parts are readable and the windows keep their sky. With Godot's own
  best settings on the same light, either the room is black (fixed exposure) or the windows and
  the sunny floor are white (auto exposure). The PC's pictures show the same on a real card.
- **Sunny places** look about the same as a hand-set AgX exposure. The gain there is only that
  nobody has to set it by hand.
- **Night street:** clearly brighter and more readable at 1. For a darker night use
  `looks/realistic_night.tres` or its numbers.
- **Godot's auto exposure misses the right and bottom edge.** `metering/` shows a gray picture
  with one bright strip per edge. At 1920x1080 a strip on the left makes the picture four times
  darker, the same strip on the right does nothing. At 1280x720 the bottom is missed as well.
  The film look meters the whole picture. Godot's own code was left as it is.
- Switching looks, window sizes, 3D scaling, FXAA, SMAA, FSR 2 and see-through viewports while
  running gives no errors, and going back to Off gives the first picture again.
- The files in `looks/` load without errors in official Godot 4.8, which skips the new values.

## Frame times of the first version

Radeon RX 9060 XT, 1920x1080, compared with everything off (AgX and Godot's glow):

| | Vulkan | Direct3D 12 |
| --- | --- | --- |
| Film, harbor | +0.26 ms | +0.35 ms |
| Film, dark hall | +0.39 ms | +0.22 ms |
| Painted | +0.22 ms | +0.17 ms |

The settings per Environment add no work for the graphics card, but that hasn't been measured.

## Known limits

- Lifted shadows also show flaws of the bounced light underneath: SDFGI's color stains on walls
  become visible.
- Going from one Environment to another is a cut. Nothing blends two looks.
- The per level version hasn't run on a real graphics card or in Direct3D 12 yet. HDR output
  hasn't been tried at all.
- No depth of field work.
- The painted look has no metering and no local exposure, on purpose.
- Pictures from Mesa's software driver come out too dark with SDFGI unless
  `GALLIVM_PERF=no_aos_sampling` is set, and wrong with `sdfgi_use_occlusion`. `shot.sh` takes
  care of the first, and the scenes leave occlusion off unless `occlusion=1` is given.

## To measure on the PC

Debugger > Visual Profiler shows a line "Mathdot Final Picture" (GPU). Compare Off and Film at
the game's real resolution in one bright and one dark place, on Vulkan and on Direct3D 12. With
Off, look at "Glow", "Auto exposure" and "Tonemap" together, because the look replaces them.
