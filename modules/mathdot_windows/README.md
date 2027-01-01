# Mathdot windows with rooms — order 20

**Native Forward+ rendering has not run.** The available cloud display was blocked earlier; neither an alternate display nor Asad's PC was used. The pictures below are CPU evaluations of the same shader equations on **actual Godot-recorded aperture and facade meshes/transforms**, with approximate exterior lighting and screen derivatives. They are not a Godot/Vulkan/D3D12 capture. Actual GPU timing and shader/backend compilation remain acceptance gates.

One opt-in `MathdotWindow3D` node makes an opaque, exterior-only aperture appear to contain a room. No renderer/shared/prior module changes. Uses one shared ShaderMaterial; three per-instance Vector4 uniforms control dimensions, deterministic room settings, and dusk/detail/glass. No frame callbacks, room geometry, texture fetches, reflection tracing, or extra colliders. Optional shadowless OmniLight3D street glow starts at zero; use sparingly, as it is a real light and consumes the ordinary renderer budget.

## Install/use

Build the engine with this module in `modules/mathdot_windows/`. Add a MathdotWindow3D in front of the actual facade. Its default XY QuadMesh is 1.1 m × 1.45 m, local Z=0, +Z exterior. Set `reverse_face` for -Z. Custom shared ArrayMeshes may have several surfaces/LODs but every aperture vertex must be in the same local XY plane and dimensions must match `aperture_size`; frame and mullions must be separate ordinary meshes. A rotated or scaled Node3D transforms the whole virtual room and aperture together. Exterior only: no room behind a window that can be walked into. Arbitrary nonplanar walls, multi-room meshes and curved apertures are outside this implementation.

Vary seed across neighbors and set depth, dirt, detail; call `set_dusk(0..1)` from the game's clock. The demo advances dusk every quarter second, then moves a camera. If building a very large town, batch clock updates across districts; this proof uses 60 nodes. A seed produces a repeatable schedule, palette, cupboard/sideboard/bookshelf height and width, table and candle position, curtain gathering and passing silhouette. No gameplay AI is simulated. The silhouette and furnishings are procedural graphic layers, not full volumetric actors. Optional street glow is a point-light approximation, not physically traced transmitted light or bounced GI.

## Visual comparison (ordinary first)

### 14 m gameplay
![Ordinary flat emission vs virtual room, CPU evaluation, 14m](visual/14m.jpg)

### 3 m close view
![Ordinary flat emission vs virtual room, CPU evaluation, 3m](visual/3m.jpg)

### 3 m oblique view
![Oblique comparison, CPU evaluation](visual/3m-oblique.jpg)

[Moving-camera CPU film (6 selected frames)](visual/motion.gif)

Five original row houses, sixty windows, 491 recorded mesh objects, twelve windows per house. The ordinary comparison uses the same warm schedule, candle brightness modulation and same dirt overlay but no view-dependent depth. Comparing against ordinary flat emissive first shows the room direction is useful: flat panels read as bright sheets, while the virtual rooms expose a fixed wall/floor, curtains, cupboards and table as the camera changes. At 14 m, larger color blocks, light/dark variation and curtain forms remain visible; at 3 m, shelves still appear as painted planes and the candle stylized. The figures are original silhouettes, not real character animations. Refined the first pass after viewing: lowered repetition with multiple cupboard sizes/table widths, differing curtains, softened wall brightness and lifted dark facade colors. The curtain and cabin still do not approach real photographic richness. A stronger ordinary baseline for a particular landmark is an artist-painted interior photograph/impostor (stable only frontally), or ordinary full room geometry for a walk-in house.

Reference: a primary tourism photograph of [Restaurant Le Prilet's warm rustic interior behind gathered curtains](https://www.valdanniviers.ch/en/P111250/your-stay/food-and-drink/restaurant-le-prilet) (inspected its published photo with partially obscured shelves/room, curtain folds, warm luminance and dark facade). Also the [historic Edam townhouse night photographs](https://www.funda.nl/detail/koop/edam/huis-schepenmakersdijk-11/43224501/) show varied warm and less-bright panes, fixed frames and interior silhouettes. Images only judged via public source, not downloaded, copied, embedded or needed for execution. The reference has finer textiles, natural light gradation, glass reflection and realistic architecture; this demo is an original simple street, not photoreal. The stronger visual requirement is unverified until native rendering.

## Math and cost

The aperture position p is a local XY point divided by window size. Ray direction d comes from the inverse model transform and camera, also accounting for orthographic camera rays. For positive inward ray depth, candidate intersections with left/right and floor/ceiling and back planes give the first room boundary. This is the ordinary interior-mapping idea described in Joost van Dongen, [Interior Mapping, CGI 2008](https://www.proun-game.com/Oogst3D/CODING/InteriorMapping/InteriorMapping.pdf). No code/assets copied; our bounded analytic three room layers and palette are original. Fixed positions use p + d z, clip to first room wall, and vary smoothly as camera moves. Curtain and cupboard masks AA with estimated fwidth. Detail strength falls continuously at small footprints. The old-pane perturbation is bounded at 0.028 × dirt × detail in slope per axis, anchored to pane coordinates, not screen position. It bends the apparent room slightly, not actual glass refraction or reflections.

No textures or per-room meshes are needed. Default aperture is two triangles (fixture uses shared two-surface LOD quads, four triangles each at full resolution, lower two). Three vec4 uniforms = 48 bytes of user parameter payload/window before engine allocator overhead, no raw GPU memory measurement. GPU cost is fixed analytic box planes, procedural masks, sin/exp/fwidth; no claim it is faster than plain emission or real geometry at close range. A flat switch is for visual parity only, **not performance timing** because it still evaluates the interior formulas. For actual performance compare an ordinary StandardMaterial3D emissive scene with matching exposure and optional lights, then with this shader, plus 60 visible windows and large town draw count. CPU math/updating is very low, but actual rendered frame timings are pending. No new per-frame processor work absent node; no process callback even with node, except caller-driven updates.

## Measured evidence and commands

From this module folder (stock Godot needs explicit --reference; native runs without it):
```sh
g++ -O2 -std=c++17 -Wall -Wextra -Werror tests/test_core.cpp -o /tmp/windows-core
/tmp/windows-core
godot --headless --path . -s tests/test_windows.gd -- --reference
godot --headless --path . -- --reference --record
python3 tests/check_artifacts.py
OPENBLAS_NUM_THREADS=1 python3 visual/film.py
```
- Exact native core, standalone C++: **166,300/166,300** checks. 20k random first-wall rays and four shifted camera positions each, worst face error 8.88e-16, fixed-point reprojection error 2.22e-16. 60 distinct room seeds and 101-step monotone dusk each. 60 schedule arithmetic mean 0.000684 ms in isolated test, not an engine/render time.
- Actual stock Godot 4.8 headless scene and public API reference: **1,324/1,324** checks; 60 shared two-surface LOD apertures, actual transforms with ±Z/varied scale, 8 moving-camera projections each, one shared shader material, 52 lit/8 still dark at dusk .72, 491 mesh records constructed in 18.21 ms one-off wall clock; 60 explicit stock parameter writes mean 0.0176 ms across 60 updates on the cloud dummy backend (not GPU or native performance).
- Independent actual recorded aperture tests **2,760/2,760** checks: physical transform, unique styles, 21 viewpoints/aperture, fixed local feature reprojection 2e-15 calculated, maximum bounded glass displacement .0133365 normalized aperture units across the tested views. Actual recorded geometry means CPU rendering checks the authored surfaces and camera placement, not a hypothetical invented camera image. No verification across all silhouettes or GPU rasterized pixels.
- CPU comparison, complete 800×450 panels: 14m 33,567 pixels differ >8 RGB-code levels from ordinary, image RMS 10.915; 3m 92,538 / 23.379; oblique 68,529 / 16.329. These establish visibility of difference, **not** error against a photographic truth image.
- Exact main-source C++ compile both translation units and static archive passed (no diagnostics), XML schema validation. Real linked native class, actual Forward+ shader compilation, Vulkan/Direct3D12, light spill, temporal AA and GPU timing remain unrun. Native acceptance requires opening the demo from the linked build, confirming shader compilation and actual pictures at game size and close range, checking live dusk/figure motion, comparing ordinary materials, and collecting actual 60-window frame cost.

The fixture deliberately supplies no other Mathdot module, game assets or external textures/models. All code, geometry and pictures are original to this work; source code is MIT, reference photographs are links only.
