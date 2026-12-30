# Traced reflections: pictures and tests

How it works: [research/traced-reflections](../../research/traced-reflections/README.md). Two places, made by script: a palace hall with a polished floor, and a wet street at night. Cameras: `palace_eye`, `palace_game`, `palace_balls`, `street_eye`, `street_game`; the `_game` ones look down like in an action RPG.

## Pictures

Run `../look-test/setup.sh` once, then:

```
./shot.sh ../look-test/work/godot-4.8 godot  palace_eye out/godot.png frames=32
./shot.sh path/to/mathdot             traced palace_eye out/traced.png frames=32
./reference.sh palace_eye out/true.png 32
```

`move=0.03` moves the camera by 3 cm per frame, `sdfgi=0` leaves only the screen, `cell=0.2` makes the voxels coarser, `RES=1280x720` in front sets the size. `traced-half` sends a quarter of the rays.

SDFGI's occlusion is off here, because the software driver used for these pictures doesn't support its texture format (4 bits per channel). A real graphics card does: `occlusion=1`.

## Results, 2026-12-29

Pictures in [pictures](pictures), each with Godot 4.8, this version, and a path tracer.

- **Polished floor and wet street:** a clear gain. Windows, lamps, pillars and signs appear in the floor where the path tracer has them, sharp where things touch the ground and softer further away. Godot shows smears, blocks or nothing.
- **Metal:** real surroundings instead of a uniform sheen. In dim places it's darker than in Godot, because SDFGI's light there is too dark.
- **Matte places** (`yard` and `hall` of the look test, preset `reflections`): no difference worth the cost.
- **Moving camera:** steady, no trails seen in single pictures. Nobody has watched it run.
- **Quarter of the rays:** hardly worse.
- **Switched off:** identical to 80acbce3, every pixel, in two scenes.
- **Vulkan validation:** no kind of message that isn't there without it.

## For the PC

Settings: `rendering/mathdot/traced_reflections/enabled`, plus SDFGI and SSR in the Environment. It can be switched while the game runs. Radeon RX 9060 XT, 1920x1080, Forward+.

1. Frame time of "Trace Reflections" in the profiler, for `half_size` on and off, in the palace and in a real game scene. Compare with "Process SSR" while the setting is off.
2. The same with `max_roughness` at 0.8, 0.5 and 0.3.
3. Watch it move: camera turns, a character walking over a polished floor, a door that opens. Look for trails and flicker.
4. Direct3D 12: does it start, and is the picture the same?
