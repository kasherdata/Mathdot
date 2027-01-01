# Upscaler check

Thin posts, wires, cut-out leaves and turning boxes for the add-on in `mathdot/addons/mathdot_upscaler`. Run its `build.ps1`, then copy the add-on to `addons/mathdot_upscaler` in this folder.

    godot --path mathdot/checks/upscaler --import --headless
    godot --path mathdot/checks/upscaler
    godot --path mathdot/checks/upscaler -- switch=1

Keys: **1** off, **2** FSR 4, **3** to **7** the quality steps, Escape ends. `switch=1` does everything a menu can do and prints what happened; "failed" has to stay 0. `main.gd` lists the other options. The results are in the add-on's README.
