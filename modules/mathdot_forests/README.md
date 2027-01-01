# Mathdot Forest authoring — fourth work list, order 10

**Native Forward+ images and a linked-engine run were not available in this cloud session.** The evidence below is a CPU raster of the exact generated triangles, not a Godot screenshot. Native C++ was compiled and archived; Godot 4.8 stock headless loaded actual meshes from the same core generator and ordinary resource APIs. This is a reviewable editor tree builder, not a claim to equal real woodland photography.

## Use

Build Mathdot with this additive module enabled. Add **MathdotForestTree3D** (inherits MeshInstance3D). Select a species (oak, cypress, palm, olive, pine, dead tree, bush), seed, and nominal height from 0.5 to 30 m. Tick the momentary **bake_now** Inspector checkbox or call `bake()` while the node is in a scene. Save the scene. The node does not generate geometry on enter or run an editor bake every frame; no node means no scene or CPU/render cost. The bake makes new resources so an existing shared copy is not silently changed. Generate a library of individual variations once and duplicate them for forest placement. Mesh and two foliage indexed LODs are ordinary ArrayMesh resources; the dead tree is already low-poly and does not get redundant leaf LODs.

The original authoring algorithm uses continuous tapered branch rings, a seeded golden-angle growth order, species-specific trunk/crown envelope, repeated branch hierarchy, near-ground tapering roots, compound palm fronds, narrow needles and broad leaf outlines. Leaf-bearing twigs connect foliage to the branch, not detached clouds of cards. All geometry is original, not imported from another engine or game. The planar ground assumption is explicit: use the tree origin at ground level. Root mesh does not analyze uneven terrain, author collision, or solve botanical growth competition. Heights are nominal, not exact AABB heights.

The shader adds bounded height-scaled trunk/branch/foliage sway; leaf IDs provide stable removal and repeatable approximate fine flutter. `wind_strength=0` disables ordinary sway. `shake(0.8, 0.15)` gives a damped visual hit, removes another fraction of leaves and spawns up to 60 approximate GPU falling leaves on living trees. It does not change the game collision or physically detach exact leaf triangles. This is isolated from the existing MathdotTreeSway and leaf translucence work; no engine-wide shaders, rendering paths, games, or other modules touched. Reuse existing authoring trees/shaders instead where appropriate. No idle per-tree _process; only shaking trees get transient uniform updates. All heavy mesh/atlas generation is synchronous editor work; batch off-hours rather than call from gameplay.

### Distant pictures: HOLD by default

**Picture enabled defaults OFF**, because independently measured held-out silhouettes fail the invisible-transition requirement. Selecting it and rebaking generates one 24-view colour atlas and one object-normal atlas (8 azimuths × 3 elevations, 0°,35°,70°), ordinary square camera-facing mesh, normal-transform lighting, and a complementary screen-door geometry/picture transition over 90–110 m. The atlas is generated from the exact mesh, not a predesigned silhouette. At 96² per view the pair occupies 1,769,472 raw RGBA8 bytes before texture compression and bookkeeping; 256² is 12.58 MB. No mipmaps to avoid atlas bleed; aliasing at extreme distance is unresolved. Normal directions allow distant dynamic light colour/direction but do not reconstruct volume, transmission, foliage self-shadow, shadow casting or canopy changes. Card shadows disabled. The atlas does not represent leaf loss or large shake. Elevation outside the authored range clamps. Perspective, cutout edge/band thresholds, time variation, lighting details and D3D12/Vulkan performance are untested.

A 64×64 CPU reference at bin centres vs half-bin azimuth and elevation offsets yielded mean silhouette intersection-over-union **0.5539**, worst **0.2335** (dead trees), across 168 views. Thin branches fail most clearly. This forbids calling the card switch invisible; later work must compare GPU screenshots at game scale against ordinary authored foliage and possibly improve atlas resolution/directional blending. Geometry-only LODs use retained leaf samples expanded about their individual leaf anchors to approximate coverage; they can still pop, especially in thin foliage. No automatic production acceptance or speed claim.

## What was actually looked at

The five seeds each are shown at **14 m camera-to-target distance** using 45° FOV, matching the intended overhead gameplay scale approximately. CPU renderer uses perspective depth-tested triangles, vertex colours/normals and simple directional lighting. Native shader materials, ambient occlusion, texture filtering, shadow casting and physical GPU output are not represented. Photos were examined in public sources below but neither copied into the repo nor treated as training data. Compared to real trees: oak should have broad rounded lobes and darker inner crown; cypress needs a coherent narrow column; palms need a distinct crown of curved pinnate fronds and a textured trunk; olive foliage should be gray-green; pine branches should spread in tiers; dead snag silhouette should be irregular and broken. The first render had conspicuously star-like exposed roots, thin palm crowns, floating foliage and seams in the angled olive trunk. The final uses buried root endpoints, denser compound fronds, connected leaf-bearing twigs, a variable crown and shared continuous trunk rings. I looked at both 14 m and root/leaf close-ups, plus the film snapshots; the final is still procedural/stylized, especially bark, sparse olive/pine details, palm leaf-base scars, leaf shape, and branch joints. It is **not** photorealism and should not replace quality hand-authored trees unconditionally. No game assets were available or used for a same-scene comparator.

![Thirty-five seeded species variants at 14 m, CPU raster](visual/variants.jpg)

![Close-up root and leaf geometry, CPU raster](visual/detail.jpg)

![Selected frames from wind and hit/leaf-removal animation, CPU raster](visual/motion-timeline.jpg)

[Four-second CPU motion film, original exact core geometry](visual/wind.mp4) (leaf removal shown; GPU falling-particle effect is not rendered here). [Actual baked colour atlas examples](visual/directional-atlases.jpg).

## Reproduce

From this module folder, use a Linux C++17 compiler in the cloud:
```sh
g++ -O2 -std=c++17 tests/core_test.cpp -o /tmp/md_forest_core
/tmp/md_forest_core
g++ -O2 -std=c++17 tests/impostor_gate.cpp -o /tmp/md_forest_gate
/tmp/md_forest_gate
mkdir -p /tmp/md_forest_fixture /tmp/md_forest_film
g++ -O2 -std=c++17 tests/export_fixture.cpp -o /tmp/md_forest_fixture_export
/tmp/md_forest_fixture_export /tmp/md_forest_fixture
godot --headless --path demo --script test_stock.gd -- /tmp/md_forest_fixture
g++ -O2 -std=c++17 visual/render.cpp -o /tmp/md_forest_render
/tmp/md_forest_render /tmp/md_forest_film
```
Stock replay builds actual ArrayMesh resources and serialized indexed LOD metadata, atlas ImageTextures, scaled instances, alternating 180° rotations, multiple surfaces, and 50 shared node instances plus 50 card children from seven exact core meshes. The native baker deduplicates exact vertex attributes, so stock replay uses the same source triangles/LOD geometry rather than identical packed vertex serialization. Parsing the demo scripts with official 4.8 succeeded. A built Mathdot binary with the module is required for real native acceptance:
```sh
mathdot --headless --path demo --script test_native.gd
mathdot --path demo --rendering-method forward_plus --rendering-driver vulkan
```
The visible demo makes five seeds of every species and 15 resource-sharing copies; it explicitly enables the experimental pictures and moves the camera towards the transition. At two seconds it shakes five trees and removes 20% of leaves. D3D12 and Vulkan screenshots/visual comparisons should include 14m, close-ups, motion, wind, scaled objects, shadow, 90–110m transitions and adjacent azimuth bins. No owner's PC was used; no virtual display workaround was attempted.

## Measured gates

- [Core log](tests/core.log): 15,300,254 assertions across 35 trees (5 distinct repeatable seeds for each kind), finite/unit normal checks, enclosing radius, below-ground endpoints, ordered LOD membership, 24 direction atlases per species, pixel-boundary guards, decoded normals and invalid input refusals. Total 3,790,908 source triangles for all 35 variants. The broadleaf meshes can be heavy; the native exact-attribute dedup reduces vertex storage but does not reduce source triangles. Offline build time is several seconds. No claim that 50 LOD0 trees are cheap on GPU.
- [Stock fixture](tests/stock.log): 127 checks, zero failures; 50 tree instances plus 50 card children and actual shared indexed LOD meshes. Resource imports 7.602 s; headless frame loop mean 7.776 ms, including idle engine frame pacing. This is **not** renderer CPU overhead or evidence of a <1 ms gameplay budget. No measured native-frame delta; measure baseline and enabled 50-tree scene on real hardware. Shader-only idle design is the intended zero update cost.
- [Impostor gate](tests/impostor.log): mean 0.5539 / worst 0.2335 silhouette IoU, 168 halfway views; keep optional pictures off. 
- Native module translation units compiled and archived without diagnostics against available Godot 4.8 engine headers. Native linked runtime, actual shader compile, frame timings, GPU leaf fall, Windows D3D12/Vulkan and visual continuity are **not verified**.
- Class doc XML validates against engine schema. No existing module/renderer paths modified.

## Sources and licensing

Independent original implementation, MIT-compatible with Godot. No vendored source code, asset, external texture, reference photo, Unreal/game code or model. References for morphology and general algorithms only:
- Prusinkiewicz & Lindenmayer, *The Algorithmic Beauty of Plants* (1990), chapter 3: tree branching and developmental architecture, DOI [10.1007/978-1-4613-8476-2](https://doi.org/10.1007/978-1-4613-8476-2). No figures, code, or text reproduced.
- Habel et al., *Physically Guided Animation of Trees* (2009), [primary paper](https://www.cg.tuwien.ac.at/research/publications/2009/Habel_09_PGT/Habel_09_PGT-draft.pdf), general hierarchical-motion background; this module uses simpler shader sway, not their solver.
- Oak: [Trees and Shrubs Online, Quercus robur](https://www.treesandshrubsonline.org/articles/quercus/quercus-robur/); [photographic specimen](https://www.rootsplants.co.uk/products/english-oak-tree-quercus-robur).
- Cypress: [real tall cypress specimen](https://www.viajesapie.com/blog/cipres-cupressus-sempervirens).
- Pine: [University of Trieste botanical photo](https://dryades.units.it/dolomitifriulane/index.php?id=156&num=2912&procedure=taxon_page).
- Palm: [Kew, date-palm history including real crown photo](https://www.kew.org/read-and-watch/date-palm-history).
- Olive: [photographed Olea europaea](https://www.ohplants.com/?lang=en&portfolio=olea-europaea-2).
- Dead tree: [PRIMAKLIMA natural forest photo](https://www.primaklima.org/was-wir-tun/unsere-projekte/naturnahe-waldentwicklung/wildnis-in-deutschland).

Photos viewed only, not redistributed; no rights/license to use them as assets asserted. No NOTICE change needed. Review branch only.
