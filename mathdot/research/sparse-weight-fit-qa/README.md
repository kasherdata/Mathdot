# Bounded sparse skin weight fitting and identifiability QA

Research-only offline authoring diagnostic; HOLD automatic integration. Actual official Godot 4.8.stable.official.6b1d9928d native CPU Skeleton3D bone transforms and native ArrayMesh packed weights supply input/control. Weighted point evaluation is CPU math from current shader semantics, not actual native rendered skinning. No GPU, private character assets, PC, engine source, defaults, wrappers, or automatic bone inference. Synthetic independent vertices and rigid root bone transforms, no mesh topology/smoothness, hierarchy, morphs, scaling/shear, keep-volume, actual weight-painted assets or animations. Real authored poses must be explicitly approved and tested before practical adoption.

Current source: scene/3d/skeleton_3d.cpp c1cd14f501dd12d79c4c4ed8d06ef636e8662b82, get_bone_global_pose and pose rotations/positions; servers/rendering/rendering_server.cpp b4f610c7f3c4cb4a9f05a2ae2c21e8e59ae39d79, ARRAY_WEIGHTS independent UNORM16 packing and decode; current RD skeleton.glsl fd072378b8a6d3248d7533d68cdede2af6a47946, ordinary weighted mat4 position sum, 4/8 influences, separate keep_volume. Existing normalized-weight quantization witness used largest remainder to exact sum65535. Nonunit weights deliberately excluded; previous corrective QA demonstrated mismatch CPU remainder vs shader. Prior art [Smooth Skinning Decomposition with Rigid Bones](https://graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html), sparse convex weight fitting from target poses; this work validates a bounded support diagnostic under actual native packing, not new global skinning method.

## Math

For fixed rest p and authored candidate bone transforms T_j through multiple provided poses, each bone contributes one stacked position trajectory column A_j. Ordinary normalized linear blend gives weight vector w in simplex, predicted trajectory Aw. Fit supplied pose target b with min ||Aw-b||² subject w≥0, sum=1, support≤k (4/8). Subtract common coordinate center from all columns and target using exact sum identity to improve conditioning. For each support S, eliminate a last variable w_last=1-sum(w_other); ordinary SVD least squares yields affine-face optimum. If feasible nonnegative, candidate valid. If constrained optimum lies on face boundary, enumerate smaller supports. Rank-deficient face may contain alternative affine solutions; move along null direction to boundary preserving prediction and sum, hence some optimum exists on smaller face. Finite all supports ≤k for bounded pool n=8/10 is a continuous real-arithmetic global support reference, not hardware quantized optimum; numerical SVD cutoff and feasibility tolerance explicit, no outward certificate.

Strong practical baseline: dense convex SLSQP→top-k re-fit, greedy forward support with exact re-fit, then best of those plus up to4 local one-bone swaps. Exact small pool enumeration is diagnostic, not default. Independent selected-face convex solver checks60 cases. Quantize all candidates by largest remainder preserving exact integer sum65535 and nonzero support. Reconstruct actual packed weights and confirm native source position math. This is not fit of authors' semantic bone identity without motion evidence.

Structural ambiguity: exact duplicate training columns with nonzero total selected influence, active affine-rank deficiency, alternative distinct support solutions with near-equal training objective (threshold six*0.1mm² and alternate L1 difference>.1). These detect observed possible ambiguity, not completeness proof. A near-perfect trajectory fit cannot identify which overlapping/identically moving bone is appropriate without independently varied motion.

## Synthetic source controls

360 cases (6 families×60, balanced4/8), each 6 train,3 validation,3 heldout. Candidate pool8/10 explicit IDs plus one excluded possible target bone. Known planted weight ground truth, independent geometry-only inverse-distance prior to synthetic pivots, varied rigid rotations/translations around synthetic pivot. Cases identifiable, duplicate training bone trajectories that separate later, noisy targets, truth >k, excluded target bone, and deliberately changed target weights in validation/heldout. Native Skeleton3D CPU trajectories360 cases,43,200 transformed bone-points PASS, max native-position discrepancy2.23e-7m. No target leakage: fitting uses train only; independent validation used guard; heldout never used fit/guard. All source data generated safely.

360 dense solves succeed, 60 independent face solver comparisons zero >1e-9 mismatch; exact continuous training objective never worse than strong. **Exact enumeration beats strong quantized training only2/360.** No meaningful default runtime or importer reason for exhaustive search. Python research reference median strong solve ~5–70ms/vertex, incremental exact ~3–18ms; not a production optimization, full meshes require batching and much cheaper active set methods.

| synthetic case | strong local heldout RMS 4/8 mm | exact heldout RMS 4/8 mm |
|---|---:|---:|
| identifiable |0/0|0/0|
| duplicate training bones |49.85/10.15|64.37/34.18|
| noisy |4.09/4.81|4.09/4.81|
| more support than allowed |25.94/9.85|26.18/9.85|
| excluded bone |66.55/41.70|66.59/41.70|
| shifted target |212.68/194.73|212.68/194.73|

Exact support fits diverse planted data perfectly; strong also perfect. Correlated train target can be zero with wrong bone influence: exact heldout64/34mm and wrong planted bone mass13.5%/5.15%, strong lower. Structural duplicate/affine check flags all60 duplicate families, not just previous near-alternative flag54/60. No guarantee finite pose samples identify real anatomical influences. Support limit and excluded bone cases often cannot satisfy strict reference tolerance; small missing influence can still approximate trajectory, not certify identity.

## Separate gates and observed negative controls

Earlier relative-only per-pose validation guard fit exact candidate; it accepted5 changed-target cases and had3 heldout cases with per-pose regression (noise1, shifted2), preserved `fit_relative.py`, relative.log and code archive. Do not treat relative improvement on bad baseline as sufficient. Separate stricter author-supplied illustrative tolerance: train RMS≤4mm, independent validation RMS≤6mm and validation peak≤8mm, no worse prior per-pose train/val, meaningful improvement, no duplicate/affine/near-alternative ambiguity. Fit **strong local** candidate for gate, exact only audit. These numerical tolerances are synthetic authored criteria, not clinical or general character guidelines. Guard rejects all60 changed-target and all60 duplicate cases.

124/360 synthetic accepted; among accepted only, heldout prior109.706→2.920mm RMS, mean wrong-planted-bone mass32.428%→.0726%, mean weight L1 1.15056→.01936; zero observed heldout per-pose regressions vs prior in declared synthetic split. Rejected unchanged. This does NOT demonstrate real character rig accuracy, novel breakthrough, generalization to other animations or topology smoothness. User/artist must supply independent target poses and semantic candidate pool; if validation missing/ambiguous or outside tolerance, refuse automatic fit. Next real asset needs native renderer, spatial continuity/weight leakage and pose deformation tests. HOLD engine integration, optional offline diagnostic research.

## Native CPU packing verification

Actual ArrayMesh 2160 candidate rows six options ×360 (prior, dense top-k, greedy, strong-local, exact, guarded), supports4/8, integer code sum65535, bone IDs and codes exactly read back. Separate native-input CPU weighted point math 25,920 pose evaluations PASS, max absolute position discrepancy1.20e-7m and float weight-sum deficit4.28e-8. No actual rendered skinning; dummy headless skeleton bake unavailable, see prior correction QA. Current source math emulation only, no PC/GPU.

## Reproduce
```sh
python generate.py
godot --headless --path . -s native.gd
python fit.py
godot --headless --path . -s pack_probe.gd
python accepted.py
```
NumPy/SciPy1.17. Fixed deterministic generator, native full JSON hashes and actual native exact float32 fields archived compact gzip parts (one byte bone count, then12×n×3 little-endian floats). Restore via `python archive.py restore`, reconstructed numeric JSON not same decimal text hash. `solutions_codes.json.gz` and `relative_solutions_codes.json.gz` actual selected codes. Full relative gate retained intentionally; strict output log and actual native pass separated. No private assets.
