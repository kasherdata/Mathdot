# Local shape-preserving planar position quantization

Research only; no engine, importer, default, main, PC, GPU or private assets. Native CPU compression/readback on explicit synthetic planar triangle meshes, not rendered scenes. Distinct from seam selector (between surfaces); this guards local triangle shape inside one unit chart.

## Source screens
Current Mathdot 7f0897e8fdade81195fb068e9e3689198e5a57ad [RenderingServer position-only AABB compression](https://github.com/kasherdata/Mathdot/blob/7f0897e8fdade81195fb068e9e3689198e5a57ad/servers/rendering/rendering_server.cpp#L461-L484), blob b4f610c7f3c4cb4a9f05a2ae2c21e8e59ae39d79, existing uint16 truncation after normalizing to per-surface AABB. Exact position-only excerpt previously verified identical to official Godot6b1d9928d source blob9883103dfdb91a976acadb3ffbe04eb85d592e40. Actual official CPU readback below. No claim actual matching Mathdot renderer or GPU.

PaperLib pinned rev829bf655c57354b315b04986a4be2a6d4e7388a4 [PlanarTriangle.lean 94–101](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/PlanarTriangle.lean#L94-L101), blob33ce9a6325f95f32cc05151b3d617ec744bb27d6: signed area half determinant of two planar edge vectors. [164–178](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/PlanarTriangle.lean#L164-L178) witnesses nondegeneracy and orientation distinct; preserving nonzero area alone not sign. Source statements inspected, no independent Lean build, transitive axiom or source-paper fidelity audit. This is direct integer finite adaptation, not a claim that PaperLib proves the search or global injectivity.

## Algorithm
Scope explicit XY planar chart, coordinate bounds exactly [0,1]² in source, known anchor vertices fixing AABB (one triangle added only for test fixture), no unknown outside transforms, normals, skinning or seams; position-only compressed. Source coordinates rational grid subunits denominator16 relative to uint16 grid. Each vertex chooses floor/ceil in x and y (≤4 candidates) no larger squared position displacement than ordinary floor. For each triangle preserve exact signed determinant sign and require decoded projected area at least25% original. Enumerate with finite branch-and-bound over shared vertex assignments, deterministic higher incidence order and cheapest local choices; prune once assigned triangle fails or objective lower bound cannot improve incumbent. Lower bound sum minimum allowed error for remaining vertices; exact integer SSE and determinant comparisons. Cap100,000 nodes, if truncated or infeasible never promote, fallback uncompressed or existing native if actually safe. This finite floor/ceil domain is not arbitrary integer global optimality; no self-intersection, edge crossing, nonadjacent triangle/mesh injectivity or tessellation claim.

Separate stronger tier require area ratio in [1/4,4] and **each** edge length ratio in [1/2,2] in addition to orientation and per-vertex displacement constraints (squared edge ratio [1/4,4]). These are illustrative explicit local quality budgets, not universal thresholds. Native fixture reads actual source and decoded positions, verifies intended integer code roundtrips, checks true decoded orientation/area/edge conditions and per-vertex error vs actual native floor. If native float breaks modeled guard, use raw fallback. Raw remains original float32 source; no missing precision recovery. Unit bounds pre-snap q/65535 reliably encoded on tested official engine; general AABB and float rounding need separate verification, do not blindly pre-snap arbitrary real production mesh.

## Evidence
1200 deterministic clustered/skinny/regular planar patches (5 families ×240, 6–8 shared vertices, consecutive triples, exclude exactly degenerate original triangles, add3 anchor vertices). These are intentionally adversarial local patches, not representative whole games. Native C++ both tiers exact integer model, 60 independently exhaustive cases per tier: zero objective/validity mismatches, no cap truncations or code errors. Native GDScript actual official 4.8 ArrayMesh TRIANGLES position-only compressed/uncompressed decode for all1200 per tier, actual raw source roundtrip exact, native floor and ordinary nearest code roundtrip1200 each. No failures in final guarded selected output.

| Quality tier | Native floor compression valid | Plain nearest valid | Guarded compressed | Raw fallback |
|---|---:|---:|---:|---:|
| Orientation + min area | 395 | 628 | 935 | 265 |
| Strong symmetric area + edge | 378 | 580 | 692 | 508 |

First tier rescues540 vs floor,307 vs nearest. Stronger tier rescues314 vs floor,113 vs nearest. Model found693 stronger candidates; actual CPU accepted692, row179 family0 rejected because rationally tied per-vertex displacement rounds differently in binary32 despite correct code/shape. Kept raw; do not loosen actual guard. For accepted-only cases actual position RMS vs native floor improves approximately50.6% first tier /56.4% stronger tier. Source-based theoretical position byte savings 4/vertex (including3 anchors) max47920: first floor15644, nearest24932, guarded37200 (77.63% possible); stronger floor14992, nearest23056, guarded27448 (57.28% possible). No GPU/resource allocation or runtime FPS measurement; cost of search offline only. Stronger tier is a separate explicit tradeoff, not a reason to accept all mild results globally.

Actual native compressed geometry checked local projected shape only. No triangle intersection across distant portions, vertex displacement through skin/morph, normals/tangent effects, real asset visual quality, watertight split seams or GPU precision tested. Existing seam selector independent, may combine later only after separate native and real mesh validation. Do not modify default mesh compression.

## Reproduce
```sh
g++ -std=c++17 -O3 witness.cpp -o /tmp/planar-quantization
/tmp/planar-quantization > cases.json
g++ -std=c++17 -O3 strict.cpp -o /tmp/planar-quantization-strict
/tmp/planar-quantization-strict > strict_cases.json
godot --headless --path . --script res://probe.gd
godot --headless --path . --script res://probe_strict.gd
```
Exact raw native/model fixtures saved as deterministic gzip binary Git blobs; decompress `gzip -dc cases.json.gz > cases.json` etc. All compressed blob hashes verified against local gzip -n output, uncompressed SHA256 in hashes.txt. No PC or GPU.
