# Worn ground

Works out where people walk in a level and gives a map of how worn the ground is. It runs once per level, on the processor. How it works: [novel-math-2026-12-31](../../research/novel-math-2026-12-31/README.md). Tried on made-up villages and on one real one, 70 x 70 m, which took 21 seconds.

    pip install numpy scipy pillow
    python worn_ground.py example.json out

## The level file

Meters, seen from above, `x` and `z` as in the engine.

| Entry | Meaning |
| --- | --- |
| `origin`, `size` | Corner with the smallest x and z, and the width in x and z |
| `places` | Where people walk to: doors, wells, stalls, stairs, and each road where it leaves the map. `weight` says how busy, 1 to 5. A door's point goes about half a meter in front of it |
| `obstacles` | Walls, houses, fences, water, big props: `box` [x0, z0, x1, z1], `polygon` or `circle` [x, z, radius] |
| `walkable_png` | Instead of or besides obstacles: a picture from above, white where one can walk. Left is the smallest x, top the smallest z. A picture of the navigation mesh works |
| `easy` | Optional. Roads and paved ground that are already there, so people keep to them instead of cutting across: `line` [[x, z], [x, z], ...] with `width`, or `box`, `polygon`, `circle`. `ease` says how much less effort they take, 0 to 0.9, normally 0.5. At 0.3 people still cut some corners |
| `easy_png` | The same as a picture from above, white where the road is |
| `cell`, `wander`, `rounds` | Optional. Cell size; how far people stray, in meters (more = wider, softer trails); how often trails attract more walkers |

Leave out weights you don't know, but do add every road out. Up to about 700 x 700 cells.

In `wear_check.png`, roads are tinted blue. `wear.png` also has the wear on the roads; use it for polished stone there, and for bare earth beside them. If a level has one flat floor, leave out the lowering below.

## Using wear.png

Import it without sRGB, with mipmaps and repeat off. `placement.txt` gives the UV. In the ground's shader:

    float w = texture(wear_map, uv).r + (detail_noise - 0.5) * 0.2;
    float trampled = smoothstep(0.12, 0.37, w);
    float bare = smoothstep(0.32, 0.48, w);

- Grass: shorter and drier with `trampled`, gone with `bare`, where earth shows, a few centimeters lower.
- Stone: `trampled` lowers roughness and flattens the normal map, because feet polish stone. Dirt and moss go where `w` is low.

Use the noise that the ground already has, so the edge isn't smooth. The numbers are a first guess from one test picture.
