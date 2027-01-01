# Mathdot Living Air — local ground mist and cosmetic airborne motes

**No linked native runtime or Forward+ screenshot.** Cloud has no permitted graphical display, and the stock headless backend reports volumetric fog is Forward+ only. Two native translation units compiled cleanly; exact C++ transport tests and actual stock Godot headless FogVolume/resource/worker tests ran. The pictures are independent CPU optical proxies using **actual recorded density fields**, not native shader output; lighting, particles, volumetric occlusion, displacement, timing and temporal stability are open.

## Local mist

Build Mathdot with `mathdot_living_air` enabled; copy `demo/living_air.gd`, `reference.gd` (stock verification only) and `fog.gdshader` together (adjust `res://` preloads if relocated). Attach MathdotLivingAir to a Node3D. With native available it builds its own ordinary public FogVolume during loading. `Build fog field` gives an editor preview; inputs are saved, the transient FogVolume rebuilt from parameters when scene loads. A scene without this controller has no cost or feature change. In the *game's* existing WorldEnvironment manually enable volumetric fog, Forward+ and appropriate range/quality; base density may remain zero for purely local mist. This module never changes global engine settings, renderer, existing fog, material, fire, smoke, water, reflection or sky code.

Inspector settings: square span (local metres), 8–96 cells per axis, finite layer height, density, diffusion, ambient replenishment, wind, tint, optical density and vertical scale height. Floor map R×floor_scale measures ground height above node's local bottom; density map R paints ambient reservoir (0..1). Author maps from real terrain. The supplied hollow example uses matching procedural height mesh/map and thicker ambient density in the basin. The shader samples both and applies exponential height decay plus a soft volume rim. It is an artistic near-ground layer, not full 3D atmosphere, fluid velocity pressure solve or physical water condensation model. Textures are explicit rather than automatic mesh/collider scan, so compatible with ordinary game meshes/LOD/multisurface/shared resources without reading or modifying them.

`closed_areas` are local centered X/Z rectangles. Mark walls and **entire enclosed rooms**; cells are padded by .71 cell width conservatively. Transport pairs crossing solid are omitted; shader samples a separate nearest mask and sets density zero in blocked cells. No flow through solver mask, no accumulated q in a blocked room. A doorway can be unblocked and a room partially connected explicitly. Not geometry-based inference: author rectangular unions approximating architecture; stacked floors, partial overhangs and tunnels need independently authored fields. At a room boundary thin walls may be widened by a cell, and renderer froxel filtering/reprojection can still smear mist in real render; **this exact numerical exclusion is not proof of no real renderer leak**.

```gdscript
# Game physics/motion stays authoritative. Submit one transient event per actor per 0.1s tick.
local_air.disturb(hero.global_position, hero.velocity, 1.0, 0.9)
# Spell visual impulse uses the same API with an authored local velocity/radius.
# To perform simulation manually set automatic=false, then call:
local_air.request_step() # false if already running
# poll_step() later on the main thread; never waits for unfinished workers.
```

The bounded native `MathdotMistGrid.step_grid` consumes immutable q, mask, reservoir, and up to 64 wakes (corner-relative x,z local, radius, amount, x,z velocity). Wake is a localized radial expansion with tangential perturbation and motion direction bias, modulates only visual density; no character force. Absolute solver velocity capped 2.5m/s in field-local units. Uses explicit pairwise donor-cell transport plus symmetric diffusion. Each internal edge transfer is equal-and-opposite; outgoing mass is limited per donor before applying; positivity and mass conservation tested. No-through closed external domain (edge fade only visual). Then analytical relaxation toward authored reservoir supplies/removes separate mass; reported `before`, `transported`, `after`, `source_net`, `max_speed` and `limited`. Limiter can distort fluid motion under extreme CFL; not a pressure-corrected fluid or conservation of optical energy. Density is nonnegative scalar, threshold visual cap 4.0; if input invalid or >1000, request fails explicitly. Wind can make density pile against wall but doesn't solve true eddies or airflow over height; ground mist is planar transport+vertical profile.

Automatic 10 Hz, one worker snapshot in flight, no queue of tasks, next eligible tick skipped while busy. The main thread only builds bounded snapshots and uploads one RF density texture after worker completion (96²×4=36,864 bytes; at 10Hz calculated payload 368,640 bytes/s, not measured GPU traffic). A stalled worker slows visual time; does not wait during normal frames, destruction joins bounded job. 64 events max per pending tick; refusal with error for invalid/capacity/outside before queue; caller resubmits/coalesces. Scaling converts world position and velocity through inverse field transform; radius uses smaller horizontal axis, conservative under positive nonuniform scale, not exact world ellipsoid. Local vertical layer and field wind follow node orientation. Do not use a singular node basis. Existing gameplay does not depend on density. For distant areas author static FogVolumes or disable automatic and call manual only as needed; no automatic camera LOD switching in this prototype.

## Local particles and heat

`air_motes.gd` is optional `MathdotAirMotes` inspector/Node3D. It configures public GPU particle system, bounded 1–512 instances, shape/size from box extents. Presets dust (lit floating motes near actual window/lamp), pollen, amber glowing embers, green-yellow glowing fireflies, and one-shot cold breath. Breath attach to existing mouth node; `breath_direction` handles -Z or +Z conventions, `puff()` deliberately triggered by game. Soft radial alpha texture generated from code, no external materials. Dust and pollen use lit particle material; sparks/fireflies glow visually but do not cast light or implement biological flight/flicker. No effect unless added. Headless verifies resource setup and breath trigger, not particle render or motion. Heavy work is on GPU only during actual renderer use; GPU cost not measured.

`heat.gdshader` is optional ordinary screen-texture material for a small manually oriented quad above a heat source or sand; bounded screen displacement, feathered UV edges, depth tested, screen texture copy may be expensive. Use sparingly, don't assume transparency order or matching renderer performance. Demo `--heat` explicitly enables it; default disabled. This is not a gas/fire simulation or changes to reserved shaders.

## Actual evaluated demo and visual gate

Original courtyard with low basin, dark pillars, isolated wall and roofed room. Character goes across the ground and drives visual wake; real DirectionalLight and OmniLight supplied as actual engine nodes, particle emitters and optional heat panel. At 14m and 5.3m close, camera fixed to inspect trail. Stock headless ran actual FogVolume construction, worker, particle setup and 65 sequential 10Hz density updates. CPU figures use these stored q, authored floor and blocked mask and original scene-box descriptions, a cuboid proxy for actor; independent flat-color primary-ray Beer attenuation, not rendered Godot, no shadow/particle/screen shader execution. The fixed-density comparator is the authored ground layer without transport. I examined the source photo [NPS redwood forest fog](https://www.nps.gov/places/lady-bird-johnson-nature-trail-stop-11.htm), credited Dave Van de Mark: soft layers reduce contrast toward depth, not opaque smoke cards. No photo copied. Initial low-density proxy barely showed a trail; demonstration uses a denser layer, soft height profile and stronger/broader disturbance, then recaptures actual states. The density trough and recovery are clearer in the overhead plot than the perspective view. The perspective remains plain/flat and lacks forest depth, authentic sunlight/shadows and particulate realism; not a production-quality visual win. A real Forward+ play-camera capture with lights on/off and motion is mandatory.

![Actual worker density snapshots, room/wall mask dark brown; red actor](visual/density.jpg)

![14m independent optical approximation from actual density](visual/game.jpg)

![Close independent optical approximation](visual/close.jpg)

```sh
GODOT --path modules/mathdot_living_air/demo --rendering-method forward_plus --rendering-driver vulkan
GODOT --path modules/mathdot_living_air/demo --rendering-method forward_plus --rendering-driver d3d12 -- --close --heat
GODOT --headless --path modules/mathdot_living_air/demo --script res://test_air.gd
# Actual stock reference tests and recording; not native runtime:
godot --headless --path modules/mathdot_living_air/demo --script res://test_air.gd -- --reference
godot --headless --path modules/mathdot_living_air/demo -- --reference --once
godot --headless --path modules/mathdot_living_air/demo -- --reference --record=/absolute/output.jsonl
python modules/mathdot_living_air/visual/density_preview.py /absolute/output.jsonl
# from module directory standalone exact native numeric core:
g++ -O3 -std=c++17 -Wall -Wextra tests/core_test.cpp -o /tmp/air_test && /tmp/air_test
```

## Evidence and remaining acceptance

- 1,190,403 exact compiled standalone C++ assertions, zero failures. Closed-domain transport residual max1.00e-11 in normal test before float packing; source accounting independently checked; room exactly zero, nonnegative all cells, centre density 1→0.239253 after wake→0.999939 after recovery. 96² grid plus 50 events measured 0.579535ms mean, 3.03237ms worst this cloud, 100/100 stress steps activated donor limiter: intentionally worker-bound, no runtime CPU/GPU claim. Raw logs under tests. Native archive compiled cleanly only.
- Actual stock Godot headless reference 64,329 checks, zero failures across room mask, worker request/poll, positive/finite density, transport and reservoir accounting, actual wake .90→.39120→.90530 after 45 recovery ticks then crowd stress; 64 blocked cells in fixture, 50 wake inputs, nonuniform field transform, independent material resources, all five GPUParticles presets and breath call. Actual headless demo/record ran with expected warning fog graphics require Forward+, not graphical test. Capture via record command from actual snapshot arrays; original raw record not committed to avoid data bloat. CPU images use only actual recorded data and authored geometry.
- Need native full linked class tests, real Vulkan/D3D12 shader compile and rendered motion, actual terrain/architecture masks, moving camera, fog leaks around doors/ceilings, depth scaling and camera jitter, human-visible wakes at 14m, particle appearance, screen-copy cost, actual per-frame CPU/GPU measurements including texture upload, and comparative same game lighting. No main changes, no claims of real PC performance.

Sources (ideas only, all code and assets are independently authored): Randall J. LeVeque, [2D finite volume donor-cell method](https://faculty.washington.edu/rjl/classes/hyperbolic2013/am574w2011/am574lecture11nup3.pdf); official [Godot fog shaders](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/fog_shader.html), [FogVolume](https://docs.godotengine.org/en/stable/classes/class_fogvolume.html), [FogMaterial](https://docs.godotengine.org/en/stable/classes/class_fogmaterial.html); public NPS photograph linked above only. No third-party data or source included, so no shared NOTICE edit.
