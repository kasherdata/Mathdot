# glTF skin asset precision: source-local authoring versus far-origin baked coordinates

Research-only asset export precision workflow. No engine/default/automatic rebase change, no user private assets, no PC/GPU. Actual official Godot 4.8.stable.official.6b1d9928d GLTFDocument import, actual Skeleton3D/Skin/ArrayMesh and actual AnimationPlayer pose; CPU weighted transform with actual native inputs, not rendered skinning. Current relevant glTF animation/skin source parity same as signed-scale research, matched Mathdot native not run. Separate from signed-scale issue; all transforms positive scale here.

## Source and exact equivalence

Khronos [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html): FLOAT32 geometry/animation/inverse bind accessors, joint transforms applied after inverse bind. Current Mathdot modules/gltf/gltf_document.cpp 43b67c65b9a012782096439007d79837a35645c7, stock 97bd5f8cb2aae986a98e845fad173f6f646be2f4; exact relevant parse nodes, inverse bind/create skins and ordinary TRS animation channel blocks. SkinTool and GLTFNode exact stock blobs 3bb87aa0f3121c462f8eb9373799a9f4a91fffeb and 980c214db9f33c5e704822991658e6484896d4d7. Default remove_immutable_tracks uses Vector3::is_equal_approx against base position for animated translation, relative tolerance at large values may remove small authored motion. Current source exact corresponding block. This is precision/authoring issue, not claim source can recover discarded float32 information.

Authored local p, per-pose joint matrices J, inverse binds B; placement translation matrix T. Equivalent far-baked representation p_w=T p, J_w=T J, B_w=B T^-1. Then J_w B_w p_w = T J B p, and sum normalized weights1 preserves placement. Local exporter path keeps p,J,B small and placement T as distinct parent node. Binary64 source equivalence checked before actual glTF serialization at all poses. Local variant evaluated in skeleton-local coordinates; final far-world transform/render precision remains untested, no claim rendering large worlds solved. A valid coherent rebase requires all geometry, joints, inverse binds, local/root animation, attachments, morph and placement semantics updated; here explicit authored synthetic source only, no automatic repair of arbitrary glTF.

Strong post-import baseline: actual decoded native p/J/B and local joint pose transforms already float32; in binary64 subtract T from root local translation and vertices, transform decoded inverse bind B_w*T, recompute hierarchy in double, evaluate exact UNORM16 code fractions. This removes avoidable post-import accumulation precision but cannot recover bits lost in serialized POSITION/IBM/animation accessor or native parsed root transform. Also compare direct actual native globally composed matrices in double with raw decoded float weight sum and exact code weights separately. Actual all code rows sum65535, actual decoded float sum up to1+2.98e-8 (tiny but far offset magnifies); initial assumption of exact float row sum caused algebra assertion failure, preserved and corrected by explicit exact code-weight normalization for strong post baseline, not threshold widening. Raw native-input float transform result still reported separately. Nonunit integer code weights excluded. No hidden replacement of native behavior.

## Native evidence

12 synthetic GLBs (offset0,1e3,1e5,1e6,1e7,1e8, local/world variants), both default remove_immutable_tracks=true and false =>24 actual import runs, all succeed; 24 vertices×24=576 exact native packed weight rows. Three-bone chain, positive nonuniform scales, small root translations and rotations, 9 native AnimationPlayer subframe checkpoints, actual native geometry/IBM/local+global poses and weighted transform inputs. Full actual default and no-removal evidence.

| common offset m | local author native-input RMS mm (local coords) | world baked default RMS mm | best post-import binary64 hierarchy rebase default RMS mm |
|---:|---:|---:|---:|
|0|.0000205|.0000205|.0000176|
|1,000|.0000205|.07469|.03669|
|100,000|.0000205|9.20097|6.79210|
|1,000,000|.0000205|82.55452|48.70337|
|10,000,000|.0000205|799.71796|424.34028|
|100,000,000|.0000205|8132.71188|4066.69216|

At1e5–1e8 default world-baked importer removes root translation track (local all offsets retains); disabling immutable removal retains native track but cannot recover already-rounded input, e.g. RMS1e5 7.942mm,1e6 92.657mm,1e7/1e8 unchanged. Important independent source behavior, not universal magnitude threshold; component directions/precision and source motion determine when. Exact code vs raw float weight double outcomes both stored. Native CPU weighted emulation actual float32 world outputs differ from independent double by up to14.15m at extreme synthetic offset. Not a GPU inference.

Native topology collapse: intended24 distinct vertices/eight triangles, world baked1e6 import15 positions/three zero-area triangles;1e7 and1e8 all24 vertices same location/eight zero-area triangles (actual float32 source positions already collapsed). All local variants24 distinct/all triangles nonzero. At1e5 vertices still distinct but pose/IBM quantization visibly exceeds local asset tolerance. Post-import high-precision arithmetic cannot reconstruct omitted coordinates/animation. Source-local export before float32 serialization is the useful remedy, no huge world-coordinate asset authoring. Distinct from already-lost geometry or final world rendering precision.

far_gate.py PASS24, local max<1e-6m, local root track preserved; far offsets≥1e5 best post residual>1mm and default track refusal observed; no actual matched Mathdot or real game asset claim. Recommend explicit authoring coordinate safety QA, source-local export with separate world placement only, no automatic import/rewrite.

## Reproduce

```sh
python generate.py
godot --headless --path . -s probe.gd
python analyze.py
```
Run parent far_gate.py from root folder (expects far-only subdir). NumPy/SciPy. Locked exact synthetic GLB tar included, separate fixture/native JSON gzip archives and hashes. Initial float decoded sum algebra diagnostic failure and result JSON serialization issue retained as concise logs; final exact code-weight comparison fixed algebra only. No user data.
