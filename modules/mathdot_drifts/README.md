# Mathdot drifts — accumulation with thickness

**No native Forward+ screenshot or linked Mathdot execution.** The cloud has no permitted graphics display; earlier Xvfb socket creation was refused. The images below are the actual headless Godot mesh arrays, evaluated by an independent CPU renderer using the vertex-displacement and normal formulas of this module. No fake GPU screenshot. Native translation units compiled warning-free, exact standalone numeric core and actual stock Godot geometry/upload tests ran.

## Use

Build Mathdot with this module enabled (native pure numeric class `MathdotDriftField`). Copy `demo/drift_surface.gd` and `demo/drift.gdshader` to a project (adjust the preload path if relocated). Attach `MathdotDriftSurface3D` to a Node3D at the lower-X/Z corner of the area, Y up and unit scale. Set source_path to a static architecture/terrain subtree, grid count and spacing, and a receiver height range. The source must include its overhead occluders, not only the selected floor. Click **Bake static support and cover** in the editor. It scans original triangle surfaces in the selected nodes' full relative transforms, including nested scaling, indexed triangles and LOD0; it never modifies source meshes, materials, LODs or scene nodes. Vertical-ray triangle hits bake the highest suitable support within the chosen Y interval and reject any cell with a higher overhead surface; use independent fields for the ground and roof/statue layers. The grid is sampled at cell centers; sufficiently thin overhangs can miss a sample, and angled/sloped terrain is terraced at cell resolution. This is a heightfield geometric approximation, not arbitrary volumetric coverage or a collision simulation.

Choose material kind and **Apply material preset** (snow/sand/ash/leaves), or set the rates manually. These presets set tint, roughness, artistic small-scale grain, angle-of-repose threshold, wind motion and maximum thickness. They are **not** measured material models: leaves use an aggregate layer, not individually simulated leaf geometry; ash/sand use aggregate thickness. Catchment gain and irregularity are explicit authored low-frequency variation (not a solved aerodynamic field). Bake again to apply catchment settings. Save the baked ordinary mesh and data as part of the scene. Enabled false by default; scenes without this node have no hooks, no work, no effect.

```gdscript
# Runtime, after authoring and loading the baked field:
$GroundDrifts.precipitation = 0.04   # local metres of thickness per simulation second
$GroundDrifts.wind = Vector2(3.0,0.6)
$GroundDrifts.start_simulation()    # one worker per field, at most one outstanding task
# Foot strike: world position on the current accumulated surface, width/radius,
# depth of compression/displacement, optional world direction, length/width aspect.
$GroundDrifts.queue_trench(foot.global_position,0.15,0.30,foot_forward,1.6)
# For an impulse on a heap use a broader radius and aspect=1.
# Stop precip, melt / blow the accumulated material:
$GroundDrifts.precipitation = 0.0
$GroundDrifts.melt = 0.03
```

One layer receives at most 64 queued stamps; extra, invalid, outside, sheltered or noncontact inputs explicitly return false/last_error. Use game-side routing to the appropriate level. Commands with no material report rejected_stamps in last_result. The layer doesn't infer footsteps, transform characters, create collision shapes, spawn weather particles, modify traction, or touch rain/ground-marks/other modules. If a layer cannot redistribute all displaced material due to lack of capacity it restores the residual to its donor cells and reports the remainder instead of deleting material. Impacts and repose-limited downhill transfer among neighboring exposed cells in a field dislodge heaps. Over a roof edge belonging to another field, transfer to the lower field is **not** implemented: separate layer routing would need a future explicitly coordinated feature. This module must not be used for structural roof load or hazard engineering.

## Numeric model

Conservative scalar volume-equivalent depth per cell, uniform density (no density/compression or phase-change thermodynamics). Precipitation only on exposed valid cells, capped thickness; report unaccepted precipitation separately. Explicit melt and exponential blow export are the only sinks. Footprint is an oriented elliptical smooth-cut with flattened center; displaced material goes to available annular cells, biased by direction, preserving volume. Flux on each cardinal neighbor uses wind advection plus downhill excess above the chosen repose slope. Donor and recipient flux limits are computed before simultaneous application, bounded to 70% donor mass and 0.20 metres of transfer per second, and no transfer into sheltered or absent cells. The finite field footprint is a closed lateral transport domain; blow export removes volume at the specified artistic rate. Conservation in physical rendered geometry is approximate: the solver ledger is on cell volume, corner interpolation and the shelter-edge taper change the rendered mesh envelope slightly. Direction, moisture, temperature and real saltation are not inferred.

Primary background: Pomeroy, Gray & Landine, [The Prairie Blowing Snow Model](https://doi.org/10.1016/0022-1694(93)90171-5), Journal of Hydrology 1993, and Thiis & Gjessing, [Large-scale measurements of snowdrifts around flat-roofed and single-pitch-roofed buildings](https://doi.org/10.1016/S0165-232X(99)00021-X), Cold Regions Science and Technology 1999. These motivate wind-dependent transport and building shape importance; implementation is an independently authored conservative arcade approximation, not either physical model or their code. Original synthetic scene geometry only; no external photo, asset or code committed.

Heavy work: bake in editor; immutable numeric grid/depth/options and copied stamps passed to WorkerThreadPool, native code no scene/render access on worker. One job in flight, normalized simulation tick <=0.25s, no catch-up explosion; under load the simulation slows instead of blocking. The worker prepares float texture bytes; completed result publication rotates two reused ImageTextures, interpolates vertices continuously over the configured tick, and never waits on an unfinished job during a process frame. Empty dry fields skip worker submissions while enabled. Stopping disables polling after the existing bounded job; destruction joins one bounded task. If stopping discards an uncommitted result, report it. There is no guarantee of runtime frame budget until native real renderer profiling. Publication's CPU image allocation/texture update can still stall on a real driver.

Mesh geometry: actual baked triangulated top caps, side thickness at field edges and step edges; UV grid corners sample adjacent compatible exposed depth values. At ground-level sheltered edges, depth tapers to zero at the exact sampled boundary, while no geometry is generated over covered cells. Shader displaces real vertices, sets smoothed normals from adjacent corner heights, disallows invisible zero-depth fragments, and fades tiny surface grain smoothly at 8–20m. The displaced box bound allows up to 2m thickness. No geometric LOD simplification here; use authored lower-resolution fields for distant areas whose cover detail permits it. No camera-time geometry swapping or popping. Shader source remains opt-in ShaderMaterial, not a renderer hook. Native shadow casting, normal correctness and D3D12/Vulkan shader execution remain unverified.

## Actual visual check

![Season progression, actual recorded geometry](visual/season.jpg)

![Foot track close view](visual/tracks-close.jpg)

![Bare eaves and roof cap](visual/eaves-close.jpg)

[Season and impact motion film](visual/season.gif)

Recorded actual 13 static Godot meshes and two baked drift meshes (29,544 + 4,384 vertices, 14,772 + 2,192 triangles). The independent CPU film evaluates actual recorded vertex UVs, normals, top flags, cell exposure, support and native-core depth states using the same smooth corner-height/normal formulas as the shader. Perspective view approximately 14.25m, 40-degree FOV; close views focus on eaves/footprints. CPU rasterizer has simple directional lighting and no native shadows, grain, PBR, LOD or renderer claims. State samples are genuine standalone native-core calculations; the scene playback interpolates the uploaded states. Film is a time-compressed sequence of sampled actual states.

I inspected the Library of Congress [Ansel Adams photo of a winter storm in Manzanar, 1943](https://www.loc.gov/resource/ppprs.00332/) ([actual photo](https://tile.loc.gov/storage-services/service/pnp/ppprs/00300/00332r.jpg)). Snow remains on exposed roofs and untouched ground, with dark, irregular compacted tracks; the real contrast of tracks and exposed building fronts is conspicuous. Our first 25cm mesh visually looked like a rigid faceted ditch and uniform white slab. I refined to 12.5cm cell geometry, smoothed the actual corner normals, tapered eaves, made elongated alternating impressions (rather than radial craters), and authored modest catchment variation for the uneven thaw. Final film shows actual depressions and raised rims, snow on steps/statue/roof, bare under the eaves, then uneven thaw back to bare. At 14m the change is clear. At close range the surfaces still look too smooth compared with real snow; dirty compressed track material, detailed granular shading and better artwork need native visual review. The blocky synthetic architecture is not photorealistic. Track depressions are physically shaped stylized cuts, not exact sole scans.

## Reproduction / validation

From module root:

```
g++ -O2 -std=c++17 -Wall -Wextra tests/core_test.cpp -o core_test
./core_test fixture.json
godot --headless --path demo --script res://test_drift.gd -- --reference
godot --headless --path demo --fixed-fps 60 --max-fps 60 -- --once
godot --headless --path demo -- --record=/absolute/path/record.json
python visual/film.py /absolute/path/record.json /absolute/existing/output
# Or use exact stored headless geometry and original compressed solver fixture:
python visual/film.py visual/geometry-record.json.gz /absolute/existing/output --fixture-dir demo
```

The fixture gzip is divided into numbered 160KB chunks; fixture_loader.gd concatenates and decompresses it with a fixed max size. To regenerate: use core_test output, gzip with `gzip -n -c` and split in 160000-byte chunks, names as shipped, update fixture.parts. The original real-valued calculations are in C++ double precision; fixture JSON stores 7 significant digits and is a visual/reference snapshot, not authoritative persistence. Native call path (same test without --reference) requires linked Mathdot; it compares native bake to the fixture and exercises actual asynchronous worker/texture publication. Native actual demo: run the linked console engine using `--path demo --rendering-method forward_plus --rendering-driver vulkan -- --native` (on Windows also `d3d12`). By default demo plays the exact baked standalone results; native flag uses actual worker. Changing rates through the script API supports live accumulation, impacts/thaw; no full linked native test claimed.

Measured on this cloud CPU, not Asad's PC:
- 5,069,728 standalone C++ checks; two 96x80 layers over 220 steps, 1,024 covered ground cells stayed zero, 910 exposed upper-layer cells. Peak thickness 0.65m; 43.704 m³ accepted, 41.1697m³ melted, 2.53424m³ blown, final exactly zero. Maximum per-tick volume residual 2.83e-13m³. Largest non-impact tick thickness change 0.0568399m distributed by shader interpolation. Foot impressions reduced local depth by 0.39748m and shifted 0.307815m³ of material into rims; step impulse shifted 0.163291m³.
- 50 impacts ×20 updates on 128x128 worker-only standalone numeric test mean 2.89151ms on this run (varies with CPU contention); maximum residual 9.65e-11m³. Work belongs on worker, not a main-frame loop. No linked thread latency measurement.
- 1,914,682 actual stock Godot headless reference checks passed: every generated vertex exposed, support height, actual CPU RF upload image parity, source mesh scaled/LOD0 multi-surface shared resources unchanged, 59 actual fixture snapshot transitions, both surfaces zero when bare. Actual dummy renderer reveals stale GPU readback; test explicitly checks **CPU** upload image and shader parameter, not GPU bytes or execution. 50 dummy texture publications mean 0.00994ms and peak 0.032ms in this run; actual GPU allocation/upload remains unmeasured.
- Native C++ warning-free archive compiled against pinned source headers. Actual stock editor startup and demo playback 59 snapshots clean. Shader native graphics, actual runtime worker, real game materials/collisions and Windows Vulkan/D3D12 need acceptance before merge. Distant authored geometry simplification and cross-layer falling snow are limitations.
