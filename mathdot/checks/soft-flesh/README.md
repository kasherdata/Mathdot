# Bodies of flesh: MathdotFlesh3D

Skinned characters move like plastic, because the skin follows the bones exactly. `MathdotFlesh3D` fills a character with soft cells that hang on the bones inside. They keep their volume, feel gravity and sudden movements, and give way where they are touched. Skin and clothes follow the cells. Models, materials and animations stay as they are, and no extra bones are needed.

It is off unless a scene has the node.

## Use

```gdscript
var flesh := MathdotFlesh3D.new()
$Character/Skeleton3D.add_child(flesh)
```

That is all for a humanoid with the usual bone names (Godot, Unreal, Mixamo, Rigify, MakeHuman). The rest pose has to stand upright and look along positive Z.

| To do | Set |
| --- | --- |
| More or less movement | `softness`: 1 is relaxed flesh, true to life. The default is 1.7, which is easier to see and still believable. 0.5 for tense or slim people. Single parts: `softness_belly`, `softness_thighs` and so on |
| Let a table, a chair or a hand of someone else press in | Put its `CollisionShape3D` nodes into `colliders` |
| Keep armor, long hair or a wide skirt stiff | List those meshes in `leave_out` |
| Many characters, or small ones on the screen | `cell_size = 0.05`, `touch_itself = false` |
| A close view of a hand that presses into skin | `cell_size = 0.0126`, about 12 times the work. With the default size, the flesh gives way but shows hardly any dent |
| A cut to another pose | Call `reset()` |
| Only for talks and cutscenes | `active = false` in between, or leave `fade_end` at 12 m |

Call `get_info()` to see the number of cells and steps.

## What it does each frame

1. The meshes are filled with cubes once, at the start (about 0.3 s for this figure, on one processor core). The names of the bones tell where flesh is thick and where bone lies under the skin. Hands, feet, joints, skull and shins are held firmly.
2. How the bones speed up and slow down, and gravity seen from the turned limb, pull at the corners of the cubes.
3. The graphics card moves the corners in 5 to 16 small steps per frame. Each cube resists bending weakly and a change of volume 8 times as much.
4. Up to three planes per corner keep it out of rounded shapes for the body's own limbs, with rods for each palm and finger, and out of the listed colliders.
5. The skinning shader adds the movement of the cage to each vertex before the bones turn it, and bends the normals along. So shadows, TAA, FSR and motion blur see it like any other skinning.

## How close it is to real tissue

`reference/tissue.cpp` is a separate program: ordinary finite elements with cells of 1.6 cm, four times as many equations and a stiffer volume, with no code or shortcuts in common with the engine. It needs one to several minutes for three seconds. The engine's own cage, read back while it plays the same movement, was compared with it at the surface.

| Movement | Full cage, 2.5 cm (5,800 cells, 16 steps) | Coarse cage, 5 cm (about 1,000 cells, 8 steps) | Farthest that flesh moves, engine and reference |
| --- | --- | --- | --- |
| Stomp | alike 0.95, a fifth too small | 0.91 | 78 and 85 mm |
| Sudden stop after hurrying | 0.93, a fifth too small | 0.90 | 80 and 87 mm |
| Shaking an arm | 0.90, a sixth too small | 0.80, two thirds too large | 27 and 31 mm |
| Fast gesture | 0.93, a fifth too small | 0.81, a fifth too large | 11 and 16 mm |

These numbers are for `softness = 1`. Stomp and arm were measured again after hands got fingers and the bones in the forearm got thinner (1.4 cm, still 2 cm in the reference). The other two are from before that. "Alike" is the correlation of all movements over all moments: 1 is the same in shape and timing.

## Checked

| What | Result |
| --- | --- |
| Node there but `active = false` | The same picture, bit for bit, as without the node |
| 30 and 20 frames a second instead of 60 | Same movement: 0.4 and 1.1 mm apart on average, where the average movement peaks at 13 mm |
| Teleport by 3 m in the middle of a stomp | The wobble goes on, at most 1 mm off. It isn't thrown |
| Game paused for a second | Flesh stands still, then goes on. Motion vectors are zero meanwhile |
| Motion vectors | With the bones at rest and only the flesh ringing out, they record its movement. Stiff figure: zero |
| Three figures that share meshes | Each moves on its own |
| Processor time | About 0.1 ms per body and frame, on the cloud machine |

## A hand that takes hold of an arm

In the first film the hand sank into the forearm. The animation pushed it 3 cm deep, which is down to the bone, and the engine saw a hand as one thin rod. Now the animation lays the hand on the skin and squeezes by 1 cm, and hands have a rod for each finger. `reference/gap.py` measures how deep the skin of the hand sits in the skin of the arm, in the middle of the squeeze:

| | Deepest point | Points of the hand deeper than 2 mm, of 1,760 |
| --- | --- | --- |
| Stiff | 12.5 mm | 526 |
| Full cage, 2.5 cm | 7.9 mm | 131 |
| Finer cage, 1.26 cm | 6.6 mm | 35 |

What is left lies mostly under the ball of the thumb and the palm, out of sight. When a limb passes right through another one, the flesh lets go of it instead of being dragged along.

**For your own animations:** the hand has to lie on the skin of the unpressed arm, or up to 1 cm inside. Flesh can't hide a hand that goes down to the bone.

## A finer cage, and recordings

With cells of half the size (`cell_size = 0.0126`, 38,000 cells, 28 steps, about 12 times the work) the body wobbles the same to the eye. Only the dents under a pressing hand need it. So a recorded version for cutscenes wasn't built. It would be small: 3 seconds of the whole cage fit into 16 shapes with 5 % left over, 100 to 180 KB zipped. `get_saved_moves()` already gives the data for it.

## Limits, honestly

- **Not timed on a real graphics card.** The cloud machine has none.
- Flesh gives way but never pushes back. The arm bones don't stop at a table, so the animation has to put them there.
- Touch uses rounded limbs instead of the exact skin. A finger leaves a dent of its own only with the finer cage, because the usual cells are 2.5 cm wide. A few millimeters of overlap remain.
- Skin doesn't wrinkle or slide over muscle, and muscles don't bulge when they tense.
- Clothes move with the flesh below as if sewn to it. For loose cloth use a cloth simulation on top.
- The thickness of flesh is guessed from the bones and the outline of the body. People with an unusual build may need `bone_parts` or softness per part.
- Two characters that touch: list a few capsules of the other one in `colliders`.
- Forward+ and Mobile only. In Compatibility, bodies stay stiff.

## Run it

```
./shot.sh ENGINE clip=stomp third=softer film=/tmp/film to=2.4     # pictures; keys at the top of project/main.gd
ENGINE --headless --test --test-case="*MathdotFlesh*"
python figure/build_figure.py MPFB_FOLDER project/woman.glb && python figure/add_motions.py project/woman.glb
g++ -O3 -fno-math-errno -fopenmp reference/tissue.cpp -o WORK/tissue
./shot.sh ENGINE show=soft soft=1 touch=0 clip=stomp to=3 moves=WORK/stomp.mv && python reference/engine.py project/woman.glb WORK stomp WORK/stomp.mv
./shot.sh ENGINE show=soft clip=press to=3 moves=WORK/press.mv && python reference/gap.py project/woman.glb press WORK/press.mv 1.4
```

The figure is a clothed adult made from [MakeHuman's](https://github.com/makehumancommunity/mpfb2) data, which is under CC0. The movements are our own.

## A cheaper way that wasn't built

Each part of the body can also be described by its 8 or 16 most useful vibrations (Ritz vectors). `reference/ritz.py` and `live.py` try this on paper: 0.93 to 0.95 alike with 16 for each part. It costs very little, but it can't be touched, and large movements need corrections. A cage with 5 cm cells comes close (0.81 to 0.90, and arms move too far) for about a tenth of the full cage's work and needs no second system, so that is the way for crowds.
