# Anti-Lag

`RenderingDevice.low_latency_set_enabled()` uses the way that the maker of the graphics card offers to shorten the time from input to picture. So far that is AMD Radeon Anti-Lag 2 on Direct3D 12 (Radeon RX 5000 or newer, Adrenalin 24.7.1 or newer, Windows). It is off by default. On other cards `low_latency_is_supported()` is false and nothing happens.

    godot --path mathdot/checks/anti-lag

The ring follows the mouse, so its distance from the pointer shows the delay. **A** switches it on and off, **V** changes VSync, **L** the work for the graphics card. AMD's own display (Alt+Shift+L) shows the delay in milliseconds and in frames: a green number from 1.0 to about 2.0 means that it works. `-- seconds=8` runs it without anybody at the keys.

With frame generation, AMD wants to be told which pictures are generated. The engine doesn't do that yet.
