# Mathdot Natural Ground — tested decorative authoring prototype

A portable, opt-in Godot 4.8 GDScript editor addon creating a small heightfield, terrain material weights, deterministic varied rocks and a decorative ruin panel. Only original synthetic scenery; no arbitrary building simulation or structural engineering. No shared renderer or game source edits, no runtime update script. Two combined meshes (terrain and static decorative stones) after authoring; optional terrain collision, off by default. Native gameplay performance and graphical integration not tested.

## Use
Copy demo/addons/mathdot_natural_ground into a disposable project. Enable the plugin, select a Node3D, Project > Tools > Mathdot: add decorative terrain baker. Choose seed, 9–129 grid resolution, 16–100 m extent, 0–120 erosion iterations, optional source heightmap (red channel, 3 m height; source unchanged), intact/ruin panel, contact blending and optional terrain collision. Additional local X/Z rectangular contact footprints can mask existing walls, rock bases and roots. Bake generates two owned meshes; Clear removes only tagged own children. Add tool has editor undo; bake/clear undo and actual editor click await native verification. Generation is synchronous offline and conservatively bounded.

The mask output is RGBA = soil, gravel, plant/grass weights, flow accumulation. The display uses vertex colors for the diagnostic; a real game should use the mask to blend its own soil/gravel/plant textures and physically based materials. This is not a new runtime shader. The erosion model has closed boundaries, local downhill water flux, carried sediment, bounded soil removal, sediment deposition and water evaporation; it is a stylized heightfield authoring approximation, not a verified hydrology solver. Quantized masks may have small rounding errors.

The ruin demo is an authored rectangular 12×6-course wall panel with a deterministic broken skyline and a low opening. No unsupported upper block remains after removing rows; decorative rubble is scattered at bounded sizes with distance reservations and terrain-contact sampling, not a physical demolition. The stratified cliff and unique rock mesh generator add color and variation, and the terrain soil/gravel fraction blends toward modeled or explicitly authored footprints. Arbitrary input meshes/buildings, overhangs/caves, automatic roots, imported level terrain stitching, full contact-surface collision, and true weathering of game assets are **not** implemented. Existing physical wall tools are untouched.

```sh
godot --headless --path demo -s res://test_ground.gd
godot --headless --path demo -s res://test_author.gd
godot --path demo --rendering-method forward_plus
godot --headless --path demo -- --export
blender -b -t 4 -P demo/render_comparison.py
python demo/make_comparison.py
```

## Actual reference evidence
Stock Godot 4.8 headless: 109,650 checks, zero failures, six seeded 25×25/49×49 heightfield cases, solid-sum residual max 3.87e-12 and water accounting residual max 4.23e-9 (grid-height units, not real-world volume). Max height change 0.234 m; tested masks normalize, terrain triangle winding and sampled height, deterministic results, 232 distinct local decorative cliff/rubble mesh fingerprints, 178 rubble placements with no reserved planar circle overlap, no unsupported top-course blocks or sampled floating rock roots. Contact grass weight reduced by up to 0.491. These are sampled synthetic tests, not a guarantee over arbitrary terrains or actual whole-mesh collisions. Separate 12 node/serialization checks pass: input image preserved, two combined meshes, generated packed scene saved/reloaded and oversized grid refused.

The 65×65, 16 m demo uses 70 erosion iterations, max terrain change 0.1115 m, solid residual 1.14e-11, water residual -1.15e-8. 80 pieces (32 missing wall stones in design; one rubble placement omitted by spacing), 12,556 triangles across two meshes. Ordinary ruin and new method use identical eroded terrain geometry, identical stone count and triangle count, and identical rubble positions; ordinary has repeated geometry and no contact footprint blend. Intact baseline has 81 pieces and 12,953 triangles. Generated height sample and mask data are repeatable. 

**Visual verdict:** actual Godot meshes exported and rendered in Blender Cycles CPU, 640×440 each, 28 samples. `visual/overview.jpg` and `visual/contact.jpg` compare intact, ordinary ruin and blended/unique meshes. `visual/terrain_mask_rgba.png` contains the real weights/flow. The blended brown/green transition reduces the abrupt grassy edge and variation breaks identical rubble silhouettes, while the ordinary block wall already looks similar. The result is deliberately low-poly, not photoreal; some cliff silhouettes are still angular and model contacts visible. Stronger proof against textured real game assets and native lighting is needed before promoting this as a fidelity gain. No native Godot screenshot, GPU performance, actual editor click, full game scene acceptance, or Windows/D3D12 validation.

Mathematical background (not copied implementation): Mei, Decaudin and Hu, [Fast Hydraulic Erosion Simulation and Visualization on GPU (2007)](https://doi.org/10.1109/PG.2007.15). This small offline cellular authoring method is deliberately simpler than their shallow-water model.
