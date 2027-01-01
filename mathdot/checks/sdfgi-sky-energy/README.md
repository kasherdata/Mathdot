# Sky energy in SDFGI

`rendering/global_illumination/sdfgi/mathdot_correct_sky_energy` (off by default, restart needed) makes the sky light that SDFGI reads follow `Environment.background_energy_multiplier`.

**The fault:** the radiance map of the sky is drawn with the multiplier already in it, and SDFGI multiplies by it again. The map is also not drawn again when only the multiplier changes. So SDFGI's sky light carries the multiplier the map happened to be drawn with. If that was 0, it stays black.

**The repair:** the sky remembers the brightness in the level that SDFGI reads, and SDFGI multiplies only by the change since then. The map is drawn again only if it is more than 100 times too dark. Shared skies work, because the wanted brightness is set for each environment as it is rendered.

**The check:** `sky_energy.gd` shows a white panel lit only by SDFGI under a constant sky of 0.4 and changes the multiplier every 90 frames. The panel should show 0.4 times the multiplier. Both runs also had `mathdot_correct_directions` on. Measured on a Radeon RX 9060 XT:

| Multiplier | 0 at the start, off | 0 at the start, on | 0.5 at the start, off | 0.5 at the start, on |
| --- | --- | --- | --- | --- |
| at the start | 0 | 0 | 0.0997 | 0.2013 |
| 1 | 0 | 0.4023 | 0.2013 | 0.4023 |
| 0.25 | 0 | 0.0997 | 0.0496 | 0.0997 |
| 0.5 | 0 | 0.2013 | 0.0997 | 0.2013 |
| 2 | 0 | 0.8057 | 0.4023 | 0.8057 |
| 1 | 0 | 0.4023 | 0.2013 | 0.4023 |

The runs from 0 gave the same numbers with Direct3D 12 and Vulkan, and with and without `texture_array_reflections`. The runs from 0.5 used Direct3D 12 only.

**Not covered:** the volumetric fog's own sky light, and physical light units with changing camera exposure.
