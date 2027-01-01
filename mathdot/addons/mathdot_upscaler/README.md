# Upscaler: AMD FSR 4 with one setting

It draws the 3D picture smaller and lets AMD's FSR 4 enlarge it, or only smooths it at full size. It is off until you choose it.

## Switching it on

1. Copy this folder to `addons/mathdot_upscaler` in your project. Use the one from the download: in the source, `bin` is empty and `build.ps1` fills it.
2. **Project Settings > Plugins**: enable **Upscaler**.
3. **Project Settings > Rendering > Scaling 3D > Upscaler**: **AMD FSR 4**. Below it are the quality step and the sharpness.

Nothing in your scenes has to change. It works on the running game's main screen, not on the editor's own 3D view.

For a game's own menu, while it runs:

```gdscript
Upscaler.mode = Upscaler.FSR4        # or Upscaler.OFF
Upscaler.quality = Upscaler.Quality.PERFORMANCE   # NATIVE, QUALITY, BALANCED, PERFORMANCE, ULTRA_PERFORMANCE
$Info.text = Upscaler.active()       # "FSR 4.1.2", "FSR 2.2", "plain scaling" or ""
Upscaler.fsr4_available()            # to gray the choice out; Upscaler.reason() says why
Upscaler.changed.connect(_show_it)
Upscaler.cut()                       # after a cut to another camera; big jumps are noticed without it
```

Saving the player's choice is up to the game. While it is on, it sets the main screen's scaling, MSAA, TAA and FXAA. Off puts back what was there before.

## What it needs

Windows, the Forward+ renderer on Direct3D 12, and a graphics card and driver that AMD's files accept. Anywhere else the engine's own FSR 2.2 draws at the same quality step (plain scaling in the Mobile and Compatibility renderers), and a warning says why.

## Exported games

The plugin, AMD's two files and AMD's license are put beside the game by themselves. **Pass all of them on together.** The export preset has to be on "Export all resources" and must not exclude this folder; otherwise the export shows an error and the game uses FSR 2.2. AMD's files add about 58 MB.

## Tested

On 2027-01-01 with a Radeon RX 9060 XT on Windows 11, at 1920x1080, with the scene in `mathdot/checks/upscaler`:

- On, off, every quality step, quick changes, another window size, 3D off and on, a paused game, and worlds and cameras with a compositor of their own, in the editor's build and in an exported game: no failed picture.
- Falling back: the Ryzen processor's built-in graphics, which AMD's files refuse, Vulkan, both other renderers, and a missing AMD file.
- Likeness to a picture with 16 samples a pixel, at edges (PSNR, higher is better): off 24.2, FSR 4 at 100% 27.5, at 67% 25.1, at 50% 24.0. FSR 2.2 at 67% 23.3, at 50% 21.8. One moving picture of a simple scene.
- Time on the card: off 0.73 ms, FSR 4 at 100% 1.70, at 67% 1.21, at 50% 1.07. The scene is so light that FSR 4 costs more than it saves. It saves time only where drawing the picture takes long.

**Not tested:** any other card that runs FSR 4, HDR output, and split screen (only the main screen gets FSR 4). VR is skipped.

The plugin watches the Direct3D command list for a marker and puts AMD's work in its place, so check it again after an engine update.

## DLSS: a plan, nothing built

- **Where it goes:** a third value in the same setting, with the same quality steps and fallback. `upscaler_effect.gd` already prepares what DLSS needs: color, depth, motion, camera shake and the reset after a cut. A second bridge would pass them to NVIDIA's NGX library.
- **Why it isn't here:** [NVIDIA's license](https://github.com/NVIDIA/DLSS/blob/main/LICENSE.txt) allows its DLL only inside an application, not by itself and not under an open source license. So it would be a separate add-on, and each developer would get the DLL from NVIDIA. NVIDIA has to be told before a commercial release, and its marks have to be shown.
- **What somebody with a GeForce RTX card has to test:** the list above, plus ghosting behind moving things, flicker on thin lines, the sky while the camera turns, and an exported game on a PC without NVIDIA's SDK.

## Licenses

The add-on is under the engine's MIT license, like `src/gdextension_interface.h` from Godot. AMD's two files are AMD's, unchanged, from [FSR SDK 2.4.0](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/tree/v2.4.0), under `AMD_FSR_LICENSE.md`.
