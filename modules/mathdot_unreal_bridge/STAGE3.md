# Stage 3: native import adapter + synthetic scene — IN PROGRESS

The isolated native `MathdotLevelBridge` class offers bounded source-world transform conversion and embedded static GLB loading through Mathdot's existing GLTFDocument. The GDScript editor import adapter assembles a normal Node3D tree and ordinary mesh/MultiMesh resources; no automatic source project scanning or game runtime work. The synthetic asymmetric authoring fixture explicitly confirms its chosen source basis; no real Epic exporter axis certification yet. Assets are read once, size limits checked, SHA-256 verified against the manifest, dependency/license approvals re-supplied by the caller, canonical relative path only, symlink leaf/directory and external GLB URIs refused. Native loader accepts only a bounded single static mesh, no skin/animation/camera GLB or overrides. It returns the actual imported asset-local transform; world conversion composes it exactly once. Source translations are centered before real_t cast. No arbitrary material graph conversion, actual per-instance overrides, collision reconstruction, automatic hidden/static detection or real LOD geometry guarantee. Explicit component list gates grouping, with positive source scales and determinant, shared mesh and 16 m spatial cell, source association preserved. Unapproved or malformed placements named and counted. Fog/raw unsupported light settings are metadata, not claimed equivalently rendered; known lumens only with explicit 8-bit source color and Godot physical light units. Camera horizontal perspective FOV; viewport aspect, orthographic and exposure/filmback equivalence pending.

## Actual test instructions
From demo/:
```sh
python3 make_fixture.py
mathdot --headless --path . --script res://test_import.gd
# Actual real renderer checks GPU-side MultiMesh transforms (software Vulkan sufficient for pictures).
mathdot --path . --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 --script res://test_import.gd
DOTS_ARTIFACT_DIR=/absolute/existing/or/new/folder mathdot --path . --rendering-method forward_plus --rendering-driver vulkan --resolution 960x540 -- --capture
```
The fixture generates original asymmetric tetrahedral geometry and an original 2,000-placement scene, not an Unreal dump. Genuine renderer screenshots requested at 14 m, 2 m and moving camera angle; synthetic fixtures are not the realistic shared showcase. A separate explicit stock reference `godot --headless --path . -s res://test_import.gd -- --reference` never substitutes for native class validation.

## Evidence
- Native class and registration compiled and statically archived against actual current base headers (3.62s local targeted build, not linked editor).
- Actual stock Godot 4.8 reference import 6,006 checks, 0 failures: 2,000 requested/placed, 1 mirrored individual, 1,999 grouped in 12 cells, one shared mesh. Asset local pivot and mesh AABB preserved; unauthorized package test refuses all 2,000 placements. The headless dummy renderer returns identity for MultiMesh get_instance_transform; first stricter test detected 1,999 mismatches. Revised explicit fixture-only metadata logs staged transforms for headless assertions, and graphical test reads actual MultiMesh buffer. **Not** proof of GPU-side buffer or native class runtime. No ordinary source placement frame produced in renderer yet.
- Must run linked engine class/test and inspect actual Forward+ captures before promoting, then compare against real Unreal authorized level and build proper showroom. Stage4 reimport and stage5 comparison not started.
