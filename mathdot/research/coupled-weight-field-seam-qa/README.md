# Topology-aware skin weight fitting: negative joint result, exact authored seam equality

Research only, offline authoring option. No engine/default/wrapper, no geometry welding, no automatic seam inference, no external models, no private character assets, no hardware GPU or user's PC. Synthetic mesh/pose/reference corpus. Actual official Godot 4.8.stable.official.6b1d9928d native CPU MeshDataTool edges, ArrayMesh packed weights, Skeleton3D transformations; positional deformation evaluation is independent native-input source math, not actual native renderer skinning. Current Mathdot source scene/resources/mesh_data_tool.cpp blob e2d17189ada089161ba6960bf181158d635171eb, create_from_surface line44 uses indexed native mesh topology. Current skeleton_3d.cpp c1cd14f501dd12d79c4c4ed8d06ef636e8662b82; rendering_server.cpp b4f610c7f3c4cb4a9f05a2ae2c21e8e59ae39d79 packed UNORM16; RD skeleton.glsl fd072378b8a6d3248d7533d68cdede2af6a47946 ordinary weighted position sum. Exact integer skin weight sum65535, explicit four influences. Excludes keep-volume, scaling/reflection, actual normal/tangent/morph effects and full runtime.

## Corpus and math

21 meshes, 7 families×3 seeds: smooth weight field, sharp explicit semantic boundary, two almost-overlapping disconnected sheets, varying observation confidence, correlated training bone motion, high-frequency weight field, explicitly identified duplicate native seam vertices. Native MeshDataTool21/21, 9375 exact triangle-index graph edges, 7776 native CPU skeletal point controls max4.71e-8m, zero failure. No proximity welding; actual vertex indices preserved. Regularization graph cuts edges across supplied labels; optional supplied seam links only where explicitly same correspondence. No geometry edits. Training four noisy poses, independent validation two clean references and heldout three clean synthetic references. Ground truth known analytic synthetic weights. Bone transforms rigid around synthetic pivots; no real rig claim.

Independent exact simplex face enumeration per vertex (four candidate bones) baseline, strong confidence-weighted post diffusion `(diag(c)+lambda L) W = diag(c) W0` (M-matrix convex weight field), then joint convex fit
sum_v c_v ||A_v w_v-b_v||² + lambda sum_edges ||w_v-w_u||², w_v≥0, sum w_v=1.
Projected FISTA with exact Euclidean simplex projection by sorting and conservative Lipschitz bound, finite 1200 iteration cap and projected-gradient residual ≤1e-7 required. All variants quantized by largest remainder exact code sum65535. Strong post and joint choose smoothing strength from fixed candidate grids on independent validation only; heldout never tunes. Confidence assigned as synthetic observation precision proxy, not inferred from real asset. Rank deficiency in training affine bone trajectory columns refuses entire patch. Strict joint acceptance requires validation mean SSE strictly better and max no worse than both independent and strong post, illustrative absolute RMS≤10mm/peak≤25mm. No claim this gate is universal or author-approved beyond this synthetic witness.

## Coupled fit negative

| family | independent heldout RMS mm | tuned post | tuned joint |
|---|---:|---:|---:|
| smooth |2.962|2.713|2.753|
| hard semantic edge |3.344|.715|1.185|
| disconnected sheets |3.274|2.965|2.941|
| variable noise |5.368|4.026|4.920|
| correlated motion, refused |34.841|34.637|18.427|
| high frequency |3.823|3.823|3.823|
| explicit seams |3.429|3.076|3.136|

**Strict joint accepts0/21. HOLD**. Strong post often better and simpler. Disconnected family joint slightly better heldout mean/peak and wrong-bone leakage, but independent validation did not support strict acceptance; no promotion. All three correlated-motion cases refused even though joint improved error: cannot create absent motion evidence. Heldout stretch vs actual target edge lengths, per-vertex peak, weight leakage and full results preserved. Forced smoothing of high frequency3.823→33.933mm heldout and edge stretch3.606→48.993mm; validation selects zero lambda. Explicit hard-edge cuts at same fixed smoothing factor improve heldout10.282→1.816mm and edge stretch11.001→1.191mm, without changing mesh geometry. Disconnected sheets have no cross-index graph edge, unlike naive proximity association; no claim no bone leakage from independent noisy observations. Joint grid CPU ~.29–.75s per144–288 vertices, Python reference not native performance; strong post solve cheaper. No engine fitting change.

## Narrow authored duplicate equality: substantive seam QA option

A duplicate material/UV vertex alone DOES NOT establish shared skin correspondence. Only explicit author-supplied identity pairs, same exact native rest point, compatible identical bone candidate IDs/bind transforms, same intended motion and compatible morph deltas/activation, same semantic labels. All tested pairs satisfy exact native rest and per-bone trajectory equality, no morphs. Negative controls refuse absent author flag despite exact coincidence, coincident but distinct semantic labels, near-not-identical rest offset .002m, and distinct trajectory (e.g. motion/morph discrepancy). Genuine distinct motion untouched. No inferred weld and **no geometry/index/vertex changes**. Keep normals/UV/material attributes separate; equality only for skin weights.

If same point and same transforms, ordinary LBS is linear in weights; replacing both weights by their average yields average posed position. For same true target y, pair SSE decreases by half squared separation: ||a-y||²+||b-y||²−2|| (a+b)/2−y||² = ||a−b||²/2, exact real arithmetic for equal confidence. Constraint on identical quantized code row makes both weighted positions identical; rounding can perturb SSE, independently tested 324 pair/pose comparisons, zero observed >1e-13m² increase. No per-vertex loss guarantee, only pair aggregate under same target. Author confidence-weighted average supported, equal weights used here; unequal confidence requires corresponding weighted SSE interpretation.

Compare simple equal-weight average then same integer-code quantization versus pooled exact two-observation fit, and quotient-graph post diffusion with aggregate masses and edge multiplicity. Quotient only optimization variable identity, original mesh remains unchanged. 36 duplicate pairs across3 meshes. Heldout seam position RMS independent 3.339–5.009mm; soft link post2.885–6.427mm (sometimes worse). All exact averaged/pooled/merged have zero source-math position gap and identical code weights; simple average essentially matches pooled. Merged post stronger global result if smoothing is already desired:

| seam mesh | independent global heldout RMS | soft link post | exact averaged | exact pooled | exact merged post |
|---|---:|---:|---:|---:|---:|
|0|3.963|3.675|3.863|3.862|3.475|
|1|3.075|2.649|2.926|2.934|2.559|
|2|3.249|2.903|3.187|3.186|2.853|

Exact merged post equal global peak and lower edge stretch RMS against soft post in all3; simple average is minimal-cost explicit seam correction, not a general smoothing method. Recommend optional authored duplicate weight parity QA and exact averaging under validated identity, not automatic geometry seam welding/default. Real rig/actual renderer, morph compatibility and posture tests remain required.

## Actual native packing and position inputs

Native ArrayMesh packed vertices22,680 across all fit and seam variants, original native geometry/index arrays **unchanged**, exact code sum65535 and code readback. Native-input position controls11,664 PASS, max4.48e-8m vs double predicted. Exact seam pair pose checks972 PASS, native readback weights exactly equal, independent CPU weighted transform using native input gives zero pair gap. No actual native rendered skinning or hardware GPU claim. Previous dummy native skeleton bake refused; not reattempted here.

## Reproduce
```sh
python generate.py
godot --headless --path . -s native.gd
python fit.py
python seam.py
python seam_pair_check.py
godot --headless --path . -s pack_probe.gd
```
NumPy/SciPy. Original deterministic fixture and result hashes data.sha256. Archived exact native JSON gzip split parts (concatenate and decompress); actual fit quantized code array gzip split parts and seam code gzip (concatenate split parts before decompressing). Full prediction JSON regenerated from deterministic scripts. Keep full negative evidence; no source defaults.
