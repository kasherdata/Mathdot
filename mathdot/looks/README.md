# Ready-made looks

A new Environment in Godot has no indirect light, no shading in corners, no glow and a
straight tone curve that cuts bright colors off. These files turn on what Godot already has,
and choose Mathdot's finished look on top. In official Godot 4.8 they work too, without that
last part.

| File | For |
| --- | --- |
| `realistic.tres` | Realistic game, day and rooms |
| `realistic_night.tres` | Realistic game, a night that stays dark |
| `painted.tres` | Toon shaded game: colors exactly as painted |
| `painted_evening.tres` | Toon shaded game: warmer, lights glow more |

1. Copy the file into your project.
2. Select the **WorldEnvironment** in your scene and drag the file onto its **Environment**.

The realistic ones use SDFGI, which is the expensive part. Turn it off if you bake lightmaps.

## Setting the look for each level

Every level has its own Environment, and every Environment has a group **Mathdot Look**:

- **Look**: *From Project Settings*, *Off*, *Film* or *Painted*.
- **Metering** (Film): how far the exposure follows dark and bright places. Lower it where
  night should feel like night. 0 keeps it fixed.
- **Local Exposure** (Film): how far dark corners are lifted and bright windows held back.
- **Glow**: how strongly lights spread.
- **Grading** (Film): cool shadows, warm highlights, darker corners.
- **Contrast** (Film): the steepness of the curve.
- **Warmth**: -1 is cold, 1 is candle light. At 0, *Painted* shows paint exactly.

`tonemap_exposure` in the same Environment makes the whole level brighter or darker.

For a whole game at once, use **Project Settings > Rendering > Mathdot > Final Picture**
instead. The strengths there multiply those of the level.

Starting points:

| Place | Look | Change |
| --- | --- | --- |
| Hall with windows, day outside | Film | nothing |
| Cave or crypt that should be gloomy | Film | Metering 0.6, Local Exposure 0.7 |
| Night | Film | Metering 0.5, Local Exposure 0.7, Glow 1.3, Warmth -0.15 |
| Dawn, dusk | Film | Warmth 0.15 |
| Toon day | Painted | nothing |
| Toon evening, lamps | Painted | Glow 1.4, Warmth 0.3 |

A game tuned for another curve, such as AgX, usually carries extra saturation and contrast in
its **Adjustments** to make up for it. Set those back to 1 when you turn a look on, or the
colors come out too strong.
