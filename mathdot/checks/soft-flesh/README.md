# Bodies of flesh: MathdotFlesh3D

Skinned characters move like plastic, because the skin follows the bones exactly. `MathdotFlesh3D` fills a character with soft cells that hang on the bones inside. They keep their volume, feel gravity and sudden movements, and give way where they are touched. Skin and clothes follow the cells. Models, materials and animations stay as they are, and no extra bones are needed.

It is off unless a scene has the node.

## Use

```gdscript
var flesh := MathdotFlesh3D.new()
$Character/Skeleton3D.add_child(flesh)
```

That is all for a humanoid with the usual bone names (Godot, Unreal, Mixamo, Rigify, MakeHuman). The rest pose has to stand upright along Y. Which way it looks is found out by its feet.

| To do | Set |
| --- | --- |
| More or less movement | `softness`: 1 is relaxed flesh, true to life. The default is 1.7, which is easier to see and still believable. 0.5 for tense or slim people. Single parts: `softness_belly`, `softness_thighs` and so on |
| Let a table, a chair or a hand of someone else press in | Put its `CollisionShape3D` nodes into `colliders` |
| Keep armor, long hair or a wide skirt stiff | List those meshes in `leave_out` |
| Flesh that lies on a table or presses against glass, close to the camera | Both: the surface in `colliders` and `touch_cell_size = 0.0084` |
| Muscles that bulge and get firm | `muscles = 1`, and the kilograms in the hands in `load_left` and `load_right`. See [muscles](#muscles) |
| Lean and muscular, average or heavy | `body_fat`: 0, 0.5 or 1. Without it, the build is guessed. Single parts: `body_fat_upper_arms` and so on. See [lean and heavy bodies](#lean-and-heavy-bodies) |
| A flat, muscular or tightly bound chest | `softness_chest = 0.3` to `0.5`. See [the chest](#the-chest) |
| Many characters, or small ones on the screen | `cell_size = 0.05`, `touch_itself = false` |
| A close view of a hand that presses into skin | `touch_cell_size = 0.0084`: fine cells that work only where something touches, so that the skin dents and rises between the fingers. Without them, the flesh gives way but shows hardly any dent. `0.0126` is cheaper and rises less |
| A cut to another pose | Call `reset()` |
| Only for talks and cutscenes | `active = false` in between, or leave `fade_end` at 12 m |

Call `get_info()` to see the number of cells and steps.

## What it does each frame

1. The meshes are filled with cubes once, at the start (about 0.3 s for this figure, on one processor core). The names of the bones tell where flesh is thick and where bone lies under the skin. Hands, feet, joints, skull and shins are held firmly.
2. How the bones speed up and slow down, and gravity seen from the turned limb, pull at the corners of the cubes.
3. The graphics card moves the corners in small steps, 12 per frame for the usual cage and 64 for fine cells of 8.4 mm (at 60 frames a second and `softness` 1.7; stiffer flesh needs more). Each cube resists bending weakly and a change of volume 8 times as much. Fine cells hold their volume more strongly (20 times, and 50 times under a pressure that lasts for more than 0.2 seconds), so that flesh that is pushed aside rises beside the hand.
4. Up to three planes per corner keep it out of rounded shapes for the body's own limbs, with rods for each palm and finger, and out of the listed colliders.
5. The skinning shader adds the movement of the cage to each vertex before the bones turn it, and bends the normals along. So shadows, TAA, FSR and motion blur see it like any other skinning.

## How close it is to real tissue

`reference/tissue.cpp` is a separate program: ordinary finite elements with cells of 1.6 cm, four times as many equations and a stiffer volume, with no code or shortcuts in common with the engine. It needs one to several minutes for three seconds. The engine's own cage, read back while it plays the same movement, was compared with it at the surface.

| Movement | Full cage, 2.5 cm (5,800 cells, 18 steps) | Coarse cage, 5 cm (about 1,000 cells, 7 steps) | Farthest that flesh moves, engine and reference |
| --- | --- | --- | --- |
| Stomp | alike 0.95, a fifth too small | 0.91 | 78 and 85 mm |
| Sudden stop after hurrying | 0.93, a fifth too small | 0.90 | 80 and 87 mm |
| Shaking an arm | 0.90, a sixth too small | 0.80, two thirds too large | 27 and 31 mm |
| Fast gesture | 0.90, a tenth too small | 0.78, a third too large | 12 and 16 mm |

These numbers are for `softness = 1` and from before the chest got softer. The bones in the forearm are 1.4 cm thick in the engine and still 2 cm in the reference. "Alike" is the correlation of all movements over all moments: 1 is the same in shape and timing.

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
| Finer cage everywhere, 1.26 cm | 6.1 mm | 37 |
| Fine cells of 1.26 cm where something touches (at 2616f507) | 6.1 mm | 37 |
| Fine cells of 8.4 mm where something touches | 9.2 mm | 128 |

The last row reaches deeper because flesh that keeps its volume doesn't give way as far where it is thin over the bone. What is left lies mostly under the ball of the thumb and the palm, out of sight. When a limb passes right through another one, the flesh lets go of it instead of being dragged along.

**For your own animations:** the hand has to lie on the skin of the unpressed arm, or up to 1 cm inside. Flesh can't hide a hand that goes down to the bone.

## Fine cells, and what they cost

Times from a Radeon RX 9060 XT at 1080p with Direct3D 12, 60 steps a second and `softness` 1.7, flesh alone, from the version before fine cells could be kept to the touched places (020a4d73):

| Cage | Cells x steps | Time |
| --- | --- | --- |
| Usual, one figure | 5,788 x 11 | 0.09 to 0.10 ms |
| Usual, three figures | | 0.30 ms |
| Usual, six figures | | 1.07 ms |
| `cell_size = 0.018` | 14,371 x 17 | 0.35 ms |
| `cell_size = 0.0126` | 38,358 x 36 | 2.74 ms |

So the fine cage cost 30 times the usual one. An earlier version of this page said 12 times and 28 steps. That was from before the flesh got its final stiffness, and the film project added a fifth more steps (`steps_scale` 1.2). By cells and steps it is 22 times. The rest is probably that its data no longer fit into the memory close to the processor.

With `touch_cell_size`, both cages work together. The usual one moves the whole body. The fine one goes along with it, and wakes in blocks of 64 cells within 4 cm of a hand or a foot, and 7 cm of a listed collider. Other limbs are too blunt to need it: before this, the armpits kept thousands of cells awake all the time. Half a second after the last touch it goes back to sleep, and what is left of a dent fades. Cells of 8.4 mm at work, out of 120,506, on average and at most:

| Squeezed forearm | Leaning on a table | Sitting down | Stomp | Shaking an arm |
| --- | --- | --- | --- | --- |
| 1,900 and 2,400 | 3,300 and 5,400 | 16,300 and 28,500 | 3,200 and 5,400 | 250 and 830 |

Hands that hang beside the hips also wake cells. **This is not timed on a graphics card yet.** By cells and steps, the squeezed forearm should cost about twice as much as the usual cage, and sitting down 15 times as much. For a figure that sits down on a chair in full view, leave fine cells off.

Why six figures cost more than twice as much as three: the engine sorts all work by what depends on what, so it mixed the steps of all figures, and the card needed all their data at hand at once. Now each figure is finished before the next one starts, and the data that each small step reads are smaller. This explanation comes from reading the code. Only a new timing can confirm it.

## Flesh that rises between the fingers

Asad compared the squeezed forearm with a film from Unreal, where the flesh rose between the fingers and ours sank everywhere. Three things were missing, found by measuring our own cage and skin:

1. **The skin was too coarse to show it.** The forearm of this figure has 446 triangles with edges of 12 mm, as wide as a finger's dent. Where one was darkened, the shade stretched into a smudge. With `touch_cell_size`, the engine now splits long edges of the drawn skin until none is longer than `touch_skin_size` (5 mm), only where flesh can move. At rest it looks the same. The model and its file stay as they are, and `touch_skin_size = 0` switches this off.
2. **Cells of 1.26 cm are as wide as the gaps between fingers,** so the flesh in a gap went down together with the fingers.
3. **Volume was held too weakly.** Flesh that is pressed down has to go somewhere.

How far the skin of the forearm moves outward in the middle of the squeeze:

| | Highest place | Free skin close to the hand, on average | Its highest 2 % |
| --- | --- | --- | --- |
| Usual cage | 3.0 mm | sinks by 0.4 mm | 2.2 mm |
| Fine cells before, 1.26 cm | 2.8 mm | 0.0 mm | 1.8 mm |
| Fine cells now, 8.4 mm | 5.3 mm | rises by 0.1 mm | 4.2 mm |

Fine cells also resist bending 3 times as much as exact elasticity would. Without that, hard creases appeared beside the fingers. And their resistance to a change of volume stops growing in cells that are torn far out of shape. Without that, the forearms broke when the figure leaned on a table.

Everything but touched places wobbles the same to the eye with fine cells. So a recorded version for cutscenes wasn't built. It would be small: 3 seconds of the whole cage fit into 16 shapes with 5 % left over, 100 to 180 KB zipped. `get_saved_moves()` already gives the data for it.

## Flesh that spreads out against a surface

The aim was the glass plate in a film of soft body physics: flesh gets flat and wide there and keeps its volume. `project/ball.gd` presses a plain half ball (radius 65 mm, 700 pascals, like fat) 25 mm deep against a plate. `reference/ball.py` does the same with separate finite elements (tetrahedra of 6 mm, a volume held 50 times as strongly as the shape).

| | Radius that touches | Widens by | Volume kept | In the glass |
| --- | --- | --- | --- | --- |
| Reference | 58 mm | 5.5 mm | 98.6 % | 0.6 mm |
| Fine cells before, 8.4 mm | the tip came out behind the glass | 6.5 mm | 95.8 % | through it |
| **Fine cells now, 8.4 mm** | **54 mm** | **6.0 mm** | **98.7 %** | **0.4 mm** |
| Usual cage before, 2.5 cm | hovered in front of the glass | 3.2 mm | 85.7 % | 0 |
| Usual cage now | 50 mm | 2.7 mm | 90.0 % | 1.1 mm |

What changed in the engine:

1. **A lasting pressure meets a growing resistance.** Holding the volume more strongly needs shorter steps. But a cell can remember for how long it has been out of its volume, and add to its pressure slowly. That needs no shorter steps, only one more number per cell. So flesh at rest under a load keeps its volume as if it were held 50 times as strongly, at the cost of 20. The memory has to be slower (0.2 s) than the flesh swings. With 0.05 s or more strength, it swung by itself.
2. **Flat surfaces push to their surface and no farther.** A finger pushes a little too far on purpose, to make up for the thickness of the cells. On a flat plate this left a gap.
3. **Flesh stays on its side of a thin plate.** Before, it took the nearest way out, which could be behind the glass. Hands are left out of this, because animations move them through tables.

This works from the side of the plate that the flesh came from. If the bones themselves go more than 1 cm past a plate, the flesh lets go.

## The chest

`figure=woman_fitted` is the same adult in an ordinary fitted T-shirt. Two things were wrong before:

- **Left and right hung together as one cushion,** because a shirt spans the hollow between them. The skin in the middle is now tied to the breastbone, as it is in a body.
- **The chest was as firm as muscle** (1.8 kPa). Where it stands out more than 2.5 to 4.5 cm over the ribs, it is fat and glands. It is now as soft there as measured movement asks for.

Published measurements that set the softness: in runners with a large chest at 3.2 m/s, the front moves up and down by 57 mm without a bra and by about 22 mm with an everyday or sports bra ([PMC11967444](https://pmc.ncbi.nlm.nih.gov/articles/PMC11967444/)). Firmness fitted to MRI pictures is 0.2 to 0.3 kPa, and the literature ranges from 0.3 to 6 kPa ([arXiv 1811.10221](https://arxiv.org/abs/1811.10221)). In the reference, our own run moves the chest by 46 mm at 250 pascals, 32 at 400, 21 to 23 at 700 and 11 at 1,800. So `softness = 1` is a chest in an everyday bra, and the default of 1.7 lies between that and no bra. Our run is not the same run as in the measurements, so this is a guide and no proof.

`reference/chest.py` follows the front of the chest, for `softness = 1` and 700 pascals in the reference:

| Movement | Up and down, reference and engine | Alike | Size |
| --- | --- | --- | --- |
| Walk | 5 and 5 mm | 0.99 | 0.94 |
| Run | 23 and 22 mm | 0.98 | 0.95 |
| Stomp | 28 and 22 mm | 0.94 | 0.86 |
| Sudden stop | 10 and 9 mm | 0.93 | 0.99 |
| Bend forward and up | 5 and 5 mm | 0.73 | 0.96 |

The engine is never more than one picture (17 ms) early or late. The volume stays within 1.5 %.

With the chest on a table (`clip=rest`), where the bones would put it 27 mm deep:

| | Lies on the table | In the table | Volume kept |
| --- | --- | --- | --- |
| Reference | 209 cm² | 3.4 mm | 90 % |
| Engine, fine cells | 183 to 197 cm² | 1.1 to 1.3 mm | 96 % |

"Lies on" means closer than 3 mm. The reference loses volume over the lowest ribs, where the animation presses thin flesh against bone. When the figure lies on its chest, 12,900 fine cells work on average and 16,800 at most, about as many as when it sits down.

An upper arm that swings forward used to crease the armpit, because skinning folds it already and the rounded shape for the arm pressed a second time. That shape now starts lower. Arms folded in front press the chest in, but the reference knows no arms, so that one is checked by eye only.

## Lean and heavy bodies

Muscle on bone and soft fat must not wobble alike. `body_fat` says how a body is built, and `body_fat_upper_arms`, `body_fat_belly` and so on say it for one part, so firm legs and heavy arms can go together. A person sets them in the Inspector, a script with `flesh.body_fat = 0.0`.

| | 0, lean and muscular | 0.5, average | 1, heavy |
| --- | --- | --- | --- |
| At rest | bone holds the flesh firmly | as before | a third softer |
| Tense muscle | four times as firm as on average | firm | hardly noticed below the fat |
| How far flesh swings before skin and sheaths are taut | about 1.2 cm | 12 cm | 5.5 cm, or soft arms would crumple |
| Breasts | stay soft, taut at 4.5 cm | 12 cm | 5.5 cm |
| Bulge of the muscles | full | full | 30 % |

Left alone (`-1`), the build is guessed from the arms and legs of the model: ridges and hollows that are left when everything round is taken away mean muscle, thick smooth limbs mean fat. `get_info()["body_fat"]` tells the guess. On bodies from MakeHuman it finds heavy and very sinewy ones, but takes moderately muscular ones for average. Folds of tight clothes look like ridges, too. Where it matters, set it by hand.

Muscles now brace, too: when one of a limb tenses, the others hold the flesh with half of that.

A strong, lean character from a game, in a hard blow with a sword, at `softness` 1 with `muscles` 1. Wobble is the middle of all points, apart from slow movement (a quarter of a second):

| | Before | Now | Now with `body_fat` 0.5 |
| --- | --- | --- | --- |
| Upper arm with the sword | 27 mm | 3 mm | 17 mm |
| Other upper arm | 25 mm | 3 mm | 15 mm |
| Forearm | 25 mm | 3 mm | 19 mm |
| Thigh | 15 mm | 2 mm | 10 mm |
| Breasts | 41 mm | 4 mm, a tenth of the points 13 mm | 20 mm |

The large numbers before had a second cause: nothing but the limit of 12 cm stopped flesh in a very hard movement. Now it gets firmer by the fourth power of how far it has moved, as skin and sheaths do. An average body in a stomp moves as before (alike 0.996), with the farthest point at 78 mm instead of 88. The reference physics says 85.

That tense muscles swing faster and come to rest sooner is measured (Wakeling and Nigg 2001, J Appl Physiol 90, 412). The numbers in the table of builds are chosen by eye.

**Where to go on.** Not done yet: a deep squat and a row on film with the new firmness, veins that rise with `get_muscle_tensions()` (a signed distance to each vein, stored for each vertex), a better guess for moderately muscular bodies, and the time of muscles on a real graphics card.

## Muscles

With `muscles = 1`, 32 muscles on each side lie below the skin: arms, shoulders, chest, back, belly, seat and legs. Nothing in the model is needed for it, only the usual bone names. Each frame, on the processor:

1. **How hard each muscle pulls.** The weight and the acceleration of each limb, what the hands hold, and the push of the ground at the standing foot give the turning force at every joint (inverse dynamics). Of all the ways to produce it, the one with the smallest sum of squared tensions is taken, for a whole arm or leg at once, because many muscles cross two joints. Muscles can only pull, and are weaker when they are short. Tension rises in 0.04 s and falls in 0.09 s.
2. **How thick that makes it.** The fibers get shorter as the joint bends, and the muscle gets thicker by the power 0.6 of that. Full tension adds 18 % without any movement. Near its limit a muscle trembles a little.

The graphics card then lifts the skin above the muscle, in the middle of it. At its ends, the skin sinks. Clothes above it go along. A tense muscle also holds its flesh still: a clenched arm doesn't wobble.

| To do | Set |
| --- | --- |
| Muscles that are easier to see from a distance | `muscles` 1.5 to 2. 1 is true to life for a muscular person |
| A stronger or weaker person | `muscle_strength`. 1 is an average grown man. Someone stronger tenses less for the same weight |
| A heavy thing in one hand | `load_left`, `load_right` in kilograms |
| A squeeze, a pose, a strained face-off | `set_muscle_tension("biceps", 1.0)`, and `-1` to give it back. Or `muscle_effort` for the whole body |
| Breathing, sweat or sound that follow the effort | Read `get_muscle_tensions()` |

What it is measured against:

| | Published | Here |
| --- | --- | --- |
| Inner quadriceps at full tension, without movement | 17.5 to 19.5 % thicker ([PMC3872419](https://pmc.ncbi.nlm.nih.gov/articles/PMC3872419/)) | 18 %, set to it |
| Volume of a muscle that shortens | the same within 2 % ([Frontiers 2024](https://doi.org/10.3389/fbioe.2024.1388907)) | what the middle gains, the ends lose, but not exactly |
| Elbow flexors when they tense | thicker, and a little narrower (MRI, J Physiol Anthropol 30(4), 169) | thicker, same width |
| 10 kg held with the elbow at 90°, average man | roughly half of his strength | 0.35 to 0.95 is what the test allows |

Forces are from published models of the shoulder ([Seth et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6856649/)), the forearm (Garner and Pandy) and the leg (Rajagopal et al. 2016). The places of the muscles follow any atlas of anatomy and were set by eye. `get_muscle_ways()` returns them as lines to look at.

It costs about 0.1 ms on the processor for each figure on the cloud machine, and 3 to 4 seconds more at the start for a model with 300,000 points, so build it before the view opens. The time on a graphics card isn't measured.

Not right yet: widths don't change, muscles don't press on each other, and the elbow's own fold hides part of a strongly bent biceps. Thighs bulge little in a deep squat, because their fibers are stretched then, even though they work hard. How much a stretched muscle thins (half of what its volume alone would ask for) is chosen by eye. Stiff boots can crease over a tense calf: put them into `leave_out`.

## Limits, honestly

- Left and right of the chest have no skin of their own between them. They press on each other through the filling, and don't slide.
- The engine can't know what somebody wears below a shirt. Set `softness_chest` for it: about 0.6 for a sports bra together with `softness` 1.7, 0.3 under a stiff bodice. Put armor into `leave_out`.

- Fine cells (`touch_cell_size`) and the changes that came with them are not timed on a real graphics card yet.
- Building fine cells of 8.4 mm and the finer skin takes about 2 seconds more at the start, on one processor core. Do it before the view opens.
- Meshes with blend shapes (most faces) keep their own triangles.
- Flesh gives way but never pushes back. The arm bones don't stop at a table, so the animation has to put them there.
- Touch uses rounded limbs instead of the exact skin. A finger leaves a dent of its own only with `touch_cell_size`, because the usual cells are 2.5 cm wide. A few millimeters of overlap remain.
- Skin doesn't wrinkle, and slides over muscle only a little. Muscles bulge only with `muscles` above 0.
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
./shot.sh ENGINE show=soft clip=press fine=0.0084 awake=1     # how many fine cells work
python figure/build_figure.py MPFB_FOLDER project/woman_fitted.glb fitted && python figure/add_motions.py project/woman_fitted.glb upper
./shot.sh ENGINE figure=woman_fitted clip=curl muscles=1 say=1 film=/tmp/film     # or clip=squat
for b in lean heavy; do python figure/build_figure.py MPFB_FOLDER project/woman_$b.glb $b && python figure/add_motions.py project/woman_$b.glb; done
./shot.sh ENGINE show=builds clip=shake muscles=1 film=/tmp/film     # a lean and a heavy body side by side
./shot.sh ENGINE figure=ball fine=0.0084 moves=WORK/ball.mv && python reference/ball.py WORK WORK/ball.mv     # needs gmsh
./shot.sh ENGINE show=soft soft=1 figure=woman_fitted fine=0.0084 clip=rest to=5 moves=WORK/rest.mv && python reference/chest.py project/woman_fitted.glb - WORK rest WORK/rest.mv
```

The figure is a clothed adult made from [MakeHuman's](https://github.com/makehumancommunity/mpfb2) data, which is under CC0. The movements are our own.

## A cheaper way that wasn't built

Each part of the body can also be described by its 8 or 16 most useful vibrations (Ritz vectors). `reference/ritz.py` and `live.py` try this on paper: 0.93 to 0.95 alike with 16 for each part. It costs very little, but it can't be touched, and large movements need corrections. A cage with 5 cm cells comes close (0.81 to 0.90, and arms move too far) for about a tenth of the full cage's work and needs no second system, so that is the way for crowds.
