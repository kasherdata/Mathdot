# Look test: the same place in Godot, in Mathdot and path traced

A sunny yard, and a hall behind it that only gets light through its arches. One script builds it, so everybody sees the same thing. Five cameras: `yard`, `hall`, `metal`, `plants`, `cloth`.

The point is to see how far a picture is from the right one. `reference.sh` renders the same view with Blender's path tracer (Cycles), and shows it with Godot's own exposure and tonemapping.

## Use

On Ubuntu, once: `apt-get install mesa-vulkan-drivers xvfb unzip`, then `./setup.sh`. It downloads official Godot 4.8, six free models and a Python with Blender's renderer.

```
./shot.sh work/godot-4.8 plain   hall plain 3  out/plain.png    # Godot as it comes, with a sky and a sun with shadows
./shot.sh work/godot-4.8 best    hall best  24 out/best.png     # Godot with its best settings
./shot.sh path/to/mathdot mathdot hall best 24 out/mathdot.png  # Mathdot with its bounced light switches as well
./reference.sh hall out/true.png
work/venv/bin/python sheet.py out/sheet.png 2 "Godot=out/best.png" "True=out/true.png"
```

- `RES=1280x720` in front changes the size.
- Presets can be joined with `+`: `best+noss` turns off screen-space occlusion and indirect light.
- `debug=18` shows the buffer of bounced light, `nosun=1` and `nosky=1` turn off one light.
- To add settings for a new feature, add a file to `settings/`. To add a camera, add a line to `CAMS` in `project/main.gd`, and one in `cyc.py`.
- A picture takes one to three minutes without a graphics card. That says nothing about speed on a real one.

**Look out for lamps in models.** Two of these models bring lamps of their own. They lit the whole hall until `world.gd` removed them.

## Building the engine on Linux

These commands worked on Ubuntu 24.04 with 4 cores and 16 GB of memory. The first build took 33 minutes, a second one with a filled `ccache` took under 2, also in another folder.

```
apt-get install lld ccache
python3 -m venv venv && venv/bin/pip install scons zstandard
venv/bin/scons platform=linuxbsd target=editor scu_build=all debug_symbols=no linker=lld c_compiler_launcher=ccache cpp_compiler_launcher=ccache -j4
```

Leave out `scu_build=all` before you hand in a change, because it can hide a missing `#include`.

## Models

Not in this repository; `setup.sh` gets them from [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets).

| Model | License |
| --- | --- |
| Flight Helmet (Gary Hsu), Lantern (sbtron, Frank Galligan), Sheen Chair (Eric Chadwick), Scattering Skull (Vladimir Petkovic) | CC0 1.0 |
| Glam Velvet Sofa (Eric Chadwick), Diffuse Transmission Plant (Eric Chadwick, Rico Cilliers) | CC BY 4.0 |

The building, the cloths, the grass and the textures are made here by script.
