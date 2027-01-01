# Reflections of area lights at the right angle

`rendering/mathdot/correct_area_light_angles`, off by default. Forward+ only. From Dots' study of the area light table.

The table that Godot uses for the reflections of `AreaLight3D` has rows spaced by `sqrt(1 - cos(angle))`. The shader reads it as if they were spaced by the angle. So it takes the shape of a reflection for a view up to about 4 degrees off, which makes reflections on floors too short and too dark. The spacing was read out of the shipped table itself: row 32 holds 42.1 degrees, as the square root says, not 45.7.

| Compared with 2,048 mirror directions per pixel, no table, roughness 0.1 to 0.7 | Off on average | Brightness near the lamp | Far from it |
| --- | --- | --- | --- |
| Switch off | 36 % | 0.97 | 0.40 |
| Switch on | 21 % | 0.96 | 0.62 |

What remains is a reflection that is too dark far from the lamp. That is the table's own fit, not the shader: the same formula worked out outside the engine gives the same values. A better table would be needed.

**The bright left end in older pictures was a fault of this check.** Its lamp was 2.1 times as strong as the reference's (Godot's lamp gives 2 pi times its energy, the reference 3), so the smoothest strip looked too bright next to the reference, and white near the lamp. Now both lamps are equal. The first version fitted one brightness for the whole picture instead, and reported 46 % and 25 %.

`case=hall` shows it in a room: three windows of colored light reach further along the tiles.

- Off gives exactly the picture of the engine without this change (Vulkan, strips).
- Direct3D 12 and Vulkan agree: at most 1 of 255 apart on the PC's graphics card, and the same distance from the reference (46 % and 25 %, measured with the first version of the check).
- Cost: none that could be measured. A square root replaces an arc cosine.

| 1080p, ms per frame | Off | On |
| --- | --- | --- |
| Direct3D 12, hall | 0.984 | 0.969 |
| Direct3D 12, strips | 0.607 | 0.605 |
| Vulkan, strips | 0.614 | 0.609 |

Timed in one test build together with other open branches, while other programs used the PC, so differences under 0.05 ms mean nothing. The hall on Vulkan jumped between 1.0 and 1.2 ms in both states and says nothing.

- The Mobile and Compatibility renderers and the lightmapper have the same line and stay as they are.

`python run.py path/to/engine` repeats all of it in under a minute.
