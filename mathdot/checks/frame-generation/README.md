# Frame generation

A street to run through, with moving boxes, thin posts, cut-out leaves, an interface and a label that follows a place in the world. It shows whether a frame generation plugin works with `RenderingDevice.screen_set_swap_chain_provider()` and `RenderingServer.viewport_set_before_2d_callback()`, and measures it.

The engine has no maker's code in it. The plugin here (`addons/frame_generation`) uses AMD's FSR SDK, which is not in this repository: get [the SDK](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK) and run `addons/frame_generation/src/build.ps1 -Kit ...\Kits\FidelityFX`. It builds the plugin with Visual Studio and copies AMD's two signed files and their license into `bin`, which git ignores. Whoever passes them on with a game has to leave them unchanged and add that license.

    godot --path mathdot/checks/frame-generation --import --headless
    godot --path mathdot/checks/frame-generation -- fg=0 taa=0 step=0.01 cap=60 out=C:/true
    godot --path mathdot/checks/frame-generation -- fg=1 taa=0 step=0.02 cap=60 out=C:/made
    python truth.py C:/made C:/true
    godot --path mathdot/checks/frame-generation -- fg=1 cap=60 out=C:/time
    python ticks.py C:/time

`truth.py` compares every generated picture with really drawn ones 10 ms apart. The nearest one has to be the one exactly between the two real pictures. `ticks.py` reads when each picture went to Windows.

More options: `toggle=1` switches it on and off while running, `menu=1` takes the 3D away and back, `resize=1` changes the window (start with `--windowed --resolution 1600x900`), `full=1` and `full=2` are the two kinds of full screen, `vsync=1`, `scale=0.5`, `older=1` takes the version that other cards get.

## Results of 2026-12-31 (Radeon RX 9060 XT, Windows 11, 1920x1080, on a desktop without a monitor)

| run | real pictures a second | shown | 99% of the gaps under |
| --- | --- | --- | --- |
| limited to 60 | 60.2 | 120.3 | 9.0 ms |
| VSync, 144 Hz | 72.1 | 144.0 | 7.1 ms |

- AMD's machine learning version 4.0.2: generated against true picture 1.6 to 1.9 of 255 on average with 20 ms between real pictures. The neighbours 10 ms away differ by 8 to 9, so the movement is right. The older version 3.1.6: 1.3 to 1.4.
- An interface bar that stands still is the same in both pictures. A label that follows something in the world moves with the real pictures only.
- Both kinds of full screen, a new window size, a screen without 3D and switching off and on work without an error. Godot's borderless full screen makes the window 2 pixels taller than the picture; the generated picture is a little less exact there (2.0 to 2.4).

Not checked: a card of another maker, HDR output (the plugin leaves that to the engine's own swap chain), and more than one window.
