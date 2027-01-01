# Ambient fauna — optional Mathdot Small Life

**Linked native Godot and native Forward+ screenshots remain unavailable in this cloud.** Exact C++ simulation executed 200 animals for 120 seconds. Stock Godot ran a real 200-instance scene replay of that actual core trajectory, consuming 1201 frames and recording each submitted transform. The CPU film projects actual original triangle geometry and recorded transforms, not a Godot screenshot or a separately animated substitute. Native renderer timing, believable motion in a realistic environment, real navigation/water/terrain and actual native integration remain open.

![Actual submitted matrices at gameplay distance, six points over 120 seconds](visual/game-timeline.jpg)
![Eight species close, actual geometry](visual/species-close.jpg)

[Actual 14-second chronological motion, 10 fps](visual/game-motion.mp4). The film samples the 30 Hz solver every third tick, so high-frequency wings alias. The panels deliberately stress 25 of each species in a confined area, not a proposed population density. At 14m fish, birds and cats read clearly; small insects are appropriately almost invisible. Close up these are unmistakably stylized low-poly figures, not photorealism.

## Usage

Enable module and add MathdotSmallLife3D only in scenes that use ambient life. Empty node has no batch or active processing. Create habitats during editor/loading:

    var animals = MathdotSmallLife3D.new()
    add_child(animals)
    animals.seed = 17
    var harbor = animals.add_habitat(0, 30, AABB(Vector3(-8,0,-8),Vector3(16,6,16)), gull_body, wing_left, wing_right)
    if harbor < 0:
        push_error(animals.get_last_error())
        return
    animals.set_attachment_pivots(harbor, Vector3(0,.12,0), Vector3(0,.12,0))
    var pairs = preload("res://perch_edges.gd").extract(roof_mesh_instance, animals)
    if not animals.set_perch_edges(harbor, pairs):
        push_warning(animals.get_last_error())
    animals.stimulate(player.global_position, 3.0, .75, 0)
    animals.stimulate(spell_position, 6.0, .9, 3)
    animals.set_focus(camera.global_position)

Species IDs 0 gull, 1 pigeon, 2 rat, 3 cat, 4 butterfly, 5 fish, 6 fly, 7 bat. Give each its own bounds: harbor air, piazza ground/air, alley floor, cat territory, flowering strip, underwater volume, refuse zone, cave air and underside roosts. Ground animals use a constant authored local floor height, not terrain following or full pathfinding. Use smaller flat habitats around heterogeneous scenery. Fish stay in authored water-volume bounds; no water renderer change. Native batch accepts ordinary local mesh resources including shared multi-surface meshes and existing LODs without mutation; original demo meshes are single surface. Provide -Z-forward convention or switch +Z flag, mesh-local attachment pivots. Native runtime with imported ±Z/multi-surface assets awaits test. Scene can be scaled; local speeds scale with habitat, world stimuli use transformed world distance and reject singular transform.

Habitat cap 16, total 512, at most 256 perch segments and 32 obstacles per habitat. Positive finite bounds each side <=10km. Invalid meshes, counts, bounds, edge segments, stimuli and obstacle boxes reject explicitly. Obstacle configuration refuses boxes overlapping current animals. Editor helper extracts top or underside boundary edges from actual triangles in node-relative coordinates, including scaled transforms, ignoring triangulation diagonals through 0.1mm quantization; capped at 200,000 triangles, run only in editor. Provide real perch support segments, underside for bats. Obstacle swept-segment guard is for authored local AABBs, not arbitrary geometry or pathfinding around a labyrinth. No character collision or enemy AI.

## Behavior and cost

Fixed 30 Hz updates with bounded acceleration, yaw change, transform interpolation, independently seeded variable travel times and random waypoints (no prescribed circle or looping spline). Gulls glide and flap, pigeons ground-forage and take flight, rats flee light, cats wander/pause, butterflies flutter and visit perches, fish cohere and sway tail, flies move erratically in their assigned volume, bats fly and rotate to hang on authored underside supports. One reservation per supplied real edge, decelerating approach and release on leave/scare. Ground gait and wing motion are simplified rigid submesh motions, not anatomy, foot-locking, fluid motion or species-specific biomechanics. Continuous pivots and perched wing folds improve silhouette.

Approximate local separation uses fixed 1024 spatial hash buckets and at most 24 examined linked-list entries per actor; weak cohesion for gull/fish. Coherent previous-tick positions. Not exact collision prevention; crossing/overlap still possible under stress. Habitat boundaries clamp position and zero clipped velocity. No repeating paths intentionally assigned but naturally revisited locations. Stimulus kinds person/noise/light/spell (0–3), strength 0–1, radius world metres. Light deliberately affects rats/bats/flies, and fish react weakly to noise. Game supplies stimuli; no autonomous scans or physics queries.

Native uses up to 24 MultiMesh buffer submissions for the demo's eight species (600 transforms across body and two attachments), no per-animal scene nodes, no material mutation. Distant attachment animation fades smoothly over 8m beyond cheap_distance, built-in mesh LOD unchanged. All agents retain fixed-step steering, not completely skipped distant math. Heavy mesh construction/edge extraction/habitat creation editor/loading only. Each tick/grid bounded; three max catch-up steps and discarded excess reported. Automatic false for explicit tests; enabled false hides batches and stops updates.

## Evidence

- Final exact C++ test: 200 actors, 3,600 30Hz steps over two minutes, **3,247,818 assertions**. Bounded origins, same-seed exact position/state parity, speed bound, exact reserved edge positions/no duplicate reservations, 25 distinct final position cells per species, obstacle-crossing guard and invalid positive refusals. Mean core tick **0.099 ms** on cloud after neighbor-separation improvement, excludes engine/render.
- Actual tighter demo, 200 actors, 120s: 1715/1062/1205/820/865/1066/1474/2012 independent waypoint decisions by species, 249 reserved edge landings, 525 stimulus reactions in gull/pigeon/rat/cat. Moving-position/heading recurrence proxy in tests/recurrence.log, not perceptual proof.
- Stock Godot 4.8 accepted 1,201 successive compiled-core frames through 24 MultiMeshes, mean **2.28 ms/update** on dummy renderer (600 per-instance script API calls, not native batched path). Real ledge meshes used for extraction; 12 stock scaled top/underside edge and shared two-surface LOD construction checks passed. Final native two translation units compiled cleanly. Linked native tests, native buffer uploads, real integrated Windows/D3D12/Vulkan remain OPEN. 1 ms target not certified until native measurement.
- Visual review found sharply triangular original bird wings, hovering ground actors (8cm origin offset), disconnected swinging leg/tail geometry. Revised tapered wing silhouette, corrected ground origin, reduced leg swing, explicit pivots, rearward wing fold, bat roost rotation, separation. Final close figures still stylized, complex foot/terrain contact not validated; expect real artist assets. Compared visual shapes with public Cornell photos below: gull pale slender wings/dark tips; pigeon plump gray body, short bill and broad wings. Both lack realistic plumage; real leg and other species behavior remain unvalidated. One 14-second motion film and later observations cannot prove natural two-minute behavior.

### Reproduce

    g++ -O3 -std=c++17 tests/core_test.cpp -o core_test
    ./core_test
    g++ -O3 -std=c++17 tests/trace.cpp -o trace
    ./trace > native-trace.jsonl
    python tests/trace_analysis.py native-trace.jsonl
    godot --headless --path demo --script res://test_native.gd -- --edge-only
    godot --headless --path demo --fixed-fps 1000 -- --trace=/absolute/native-trace.jsonl --record=/absolute/replay.jsonl
    python visual/film.py /absolute/replay.jsonl /absolute/frames

Exact native numerical trace generated by compiled code; replay stores actual stock Godot MultiMesh submitted transforms (not GPU readback). CPU projection uses actual triangle coordinates/colors, 40° FOV, flat/painter shading, not native lighting, water, shadows or LOD selection; near-plane clipping can remove nearby floor. Large raw trace/replay reproducible given commands, omitted from repository. Native linked acceptance (unrun):

    GODOT --headless --path modules/mathdot_small_life/demo --script res://test_native.gd
    GODOT --path modules/mathdot_small_life/demo --rendering-method forward_plus --rendering-driver vulkan
    GODOT --path modules/mathdot_small_life/demo --rendering-method forward_plus --rendering-driver d3d12

Space triggers a noise pulse near plaza. Native seed/timing differ from fixed fixture trace. Test with imported assets, volumes, moving hero, spells and actual GPU before ship.

## Sources
Original model kit and source; no external code/models/assets. Craig Reynolds, [Flocks, Herds, and Schools, SIGGRAPH 1987](https://red3d.com/cwr/papers/1987/boids.html) inspires local steering; not a full boids implementation. Cornell Lab [Ring-billed Gull photos](https://www.allaboutbirds.org/guide/Ring-billed_Gull/photo-gallery), [Rock Pigeon photos](https://www.allaboutbirds.org/guide/Rock_Pigeon/photo-gallery), [pigeon behavior](https://www.allaboutbirds.org/guide/rock_pigeon/id), Smithsonian [Bat Facts](https://www.si.edu/spotlight/bats/batfacts) and [Insect Flight](https://www.si.edu/spotlight/buginfo/insect-flight). Photos linked only, no third-party code or asset included; no NOTICE change needed.
