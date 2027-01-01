# Mathdot decorative breakaway — order 18

**Native Forward+ graphical output is unavailable in this cloud environment.** No graphical Godot display was opened; these pictures are independent CPU projections of real stock Godot headless Jolt rigid transforms and original mesh vertices. The native C++ module compiled as a static archive but has not been linked and run inside Mathdot.

## Scope

Fictional game decorations only. This is an **authored state/event graph**, not structural engineering, a simulation of buildings, a damage/load estimator, a physical fracture model, or a predictor of collapse. No rules for evaluating real architecture or real material strength. The game invokes an authored event; the system releases marked decorative game pieces. The graph is explicit, acyclic and bounded. A piece releases when any of its author-specified prerequisite pieces releases. Independent pieces stay frozen. A fixed set of opt-in decorative rigid bodies is then simulated by ordinary Godot physics.

- `MathdotBreakGraph` is a native, deterministic, bounded CSR graph helper with checked input; 512 nodes, 4096 prerequisites. No scene hooks, renderer changes, other module edits, or cost in scenes without this script.
- `MathdotBreakaway` is an optional inspector-exposed controller over authored, frozen `RigidBody3D` child pieces. Select a decorative object, assign ordered paths and prerequisite IDs, use a single game-authoritative scripted event. Per-group releases ≤8/frame, default4; aggregate across all instances ≤8/frame, at most64 active globally. Debris sleeps or freezes at the cosmetic timeout (may freeze pieces in an undesirable pose under unusual collisions). Remaining poses persist. No periodic processes while idle. Global caps can delay distant events; no guarantee for timing in a crowded scene.
- `MathdotDecorativeBlocks` makes original closed bevelled toy chunks with contrasting exterior/chipped facets (two mesh surfaces). Pre-authored elongated pieces can be arranged along an artist-defined grain direction. There is no general runtime cutter, no automatic arbitrary mesh fracture/grain inference, and no high-fidelity irregular material fracture.
- `bake_toy_set.gd` is an explicit editor script for generating a sample editable toy arch. Open an original Node3D scene, run the editor script, review and save. Artist-made pieces can be made once in an external modeling tool or editor; give them collision shapes and existing LOD meshes. This script does not modify any existing shared module or source mesh/material. The supplied synthetic demo tests a shared two-surface mesh, ±Z headings and nonuniform sizes baked into the mesh and collision recipe; **nonuniform rigid-body parent scale is refused**. Existing MeshInstance children are unchanged, so authored LOD resources are retained by design, but imported LOD render selection was not tested. No automatic LOD simplification or fade was implemented; ordinary mesh LODs are the recommended approach.
- Demo makes two original toy arches: left is ordinary static/frozen intact baseline, right responds to a fantasy event, yields several falling individual decorative blocks, retains rubble. A capped one-shot GPUParticles3D dust cue is created, but dust appearance is not tested. Runtime event direction is only an authored cosmetic animation cue, not an inferred force.
- Walls, pillars, doors, roofs and bridges can use independently authored fictional decorative pieces and event graphs; **only the decorative toy arch is currently demonstrated**. This is a limited candidate, not full order acceptance for all big objects.

## Visual comparison

![CPU proxy at gameplay distance](visuals/14m.png)
![CPU proxy close](visuals/close.png)

Seven true headless snapshots were recorded; six shown in each filmstrip from 0.5 to 7 s. The left static control remains in exactly its original transforms; right decorative center pieces descend and collect. The early close view revealed that cuboid blocks look overly uniform and the first rim geometry had imperfect closure; changed to a complete chamfered shape with separate material facets, and reran actual physics snapshots. The final movement still looks like a toy arch, not photoreal rubble, and the stack may remain standing after several arch pieces fall. The photo reference has more irregular spacing and richer material textures than our procedural chunks. No claim of graphical superiority or of believable architectural destruction.

Reference looked at: Bobjgalindo, [A pile of alphabet wooden blocks](https://commons.wikimedia.org/wiki/File:A_pile_of_alphabet_wooden_blocks.jpg), 2010, CC BY 4.0. Photo inspected as a real-world toy-object reference; no photograph, assets or derivative copied into repository. Implementation uses original game geometry, native public APIs only, no third-party code. API reference: [Godot 4.8 RigidBody3D](https://docs.godotengine.org/en/4.8/classes/class_rigidbody3d.html). No external source code or game assets.

## Repeat verification

Build module in Mathdot. Project folder can be opened directly; default demo requires `MathdotBreakGraph`. Explicit `--reference` uses a matching GDScript graph on stock Godot (not a silent fallback). Native graph C++ compiled and static archive created using recovered exact-base headers. 
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror tests/core_test.cpp -o /tmp/break_graph_test
/tmp/break_graph_test
godot --headless --editor --path demo --quit
godot --headless --path demo --fixed-fps 60 -s test_breakaway.gd -- --reference
godot --headless --path demo --fixed-fps 60 -- --reference --record
# Feed actual Godot user://breakaway_frames.json to:
python visuals/project_capture.py /path/to/breakaway_frames.json
```
Remove reference flag for native acceptance on linked Mathdot. Runtime Jolt is actual stock Godot and not a simplified physics oracle. 258,695 standalone C++ checks; 83,336 stock Godot checks, zero failures (50 additional groups, 50 simulated seconds, 13 pieces/group; 9 releases in each). Release dispatch for all 51 changed controllers measured 761 μs in final headless run, an earlier run 525 μs; these are host script dispatch, not measured physics frame or renderer times. Earlier uncapped draft exceeded 1 ms on one run; aggregate active/start limits were added and final test passed. Global cap64 was asserted. Actual stock floor collision and movement were checked, all released chunks retained. Static control stayed at original transforms over 3000 physics callbacks; graph has no idle updates, but no physical "stands forever" proof. Whole-frame CPU cost, OS/GPU, native module linked runtime, shadows/dust, real imported LODs, rich irregular chips and other forms remain unvalidated. Test logs distinguish earlier failed draft from final. Do not merge as production-ready.
