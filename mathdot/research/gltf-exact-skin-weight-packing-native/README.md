# GLTFDocument opt-in direct skin packing review

Native candidate following [weighted skin quantization research and source audit](https://github.com/kasherdata/Mathdot/tree/4711175460917c732fc094e8d5d54bd5f8ca8764/mathdot/research/skin-weight-envelope-quantization). Root actual native synthetic 8-influence readback corroborated a few-code deficit on ordinary glTF import, not a per-vec4 normalization bug.

Explicit property `GLTFDocument.mathdot_exact_skin_weight_packing` defaults false. Set true before `append_from_file` or `append_from_buffer`. No editor importer option, no project default, no global rendering packer or shader change.

Narrow eligibility:
- Only exactly paired 4 or8 weight/joint attributes, with homogeneous normalized U8 or U16 weight accessors or homogeneous non-normalized FLOAT32. Joint attribute metadata must be unnormalized U8/U16 VEC4, matching declared counts; no further influence groups.
- Validate each originally decoded participating vertex before ordinary normalization, and its existing normalized vector. Only finite [0,1] represented float32 weights on 2^-47 grid, total within 2^-20 of1; positive duplicate joint IDs or invalid IDs refuse. Repeated zero-only slots allowed. For homogeneous integer weight sources reconstruct and validate original codes exactly from float32 decode (injective U8/U16 decode), require sum255/65535, and require the normalized grid result matches original codes expanded to U16 (U8 multiplier257). No repair of invalid integer source sums, no changed original valid integer code when prevalidation passes.
- Exact normalized grid counts c=w*2^47, S positive near2^47, numerator65535*c<2^63; largest remainder exact integer division with stable positive joint ID tie, sum65535 and source zeros retained. Float32 code/D conversion locally verifies actual direct pack multiplication/truncation. Off-grid tiny values/refused unsupported FP arithmetic do not silently round to zero. Quantization may still drop representable tiny positive influences below one code; no tiny-weight discovery or preservation guarantee.
- Source vector validation is all-or-nothing per surface. Apply transactional final weight-array copy after SurfaceTool and morph processing, just before ImporterMesh::add_surface. If eligible final arrays cannot be encoded, do not commit any changes. Requested ineligible surface warns and retains ordinary behavior.
- Source pipeline audit: SurfaceTool create_vertex_array_from_arrays copies existing bones/weights (surface_tool.cpp L892–907 at base); commit_to_arrays copies each weight (L664–680); normal direct ImporterMesh::get_mesh passes surfaces to ArrayMesh::add_surface_from_arrays (scene/resources/3d/importer_mesh.cpp L891), no additional normalization on this path. External editor plugins, LOD/merge or later modifications can change/re-normalize weights; no guarantees after those. The option applies to explicit GLTFDocument use only; no editor default enabled. No changes to export.
- Native IEEE binary32/binary64 nearest rounding, gradual underflow, no fast-math; guard unsupported arithmetic. The exact sum is intended direct U16 packed codes, not exact shader floating accumulation or a skinning/pose correctness guarantee. Nonlinear keep_volume, normals, real posed GPU output and all renderer backends require separate acceptance.

## Native gates (not executed by author)

Build with tests enabled. Run `--headless --test --test-case="[GLTF][MathdotSkinWeights]*"` (65,536 direct codes; U8/U16 native helper parity both permutations, f32 equal weights stable-ID tie, malformed/off-grid/duplicate refusal without output writes). Then:

```
godot --headless --path mathdot/research/gltf-exact-skin-weight-packing-native --script res://test.gd
```

Ten deterministic tiny synthetic glTF documents from `cases.json` (regenerate via `node generate_cases.mjs`). Embedded binary data URI, no file download. Expected original-default and opt-in packed weight readback checked per vertex, 4/8 influence flag, static option default and readback. Five eligible cases: U16 8 original/permuted, U8 8, U16 4, FLOAT32 equal4; five ineligible cases: malformed integer sum, duplicate positive joints, off-grid tiny FLOAT32, mixed accessor components, one invalid vertex among valid ones to verify surface-level transaction. Ineligible cases must match default result (including default rejection), not acquire partial repair. Fixture uses compatibility renderer for headless readback; root can repeat on Forward+ and run actual GPU/posed validation. No compilation or native execution was done on this branch by author; no merge until those checks.

The renderer packing source and actual 8-weight code deficiency were established in root's separate native witness. This review is intentionally limited to opt-in import data conditioning; does not change any implicit engine behavior.
