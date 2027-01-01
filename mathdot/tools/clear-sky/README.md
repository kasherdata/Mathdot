# Optional clear-sky LUT (research brief 140)

Application-level material for an approximate clear atmosphere. This is **not** an engine renderer change: no existing Sky, environmental lighting, direct lights, defaults, F82 setting, or scenes are altered. The built-in sky materials remain available unchanged. Based on the owner's supplied `mathdot-briefs(2).zip` model and generated LUT (archive SHA-256 `9ae411b1cca509b7666f1aed892da3d6a02c8f17362f8d87265002765b73cbd2`), not a claim of reproducing a measured atmosphere or an external engine's implementation.

## Use

Copy `clear_sky.gd`, `clear_sky.gdshader`, and `sky_table_data.gd` together into the game. They have no module or autoload dependency. For example, if copied to `res://clear-sky/`:

```gdscript
const ClearSky = preload("res://clear-sky/clear_sky.gd")

func setup_clear_sky(environment: Environment, direction_to_sun: Vector3) -> ShaderMaterial:
    var material := ClearSky.create_material(direction_to_sun, 10.0, 1.0)
    if material != null:
        var sky := Sky.new()
        sky.sky_material = material
        environment.sky = sky
        environment.background_mode = Environment.BG_SKY
    return material
```

`ClearSky.apply(material, direction_to_sun)` updates an existing factory material and returns whether it accepted the direction. At fixed solar elevation, azimuth updates reuse the previous LUT samples. At new elevations, the same texture resources are updated. No global settings are changed; switching back to your original sky remains the caller's choice. `ClearSky.sample(direction_to_sun)` returns `air`, `haze` (two 16×6 linear RGBF images), `sun_dir` (normalized), and `sun_transmittance` (linear RGB). The latter is available to game code for artist-directed direct lighting, but is not automatically applied to a `DirectionalLight3D`. The direction is the vector **toward** the sun, including when below the horizon.

Exposure and haze strength are finite nonnegative artist controls. The latter scales a component of the existing LUT; it is not a physical aerosol density control. Solar elevations from −12° to 90° are supported, invalid vectors and below-range sun angles are rejected without changing the material. Switch to a separate night sky below this range. Directions below the horizon repeat the horizon at the same azimuth; there is no physical lower hemisphere/ground, so don't assume the Sky's ambient lighting or reflections are physically calibrated. No sun disc, stars or clouds are added. Deep twilight can visibly deviate from the expensive model; do not treat this as a validated full day/night system.

## Evidence and reproducibility

* Raw LUT is 60,320 bytes, SHA-256 `b51181b9f61f7a59ecca89dfbac85146d1627492e67a50c3d034b9fa786b020b`; exact bytes reproduced from the supplied numerical atmospheric model, deflate-compressed and integrity-checked on first use. 26 solar heights, two 6×16×RGB layers, plus sun transmittance. The radiance model is approximate; reproducing the numerical model is not proof of atmospheric accuracy.
* Independently evaluated 17,024 held-out directions (19 solar heights): mean relative linear RGB RMSE 3.50%, mean tone mapped PSNR 46.48 dB **versus the supplied slow model**. At −11° and −9° the relative RMSE was ~12% and tone PSNR ~25 dB; daylight was ~0.7–2.9% and 46.9–58 dB. Interpolation continuity checked at all 24 internal solar-height boundaries.
* Official Godot 4.8 and renderer-enabled Mathdot `b9468885924495e68178aa0a6db6cafec8b53f2d`: native headless resource probes passed (14,976 values, maximum absolute error 1.1921e−7, actual RGBF ImageTexture and Sky/ShaderMaterial APIs). Texture reuse, azimuth/elevation update, independent materials and invalid-input behavior validated.
* Independent software EGL arithmetic check used seven pairs of actual native Godot RGBF image bytes. Translated only the shader entry point and Godot-specific declarations/builtins, then compared 258,048 RGB values to double-precision CPU evaluation; max absolute error 0.000220 (at exposure 10), worst relative RMS 0.00673%, no negative or NaN. Renderer was Mesa llvmpipe; not a native Godot 3D render. This validates table/sample arithmetic, **not hardware GPU visual quality, FPS, GPU time, IBL, exposure pipeline or integration across renderer backends**.

From the repo root (Godot 4.8 or compatible Mathdot binary):

```sh
godot --headless --path mathdot/tools/clear-sky --script probe.gd
godot --headless --path mathdot/tools/clear-sky --script export_samples.gd -- /tmp/new-clear-sky-samples
# In a Python environment with NumPy and ModernGL/standalone EGL available:
python mathdot/tools/clear-sky/egl_check.py /tmp/new-clear-sky-samples
```

The latter is an optional offline validation tool, not a game/runtime dependency. The standalone `project.godot` and tests need not be copied into the game. Actual hardware visual validation, artist twilight/ambient review, and measured GPU timing remain recommended before production scene adoption.
