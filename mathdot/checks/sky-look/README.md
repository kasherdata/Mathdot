# Sky look: air, clouds and haze from one model

A valley with a village, built by script, seen from six cameras at any hour. It compares Godot's skies with Mathdot's `AtmosphereSkyMaterial`.

![Eye level](pictures/eye-level.jpg)
![From above](pictures/from-above.jpg)

## What it does

Pick `AtmosphereSkyMaterial` as the material of a `Sky`. From the first `DirectionalLight3D` and one model of the air it draws:

- the sky and the sun's disk, at any height of the sun, and faint light and stars at night
- clouds with depth, lit by the sun and the sky
- the light and reflections that the scene gets from that sky
- the color and strength of the sunlight, gold and dim when the sun is low
- haze over distance in the sky's own color, thicker near the ground if you want mist
- shadows of the clouds on the ground and inside the haze

The last two are in the scene's shaders, so they need `rendering/mathdot/atmosphere/haze_and_cloud_shadows` and a restart. It is off by default. Turn off `Environment.fog_enabled`, or both fogs add up.

**Small worlds and cameras from above:** real clouds are about a kilometer wide, so a whole level is in the shadow or out of it. The game camera picture uses `cloud_size` 0.05, `cloud_height` 110, `cloud_thickness` 130, `cloud_density` 12, `cloud_shadow_distance` 250.

## What was checked

All of it on a computer without a graphics card, with Mesa's llvmpipe and Vulkan.

- **Off means off.** With Godot's own sky, the picture is the same as official Godot 4.8 in every pixel, with the setting off and with it on (640x360, cameras `vista` and `game`).
- **The sky's colors.** `exact.py` lets light wander through the same air with every bounce. In seven directions the clear sky is on average 4.0% off with the sun at 35 degrees, and 6.9% off at 3 degrees. The largest errors are next to the horizon at sunset, up to 18% too dark. The random walk's own noise is 1 to 5%.
- **Vulkan validation layers:** nothing about the atmosphere, and no leaks on exit. With SDFGI on they complain that llvmpipe can't sample the 4 bit format of SDFGI's own occlusion texture. Runs with SDFGI, a reflection probe that updates all the time and a turning camera finish without errors.
- **Tests:** 1,606 of 1,607 pass in the Linux editor build. `resolve_hostname` fails because this computer has no IPv6, as it did before.
- **Mobile renderer:** the sky and the clouds show. Haze and cloud shadows don't.

## What wasn't

- Speed. Nothing here says anything about frame times.
- Direct3D 12, and any real graphics card.
- VR. It should march through the clouds without its buffer, which is slow.

## To measure on the PC

At 1920x1080, Vulkan and Direct3D 12, with the visual profiler: the group **Atmosphere**, then **Render Opaque Pass** with the setting on and off, then the sky pass. Try `cloud_steps` 32, 64 and 96, and `cloud_coverage` 0 for the price of the air alone. Turn the camera quickly and look for smears or sparkle at the edges of clouds. Then let the clouds drift for a minute and look for jumps in the light on the scene, because it is drawn again only every 50 meters of drift.

## Known gaps

- Clouds are always behind everything solid. Mountains can't reach into them, and the camera can't fly through them.
- SDFGI reads the light's own color and not the sun's color through the air, so its bounced sunlight is too white and too strong when the sun is low. `LightStorage` has the factor (`atmosphere_tint`), but `gi.cpp` belongs to another lane.
- Volumetric fog doesn't get cloud shadows.
- One sun. A moon can light the scene with a second `DirectionalLight3D`, but the sky doesn't glow around it.
- `Environment.sky_rotation` and `sky_custom_fov` must stay at zero.
- Clouds are drawn at half size, so thin wisps are soft.

## Use

```
./shot.sh path/to/engine out.png cam=vista sky=atmo sun=8 turn=150
./shot.sh path/to/engine out.png cam=vista sky=godot sun=8 turn=150
```

Cameras: `vista`, `hill`, `game`, `far`, `close`, `up`. Skies: `godot`, `physical`, `atmo`. `sun` is the sun's height in degrees, `turn` its direction, `energy` its strength. Any property of the material works too, for example `haze_density=0.3`. `RES=1280x720` in front sets the size.

`exact.py` needs NumPy. Its first lines say how to make its input.

## Where the ideas come from

Written from papers and talks. Nobody opened Unreal's source for this, and nothing of it is here. The author of the main paper also made the sky that Unreal uses, and the paper describes the method in full.

| Idea | Source |
| --- | --- |
| Small tables for the air, light with many bounces as a series with a closed form | S. Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique", EGSR 2020 |
| Layout of the table for light through the air | E. Bruneton and F. Neyret, "Precomputed Atmospheric Scattering", EGSR 2008 |
| Clouds from a weather map and two noises | A. Schneider, "The Real-time Volumetric Cloudscapes of Horizon Zero Dawn", SIGGRAPH 2015 |
| Many bounces inside clouds as octaves | M. Wrenninge, C. Kulla and V. Lundqvist, "Oz: The Great and Volumetric", SIGGRAPH 2013 |
| Hash for the noises | M. Jarzynski and M. Olano, "Hash Functions for GPU Rendering", JCGT 2020 |
| Height that stays exact near the ground | Dot, `review/spherical-atmosphere-optical-columns` |
| Forward scattering without loss of digits | Dot, `review/stable-hg-sky-phase`, the plain chord form |
