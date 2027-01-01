# Spell bounce: bounced light without memory

Status: first version, off by default. Checked against a path tracer on a computer without a graphics card. Not timed on a card.

## The problem

Bounced light in real time is an average over many frames. One frame has too few rays, so each one adds a little and the picture stays quiet. For a room that's right. For a fireball at 20 m/s it's wrong: its light on the walls and the ceiling comes late, and stays when the fireball is gone.

Measured in the [test hall](../../checks/spell-bounce/README.md), when a light goes on and stands still: after one frame, [detailed bounced light](../detailed-bounce/README.md) has 2 % of the bounced light that a path tracer finds, after 16 frames 31 %, after 48 frames 57 %. And 16 frames after a flying fireball has gone out, four fifths of what had gathered is still on the walls.

Shorter memory only trades the delay for noise. So fast lights get a way of their own, without any average over time and without chance.

## What happens per frame

Only for lights with the bake mode `Instant`. All of it is worked out anew each time.

1. **Send.** The light sends up to 256 rays in even directions (a spiral with the golden angle) through SDFGI's distance fields. Where a ray ends lies a round *patch*. It knows its place, direction, color and area. The area is the piece of the surface that the ray stands for: `distance² · solid angle / cosine`. The directions never turn, so the patches glide along the walls when the light moves.
2. **See.** Each patch looks around with 16 x 16 rays and keeps the distances, like the shadow map of a small lamp.
3. **Exchange.** Patches light each other four times over. That's the light from the second bounce on. In a white room it is most of it.
4. **Gather.** One pixel of sixteen adds up the light from all patches that it sees. The part of a patch's light that arrives is `cos · cos · A / (π d² + A)`, which stays finite right next to the patch.
5. **Apply.** Every pixel takes the light of its neighbors on the same surface and turns it to its own normal (the same slope `G` as in detailed bounced light). Where no neighbor fits, at thin things and edges, it asks every fourth patch directly.

The sum goes on top of the ambient light and the reflections that SDFGI or detailed bounced light made. Those leave the light out: SDFGI's voxels don't get it, and rays that end where a spell shines don't take their color from the last frame.

The same scene gives the same numbers in every frame. A flying fireball lights the hall exactly as one that hangs at the same place, bit for bit.

## Details that took time

- **What the light can't see.** The back of a pillar has no patch, but it passes light on. Without it, shaded places had half of their light. Now the gap between what a place sees in patches and a full view is filled with the average light that patches pass on. Places that see few patches at all get little of that, because they are probably in another room.
- **No sharp bends in formulas.** The first version of that filling stopped at a hard limit, and light rippled over the floor when the fireball moved slowly. Any `min()` that depends on a sum over patches shows up as shimmer.
- **Voxels stand out.** A ray ends one cell before the middle of a voxel. Patches are moved back by that cell. View rays go on to just inside the voxel's face (-0.35 cells). At -0.5, light came through thin walls at an angle, where voxels only touch at their edges.
- **Light along the foot of a wall.** Seen from a patch 5 m away, a place just behind a wall and the wall itself are at the same distance. So each place also looks around by itself, in 16 directions up to 2 m. That took the light behind a 4 cm wall to a ninth.
- **A spell that hits a wall** ends in the wall's voxels. Its rays start in front of them. SDFGI's walls are hollow, and the nearest way out may lead into the wall, so the side with more room wins.
- **Corners.** A place at the very edge of a wall lies in the voxels of the next wall, which then hides itself. That left a row of dark spots along corners. Light is now looked for a few centimeters further out.
- **Patches on the same wall** may stand out by half a cell and would shine along it, very bright next to an impact. Patch and place have to be clearly in front of each other.
- **Fitted numbers:** what the view rays lose on open floors (a tenth, factor 1.1), how much of the gap is filled (1.3), the softness of the view test (one cell and 0.18 of the distance). Fitted in this hall, then checked from other cameras, at other places of the fireball and with the hall turned by 30 and 45 degrees.

## To rebuild it in another engine

It needs: a way to send about 65,000 rays per light and frame into a rough model of the scene that also knows surface colors, and the depth and normals of the picture. With hardware ray tracing, step 2 can use real geometry. Everything else is plain sums over lists.

Cost grows with the number of rays, not of walls or things: 256 + 256 x 256 rays, 4 x 256² exchanges and (pixels / 16) x 256 sums for one light. Several lights share 384 rays (`rays`), so four cost about one and a half times as much as one.

## Limits

- Moving things and people receive this light, but neither block nor color it. SDFGI doesn't know them.
- See-through things, fog and smoke don't get it. They keep the light that comes straight from the spell.
- Mirror images are blurry: a polished floor shows a soft glow of the lit wall, not its outline. Traced reflections aren't affected.
- Surfaces are as coarse as SDFGI's voxels (10 cm near the camera by default), and dull.
- In 4 cm walls at an angle a little light still gets through, about a fiftieth of the hall's.
- While a fireball creeps along at 3 m/s, shaded walls change by about half a brightness step of 255 more than they should from frame to frame, near edges of pillars by more. More `rays` help.
- Far from the camera, where voxels are 20 cm and more, a thin dark line can stay along the edge between wall and ceiling.
- SDFGI has to be on. Forward+ only. Area lights and VR are not done.

## Sources

| Idea | From |
| --- | --- |
| Small lights on the walls in place of bounced light | Keller, [Instant Radiosity](https://doi.org/10.1145/258734.258769), 1997 |
| A small, coarse shadow map for each of them | Ritschel and others, [Imperfect Shadow Maps](https://doi.org/10.1145/1409060.1409082), 2008 |
| Patches that exchange light | Goral and others, [Modeling the Interaction of Light Between Diffuse Surfaces](https://doi.org/10.1145/800031.808601), 1984 |
| How much light a round patch sends to a point | Wallace, Elmquist and Haines, [A Ray Tracing Algorithm for Progressive Radiosity](https://doi.org/10.1145/74333.74366), 1989 |
| Rays through distance fields | Godot's SDFGI (MIT) |

Filling the gap of unseen surfaces, the view from the place itself and the way around the average of detailed bounced light were worked out here. All code was written here. **Unreal's source was not opened.**
