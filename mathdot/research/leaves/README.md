# Light through leaves: how it works

No Unreal source was opened, and the code was written from the ideas below.

1. **Two sides.** A thin leaf sends part of the light back, and lets part of it through to the other side, evenly in all directions. So the side away from the light gets `through × cos(angle)`, and the side facing it gets nothing extra. Godot's backlight adds light to both.
2. **The way through the treetop.** The sun's shadow map knows where its light first hit something. The distance from there to a leaf says how much foliage lies between. Six places around the pixel are asked. Under 2 to 6 cm, that something is the leaf itself, so two-sided models don't shade themselves. Beyond, the light has the color of a leaf and falls off with the distance, as in fog.
3. **Either side.** Light that has come through other leaves lights both sides of the next one.
4. **From all around**, a fifth of the sky's light also comes through from the other side. That number was fitted to the path tracer.
5. **Which parts are leaves.** Where green is at least about as strong as red and blue. Bark, earth and most flowers aren't.

## Sources

- Dachsbacher and Stamminger, "Translucent shadow maps", EGSR, 2003 (distances from the shadow map).
- Green, "Real-time approximations to subsurface scattering", GPU Gems, 2004 (the same, simpler).
- Habel, Kusternig and Wimmer, "Physically based real-time translucency for leaves", EGSR, 2007 (evenly spread light on the other side is close to measured leaves).

These are cited from memory of the papers; their ideas were used, not their code.

Of the leaf studies on the `review/grumbus-*` branches, two points agree with what was found here: one leaf is well described by a simple rule, and counting only straight light through many leaves is too dark. So the light that got through keeps lighting both sides. Their exact ray tests against each leaf aren't used.

## Next, if it's worth it

- The distances for lamps with shadow maps.
- Green light on the ground below a tree.
- Shade between leaves that doesn't depend on SSAO.
