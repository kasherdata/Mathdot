# Hardware ray tracing on Direct3D 12

First step: ray queries (DXR tier 1.1) in the Direct3D 12 driver, and one small scene with a mirror floor to learn what they cost. **State: the Direct3D 12 code is in place but has not been compiled or run yet.** The scene itself works on Vulkan with `flat=1`: on a Radeon RX 9060 XT at 640x360, 100 objects with 96,300 triangles took 0.025 ms for the rays and 0.041 ms for the scene list. That is a first sign of life, not a measure of a game's cost, and the mirror has not been compared with `truth=1` yet. The normal build leaves it off and then `has_feature(SUPPORTS_RAY_QUERY)` is false, as before. Ray tracing pipelines (`raytracing_list_*`) stay unsupported on Direct3D 12.

## Building it

Godot turns its shaders into Direct3D 12's with Mesa, and the version Godot ships can't translate ray queries. It has to be built from source once:

1. Clone the branch `raytracing` of [blueskythlikesclouds/godot-nir-static](https://github.com/blueskythlikesclouds/godot-nir-static) (MIT, checked at 5f65626a).
2. Unpack [Mesa 25.3.1](https://archive.mesa3d.org/mesa-25.3.1.tar.xz) into its folder `mesa`. SHA-256: 059d0d985622f49588f01aa29152804f4da8ffe6add046e00a52923379c2d8da.
3. With Mako, PyYAML and packaging installed, run `update_mesa.sh`, then `scons platform=windows arch=x86_64 use_mingw=yes use_llvm=yes mingw_prefix=...`.
4. Put `bin` and `godot-mesa` into `some\folder\mesa-rt-x86_64-llvm`.
5. Run `mathdot\build.ps1 -MesaLibs some\folder\mesa-rt -Mingw ... -Defines GODOT_NIR_DXR_RAYTRACING_REL`.

That translator mixes up the two instance numbers. The engine swaps them back, so another version of it needs a new look at `_convert_spirv_to_nir`.

## The scene

    godot --path mathdot/checks/ray-tracing --rendering-driver vulkan --windowed --resolution 160x90 -- flat=1 things=4 detail=8 shadow=0 seconds=1 out=C:/a.png

**Start small.** A ray tracing shader that takes too long makes Windows reset the graphics card, which can close other programs. Begin with the line above and step up.

`flat=1` sends one ray per mirror pixel and returns a plain color. Without it, the hit gets light and a second ray toward the sun. Other options are at the top of `main.gd`. It prints the graphics card's time for building the structures and for the rays.

`truth=1` draws no rays: it looks at the scene from below the floor. Turned over, that is what the mirror has to show. `compare.py rays.png truth.png sheet.png plain.png` compares the two, with `plain.png` from `rays=0`.

Not in the scene: textures, leaves with holes, rough reflections and the filter they need.

## Where it comes from

- Skyth (blueskythlikesclouds), [Implement raytracing in D3D12 driver](https://github.com/godotengine/godot/pull/118654): structures, barriers, bindings, and the translator.
- ylzz1997, [the same reduced to ray queries](https://github.com/godotengine/godot/pull/127028), written with OpenAI Codex: the feature check, the swapped numbers, and a repair for two scene lists built in one frame, which also applies to Vulkan.

Both were offered to Godot, whose license is MIT.
