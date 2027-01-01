# Harbor shared showcase — first ordinary baseline, IN PROGRESS

This is the shared fifth-list test place, not a new renderer or a claim the earlier prototypes are finished. Godot already supplies standard textured PBR, triplanar mapping, meshes, humanoid skinning, lights and cameras; this baseline uses them. No Dots feature enabled, no reserved files altered. Later repair stages must use these same cameras, source geometry and lighting with one feature enabled at a time.

## Contents and fixed comparisons

Original scene layout: small stone-paved quay and timber/stone houses, tavern front/sign/lanterns, wooden docks, ordinary height-grid hill and arched ruin, enclosed cellar with beams/barrels/tables. Seven genuine public scanned prop sets, six genuine PBR material sets, and one MIT public clothed 80-bone humanoid with facial morphs. Geometry is ordinary authored primitives plus source scans, so it may still look artificial; inspect actual pictures and improve the art before claiming photorealism. The water is an ordinary flat standard material, not a new water effect. Room uses real local OmniLight3D lights, three outside sun states. No custom emission acting as sunlight. Window emission at night is intentionally the ordinary comparison baseline.

Capture fixed 960×540 views: street and ruin14m, tavern close3.2m, arch close3.6m, all three times (noon, low sun, night); one lamp-lit cellar3.2m, face1.8m and harbor quay14m low-sun. 15 genuine Forward+ stills. No motion or module-specific visual acceptance yet. Subsequent stage will compare each module and motion, never infer looks from headless tests.

Photo references (links only, not downloaded/copied into assets): [Bryggen real harbor](https://whc.unesco.org/document/199840#page=1), [UNESCO Bryggen historic waterfront](https://whc.unesco.org/en/list/59/), [Stokesay timber gatehouse photographs](https://www.english-heritage.org.uk/visit/places/stokesay-castle/things-to-do/), [Dryburgh Abbey masonry ruin](https://www.historicenvironment.scot/visit/all/dryburgh-abbey/), [Loch Doon stone arch closeup](https://www.historicenvironment.scot/visit/all/loch-doon-castle/), [Old Wardour vaulted wine cellar](https://www.english-heritage.org.uk/visit/places/old-wardour-castle/things-to-do/). Architecture is an original fictional synthesis, not a restoration or historical claim.

## Exact public inputs and licenses

`polyhaven_assets.json` lists each of the 74 CC0 files, exact public source link, URL, length, MD5 and SHA256, verified on actual downloaded bytes, collectively 92,927,822 bytes. Source [Poly Haven CC0 license](https://polyhaven.com/license); individual asset pages linked in the manifest. Models wooden_barrels_01, wooden_crate_01, wooden_lantern_01, wooden_stool_02, wooden_table_02, boulder_01, coast_land_rocks_02; material textures cobblestone_floor_01, wood_inlaid_stone_wall, wood_plank_wall, clay_roof_tiles_02, rough_plaster_brick_04, rock_3. Original images are not modified.

Microsoft Rocketbox avatar, [pinned public source 0943055db6ec570bcef9f2c8b41c9e5467c808f9](https://github.com/microsoft/Microsoft-Rocketbox/tree/0943055db6ec570bcef9f2c8b41c9e5467c808f9), `Assets/Avatars/Adults/Female_Adult_15`. README explicitly licenses avatar library under MIT. Include full `ROCKETBOX_LICENSE.md`, copyright 2020 Microsoft. The exact 2 FBX + seven original TGA file paths, sizes and Git blob SHA are in `fetch_rocketbox.py`; generated provenance manifest contains verified SHA256. Reference [Gonzalez-Franco et al., 2020](https://doi.org/10.3389/frvir.2020.561558). Derivative generated from facial FBX; source 5373 verts, 80 joints, 176 shape keys incl basis; GLB split vertices6535,175 morph targets. 1K color JPEG plus lossless PNG normal/alpha, source specular maps not treated as roughness, ordinary roughness .6, source animation deliberately not exported. Original FBX action keyed centimetre-scale armature; clear that action before applying only armature object scale. Actual Blender4.3.2 evaluated rest positions changed <0.131mm, rest bones <1e-14m; stock Godot 4.8 skin bind recalc of 6535 weighted vertices world rest AABB position(-.608611,-.000381,-.248007) size(1.217222,1.738995,.370123)m, not the misplaced undeformed mesh AABB. Showcase custom conservative 0.65m padding. Correct derivative local GLB23,244,896 bytes SHA256 1f40434cadc2650d5fb92ed781999a8d65db6a84bf7c04cb7d1b4dd2ff108577; runner Blender version may change bytes, so log the actual derivative hash and renderer images. Final actual source+derived asset set116,172,718 bytes (<150MB including all props/textures and derivative; raw source staging not part of runtime). No proprietary Unreal or Asad assets. No external images embedded besides licensed source assets. Original layout and code belong to project.

Assets are reproducibly materialized via direct official public URLs and verified exact hashes rather than putting 116MB binary data into engine Git history. `assets/` and raw source staging are ignored. A pull contains all code/manifests/licenses; run materialization once in a suitable environment. Local source conversion requires Blender and Pillow; no paid service.

## Run

```sh
cd modules/mathdot_dots_showcase/demo
python3 fetch_public_assets.py
mathdot --headless --path . -- --check
mathdot --headless --path . --script res://verify_avatar.gd -- "$PWD/assets/avatar/rocketbox_f018.glb"
DOTS_ARTIFACT_DIR=/absolute/output mathdot --path . --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 -- --capture
```

Actual local **stock headless** baseline constructed 181 ordinary geometry instances plus all eight real model kinds (coast rock1/boulders8/lanterns9/barrel groups3/crates4/tables2/stools3/avatar1), missing=[], 80 bones and175 morphs. This is not a native Mathdot render. Hosted CI will build the real combined engine, repeat full suite, run actual asset checks and capture via Forward+ software Vulkan. Not measured GPU performance, Windows/D3D12 acceptance, motion or side-by-side actual module effect. No completed realism claim until actual pictures inspected and repaired.
