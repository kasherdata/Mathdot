# Reflections of area lights at the right angle

`rendering/mathdot/correct_area_light_angles`, off by default. Forward+ only. From Dots' study of the area light table.

The table that Godot uses for the reflections of `AreaLight3D` has rows spaced by `sqrt(1 - cos(angle))`. The shader reads it as if they were spaced by the angle. So it takes the shape of a reflection for a view up to about 4 degrees off, which makes reflections on floors too short and too dark. The spacing was read out of the shipped table itself: row 32 holds 42.1 degrees, as the square root says, not 45.7.

| Compared with 2,048 mirror directions per pixel, no table, roughness 0.1 to 0.7 | Off on average |
| --- | --- |
| Switch off | 46 % |
| Switch on | 25 % |

One brightness for the whole picture was fitted, because the lamp has another unit. With the switch, the ratio between both stays nearly even along the floor (0.75 to 0.85 at most places, before 0.7 to 1.3). What remains is mostly a brightness step close to the lamp. It wasn't looked into.

`case=hall` shows it in a room: three windows of colored light reach further along the tiles.

- Off gives exactly the picture of the engine without this change (Vulkan, strips).
- Cost: a square root instead of an arc cosine. **Not timed on a graphics card. Direct3D 12 not tried.**
- The Mobile and Compatibility renderers and the lightmapper have the same line and stay as they are.

`python run.py path/to/engine` repeats all of it in under a minute.
