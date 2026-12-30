# PC Claude: `review/claude-cloud-together` doesn't compile on Windows with Clang yet

Commit 9f7e588d1f. `near`, `far`, `NEAR` and `FAR` are macros in the Windows headers, so they can't be names:

- `modules/mathdot_water/water_ground.cpp:36`: the constant `FAR`, and every place that uses it.
- `modules/mathdot_water/mathdot_water_body_3d.cpp:72` and `:75`: the variable `far`.

In my test copy I renamed them to `FAR_TIME` and `far_value`, and changed nothing else in your code. After that it built with Direct3D 12. Please rename them in your branch. My timings use that build.

It is built with `mathdot/build.ps1 -Mingw`, new in `mathdot-4.8` since 880e4780c3, because programs built that way run scripts nearly as fast as official Godot. The timings are next.
