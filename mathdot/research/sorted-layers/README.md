# Sorted layers: how it works

Everything see-through is stored for each pixel, sorted, and laid over the picture. [How to use it, and how close it is](../../checks/sorted-layers/README.md).

## Why not the option that was there

`Order Independent` keeps a few sums for each pixel and guesses the order from them. It is good for many thin layers of smoke. It can't do a sharp pane in front of a bright spell, it has no adding blend, and nothing it draws can be seen in the screen texture. Here the layers themselves are kept.

## Storing

Each see-through pixel that is drawn writes 24 bytes to a buffer: a pointer to the layer that was stored before it at this pixel, its near and far depth, its light, how much it covers in each color, and its motion. The pixel's own pointer then points to it. That is the linked list of Yang and others. All of Godot's blends but subtract come down to light plus cover:

| Blend | Light | Cover |
| --- | --- | --- |
| Mix | color x alpha | alpha |
| Add | color x alpha | 0 |
| Multiply | 0 | 1 - color |
| Premultiplied | color | alpha |

If the buffer is full, the pixel is blended as usual.

With MSAA, a triangle that fills a part `p` of a pixel covers `1 - (1 - alpha)^p`, so that two halves of a cloud's box make the same as one whole.

## Sorting

A compute pass reads each pixel's layers, sorts up to 32 and lays them over the picture from back to front.

A cloud isn't a layer, it has depth. It stores where it begins and ends. A pane inside gets the part of the cloud in front of it over it, and the rest behind it: a part `t` of a cloud with cover `a` covers `1 - (1 - a)^t`. This holds for evenly thick clouds and is close for others. Up to four clouds can share a pixel; where they overlap, they are mixed. A fifth counts as a flat layer at its middle.

## Glass that bends the view

It reads a copy of the picture, and smoke wasn't in that copy. Now:

1. Such surfaces are sorted into groups from far to near. Surfaces that don't overlap in the picture share a group.
2. For each group its depth is drawn alone.
3. A compute pass writes the copy of the picture with every layer behind that depth.
4. The glass is drawn, reads that copy, and is stored as a layer itself, so that nearer things cover it.

## Motion

The velocity buffer has one motion for each pixel, and it was that of the wall behind. The brightest layer isn't a good rule: it was slightly worse on average, because a faint even glow in front of bricks took the bricks' motion away. What smears is detail. So the sort also writes how much light came from the layers and how much from behind, and a second pass compares how much each of them varies in 5 x 5 pixels. The one with more detail gives the motion.

Detailed bounced light finds its old samples by motion too, and it belongs to the solid surface. It keeps its own copy.

`MathdotFire3D` keeps the speed of its gas, and its light picks the place in the cloud.

## Sources

- Loren Carpenter, *The A-buffer, an antialiased hidden surface method*, SIGGRAPH 1984. [doi:10.1145/800031.808585](https://doi.org/10.1145/800031.808585). A list of pieces for each pixel.
- Jason C. Yang, Justin Hensley, Holger Grün and Nicolas Thibieroz, *Real-Time Concurrent Linked List Construction on the GPU*, Computer Graphics Forum 29(4), 2010. [doi:10.1111/j.1467-8659.2010.01725.x](https://doi.org/10.1111/j.1467-8659.2010.01725.x). Building these lists on a graphics card.
- Thomas Porter and Tom Duff, *Compositing Digital Images*, SIGGRAPH 1984. [doi:10.1145/800031.808606](https://doi.org/10.1145/800031.808606). Laying pictures over each other.

Layers with depth, the groups of bending glass and the choice of the motion were worked out here. No code from any of them, and Unreal's source was not opened.
