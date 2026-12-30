# Native LOD seam aliasing across distinct skin and morph correspondence

Research/source-review only; no engine/default change, runtime shader/performance claim, automatic mesh rewrite, real character asset or user PC/GPU. Actual official Godot4.8.stable.6b1d9928d native ImporterMesh.generate_lods on cloud CPU headless. Current Mathdot and stock entire `scene/resources/3d/importer_mesh.cpp` blob identical `1c594a6714cf18b9a4bd1a06ab28402d5fc6ebde`, including 11298-character generate_lods section. Matched actual Mathdot native binary still required.

## Source mechanism

`generate_lods` (around570–848) optionally applies one supplied bone-transform pose to positions, uniquifies vertices by those positions and compatibility of normals, UV/UV2, tangent W and color, but does not check bone IDs, weights or any morph displacement. It stores only the first original vertex index per merged vertex (`vertex_inverse_remap`), simplifies this merged topology, then remaps each LOD index to that initial original representative. `deformable` merely selects regularization; it does not establish equal deformation under skin/morph. A coincident seam with intentionally different skin/morph correspondence is not a geometrically safe equivalence. Conversely genuinely equal deformation correspondence can safely share labels in this synthetic fixture. One supplied pose may separate or create coincidences: not a general deformation-equivalence test.

## Actual native coincident-rest corpus

68 cases across two patch grid densities (8,16 subdivisions), adjacent 0.12×0.24m rectangles meeting at coincident rest seam with duplicate source vertex identities, exact UV/UV2/normals and color compatibility. Modes: distinct exclusive bone IDs; same IDs but distinct exact packed weights49151/16384 and16384/49151; shared identical skin; distinct morph ±.06m along Z; shared identical morph. Both source patch ordering directions, combined surface vs separate surfaces vs UV2-disjoint synthetic seam control; additionally identity and separating supplied bone transforms. Actual `ArrayMesh` source vertex/index parity in all88 surfaces, all16,280 actual packed skin integer row sums65535, exact expected IDs/codes, actual decoded morph positions. 220 exact `ImporterMesh.get_surface_lod_indices` vs actual `RenderingServer.mesh_get_surface` packed LOD index data comparisons. Native generation yields 2 or3 levels depending grid, packed index bytes decoded, no inferred LOD reconstruction.

Independent CPU pose calculation uses these actual packed bone IDs/weights and actual morph deltas: two bones translated ±.1m along z or full morph activation. Original mesh triangles all remain flat within each intentionally distinct patch. This is actual native LOD topology/packed mesh data, **not actual hardware skinned rendering**. Mixed correspondence triangles from LOD create invalid bridges in the example.

| Case | native generated LOD triangles across comparable levels | cross-motion bridge triangles | max posed z span | max triangle area stretch |
|---|---:|---:|---:|---:|
| distinct exclusive skin merged |2176|222|.2m|37.7256×|
| same IDs distinct weights merged |2176|222|.0999985m|18.8824×|
| distinct morph merged |2176|222|.12m|22.6495×|
| each separate-surface or explicit UV2 split control |2176|0|0|1×|
| shared identical skin or morph merged |2176|0|0|1×|

Each distinct merged case includes88 wrong-side seam references (triangles entirely on one rest half but reference a coincident source vertex from the other half); reverse order moves representative ownership. Shared identical correspondence has same88 label aliases but no physical disparity, proving coincidence alone not necessarily wrong. Rest-area difference <7e-18m² in coincident corpus, so a rest-only visual or triangle-count audit cannot detect this. Distinct skin merged posed total area increase up to .06534m², even while source area .0576m². Same-ID differing weight result independently tested from actual native quantized row sums, not only bone ID mismatch.

Identity supplied pose retains alias123 bridges/1088 LOD triangles per exclusive/mixed mode; separating supplied generation pose eliminates alias in these cases. No general suggestion that one chosen pose solves unknown future motion.

## Actual adverse rest gap closed by supplied generation pose

20 additional native cases, intentional .03m gap between rest patches, same compatible UV semantics, exclusive skin, two grid densities/order directions. Supplied second bone X translation−.03m closes gap for generation only. 24 surfaces,7400 exact packed weight rows,62 actual packed index comparisons. No pose or identity pose: zero bridging,2176 triangles and rest area unchanged. Chosen collision pose:245 bridges across2268 LOD triangles, max independent posed z bridge .2m, max area stretch13.37×; original rest-area error up to .00765m² (13.28% of .0576m²), because representative originally has different rest position. Collision pose plus UV2-distinct or separate surfaces: zero bridging,2176 triangles, rest area preserved. This is strong counterexample to recommending one-pose skin transform as generalized fix.

## Safe next gate / not an implementation

For deliberately distinct patch correspondence, explicitly separate surfaces is strong existing authoring alternative here, but can add draw calls and different simplification boundary geometry; UV2 split is merely synthetic evidence for merge predicate, **not** advice to alter production lightmapping UVs. For exact authored same correspondence merges can be valid. A possible source correction needs strict original rest equality plus canonical weighted bone transform coefficients (ignoring only true zero support), all relevant morph target displacement equivalence and actual intended topology, not inferred from geometric coincidence or a single pose. Numeric equivalence tolerance needs independent proof or conservative exact fallback. Even preventing this preliminary alias alone may not make subsequent simplifier collapse safe for arbitrary skinned/morphed surfaces: require held-out posed geometry error, boundary preservation, native simplification count, real asset/actual GPU and memory/performance tests. No source candidate here. 

Reproduce `godot --headless --path . --script probe.gd; godot --headless --path . --script probe-gap.gd; python analyze.py` (NumPy). Initial morph API property spelling error log preserved (native script initially omitted 24 morph runs; corrected method call, repeated full 68 native cases; no acceptance from initial failed fixture). Actual native logs and packed indices/vertex traces compressed split; concatenate `native.json.gz.part*` and `native-gap.json.gz.part*`, decompress to original JSON; gunzip results; `sha256sum -c data.sha256`. Analyzer PASS means expected old-source defect and controls reproduced, not fixed.
