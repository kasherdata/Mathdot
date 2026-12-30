# GL_n approximate-span transfer: packed morph-target dictionary with refusal (HOLD native)

Public source text [constantterm/gln](https://github.com/constantterm/gln) pin `9924a353b78b2920c20fdf585ae0e302d6206451`. No Lean execution or proof verification. Independent finite numerical application. No private assets/PC/engine/default/board/ledger edits.

## What actually transfers

[ApproximateSpans.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/ApproximateSpans.lean), blob76e8dad71963a7ee5aba8762a097d3b6b7a137f0: `Near.add`/smul and nearSpan_map body (~182–197) bound propagated absolute linear operator error by row absolute sums; nearSpan_tensor207–235 explicitly composes product residual terms. Source abstract near-span is defined over integer generators and is not a practical compression algorithm. We transfer the elementary finite inequality and independent signed interval refinement. [Packing/Value.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Packing/Value.lean)1549b538…95–113 bounds omitted weighted terms by count times max magnitude; we retain full componentwise residual budget rather than silently discard small terms. Compression/Diagonal's `Agree` is modulo integer, not graphic equality, no direct use. Not claiming new theorem/novelty.

## Actual native research target

Exact Mathdot base `2d19cc1ad9dba91e749861890afaf864251eeff7`; fresh current main source blobs matched: `servers/rendering/renderer_rd/shaders/skeleton.glsl` fd072378b8a6d3248d7533d68cdede2af6a47946, gltf_document.cpp43b67c65b9a012782096439007d79837a35645c7, mesh_storage.cpp770a767be4f6cd99a6e8e6fee5998a57a7a07053. 
- `skeleton.glsl:310–359` decodes original positions, oct normal/tangent and loops **all blend_shapes but only loads/accumulates those with abs(weight)>0.0001**. Active position12B + normal4B + tangent4B per vertex in modeled common layout. Actual current normal/tangent decode (66–87) signed UNORM16 with oct folding and normalization; tangent sign encoded in half y-range. Morph contributes normal and tangent XYZ, base tangent sign retained. 
- For glTF normalized mode, raw result `(1−blend_total)base + Σ active w_j shape_j` with accumulated original active weights in source order. `gltf_document.cpp:1963–2069` normalized mode, adds glTF relative POSITION/NORMAL/TANGENT deltas to base attributes before surface tool reindex/tangent generation. Our initial candidate **only normalized mode, static shape fields, known finite packed buffers**, preserve original source active cutoff, negative weights, blend_total and all non-morph operations. Relative mode or unknown shape layout/refusal. 
- `mesh_storage.cpp:1170–1177,1291–1406`: actual weight changes and compute skinning cached per dirty instance, no redundant per-render-pass morph loop. Candidate may precompute per-surface coefficients on weight update, but must keep original weights and buffers for fallback/motion vectors. Do not mutate public morph weights or replace original buffers.

## Dictionary and error gate

Treat each decoded shape as a column A_j(v) with 9 channels (position XYZ, raw normal XYZ, raw tangent XYZ). Use weighted pivoted residual selection offline (position scale100, normal/tangent1) to choose r original shape columns B; solve least-squares coefficients C so A≈BC. Crucially, **B is a subset of original packed morph fields**, not arbitrary unit-reencoding of signed basis vectors. Reuse actual old buffer indices and same decode. For original active weights w, compute α=Cw once per pose/surface (F32 order, no per-vertex solve). Candidate raw sum Bα. Preserve original source blend_total independently; `sum(α)` is NOT source base factor. Candidate coefficient cutoff cannot silently reuse abs(weight)>1e−4; include every selected α except certified exact zero, or budget skipped error explicitly. This is not implemented by simply changing original weights.

Residual R=A−BC evaluated from represented decoded values and stored F32 C. Linear field error ≤ Σ |w_j| sup|R_j| (near-span style). Tighten over groups of64 vertices by precomputing signed component min/max R_j and summing appropriate endpoints according to sign of w_j. Include coefficient dot rounding bound γ(2K) Σ|C_j w_j| and baseline/candidate γ(2K+4)/γ(2r+4) accumulation + final base-add error, where γ(n)=nu/(1−nu), u=2^-24; fixture assumes finite bounded normal F32, sequential separate rounded arithmetic. Double residual computation has 1e−12 pad in fixture; production needs actual outward arithmetic for input magnitudes, overflow/underflow/excess precision and native GLSL unpack/normalize/FMA constraints. It is a **model certificate**, not formal arbitrary GPU float proof. 
- Component bounds combine Euclidean norm. Position tolerance multiplied by hypothetical max skin linear operator1.8 in fixture (not actual skeleton pose); real skin matrix/view projection scale must be bounded, refuse otherwise.
- For normalized raw normal/tangent, source lower length bound using ‖base‖−∑ |w_j| sup‖shape_j−base‖ minus source rounding/base-factor uncertainty. If error ball radius E and lower>E, angular bound from arcsin(E/(lower−E)) (conservative). Refuse near cancellation/singular/invalid. Actual subsequent skin cofactor/tangent transforms can amplify angle, need condition/determinant bounds or actual native image QA, not covered by raw pre-skin angular guarantee. Root's exact morph area/deformation-collapse guard complements pointwise error (small error can still flip tiny triangles); do not infer topology parity from displacement alone.
- Whole-surface gate only if every block passes and r<K active, candidate read proxy less than exact sparse path; otherwise baseline. User-adjustable research tolerances fine position .15 mm after factor1.8, pre-skin angular .25°, relaxed .75 mm/1°. These are fixture budgets, not recommendations for all assets.

## Strong comparisons

Exact sparse source (skip inactive morphs), pivoted original packed dictionary vs weighted SVD rank basis F32 **and actual post-half-quantized SVD basis**, all with same residual/error gate. F32 arbitrary basis reads36B/vertex/rank vs old20B packed; half basis modeled aligned20B (9 half=18B plus padding), residual computed after actual binary16 rounding. SVD needs new basis buffer and decode; original dictionary needs only shape-index IDs/coefficients metadata, no additional per-vertex basis data or shape re-encoding. Keep original source buffer for fallback, so do not claim storage compression without proving whole asset always safe. 
GPU work proxy logical morph reads N×K×20 vs N×r×20 (dict/SVD16), N×r×36 (SVD32), plus ordinary untouched position, LBS/DQ, output, raster/shading costs. Per-pose coefficient CPU/GPU work rS, certificate roughly 9×blocks×S and ranks, metadata/cache/control overhead, possible extra dispatch/upload. For N2048,S24,32 blocks and rank5, simple explicit per-rank float32 lo/hi, Aabs/Babs, normal/tangent delta and base bounds ≈96 KiB host metadata (multiple ranks cost more; reuse/conservative compact design required), original morph data 960 KiB. No measured GPU memory traffic or FPS. Source packed data may already be cache-resident, so actually benchmark.

## Synthetic results (2,880 candidate rows)

Original deterministic Python/NumPy2.3.5, 2048 vertices ×24 shape targets, four cohorts: exact correlated latent positions/constant normals/tangents; correlated with nonlinear normal/tangent; mixed eight latent fields + independent noise; high-rank independent shapes. Shape position absolute vectors and actual oct16-style modeled encode/UNORM decode normal/tangent; source-like F32 threshold, accumulation and final normalization, coefficient rounding gamma and signed residual interval. Four ranks3/5/8/12, three methods, 60 poses/cohort with active2/4/8/16/24, signed weights and large amplitude controls, choose least read-cost certified rank per pose; no selection by observed error. **Zero raw component-bound, coefficient-bound, angular-bound violations** in 2,880 rows (not GPU verification).

Per cohort/strategy admitted poses of60 and read-byte proxy savings INCLUDING exact fallback:
| cohort | dict fine | SVD32 fine | SVD16 fine | dict relaxed | SVD32 relaxed | SVD16 relaxed |
|---|---|---|---|---|---|---|
| exact low rank |36 /61.11%|24 /40.74%|33 /56.02%|36 /61.11%|24 /40.74%|36 /61.11%|
| correlated normal/tangent |36 /61.11%|24 /40.74%|33 /56.02%|36 /61.11%|24 /40.74%|36 /61.11%|
| mixed independent noise |3 /3.09%|1 /.37%|1 /.62%|22 /30.86%|13 /6.79%|22 /29.63%|
| independent high rank |0 /0|0 /0|0 /0|6 /10.49%|5 /4.07%|7 /11.73%|

Sparse2/4 always fallback in these experiments despite some very low-rank positions; exact sparse source is strong. Correlated dictionary fine all 8/16/24 active accepted at rank5, max observed position after factor <0.00066 mm, pre-skin angular .01258°. Half SVD matches relaxed low-rank savings and beats dictionary high-rank relaxed: not universal dominance. Fine high-rank refuses all. Signed interval vs absolute bound improvement modest in low rank, helpful mixed/high rank (mean accepted position-bound ratios ~.90/.75 respectively at relaxed tier). Result JSON records complete aggregates; explicit rounding gamma check zero violations.

## Actual public glTF control (source data analysis only)

[Khronos MorphStressTest](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/MorphStressTest), ©2021 Analytical Graphics Inc., CC BY4.0. Exact public file blobs 560cb2b1d7feb345e9884f2cd28d2b4ba77cbf59 glTF and 53ebd67241d1b379763630e6e77c2af3f3fcdc07 BIN. [AnimatedMorphCube](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/AnimatedMorphCube), ©2017 Public/Microsoft, CC0, glTF b1b72014733ac6603611f819ef8a1c71c0f93366 and BIN7b14a1793452ffe0860fe1f0d7a60187b99d8. Only aggregate counts/results published, no asset bytes.
- Exact accessor animation key/midpoint occupancy: MorphStressTest Individuals max1 active; Wave/Pulse up to8 (see public-occupancy.json). AnimatedMorphCube max2 active. This already limits applicability: common authored animation may have sparse exact path optimal.
- Independent public source POSITION/NORMAL field fit, base+delta in normalized mode, source-like F32 oct normal representation, rank1..7 pivot original columns via small weighted Gram solve, conservative *global* residual intervals (not tiled, no actual importer-generated tangent/skin data). All 1,059 stored+midpoint poses per primitive.
  * 24-vertex primitive: rank1 admitted418 poses, zero observed component bound violations, logical shape read reduction64.91%; far too small to assume any setup benefit.
  * 1,504-vertex detailed primitive: **zero admitted even relaxed** in this conservative global-bound screen. Global rather than tiled bounds may over-refuse; actual shape fields and native importer-generated tangents/morph remap could differ. This negative real-art control prevents extrapolating synthetic 61% gain to actual detailed characters. No native import, no proprietary/private assets. Source-only screen, not proof no possible finer method.
- Reproduction `node public-check.cjs /path/to/MorphStressTest.gltf ...`; actual binary local sibling. Reproduce occupancy and fit from exact public assets after obtaining authorized copies; don't redistribute.

## Claude native / GPU / quality gates

1. Read actual uploaded packed morph fields for authorized assets. Compare active morph count, latent rank, storage metadata, frame usage, screen/skin bounds. Only eligible many-active correlated assets, keep exact sparse path and fallback; no automatic global change. Minimum surface size threshold and actual measured benefit determine worthwhile overhead.
2. Matched native original-vs-candidate fixture on packed 3D position, normal/tangent, normalized mode exact source cutoff, signed weights, base factor and actual unpack/normalize, skeleton/corrective tangent variants, near-zero raw normal refusal, mirrored/nonuniform skin, actual morph area/silhouette guard, current/previous motion buffers, dirty weights and resource revisions. Measure vertex outputs, actual visual face motion/morph transitions and LOD, no flicker/crease/normal regressions; adjust explicit quality slider only after real image validation.
3. A/B GPU skin compute and total frame timing, actual bandwidth and cache, additional coefficient/certificate CPU overhead, memory extra basis and original fallback buffers, lighting/shadow/normal deformation quality. Distinguish reduction in logical morph reads/ALU from overall frame benefit. Refuse if sparse or pixel/other compute dominates, or real hypothesis fails. 
4. CPU alternative: precompute coefficients + gate on existing weight-update path with bounded metadata, preserve original scalar blend_total and exact source fallback. Do not change native weights, source material or deformable mesh data. 
No implementation, actual GPU render or private game tested. Review-only.

## Reproduction
```
OPENBLAS_NUM_THREADS=1 python witness.py > results.json
# optional --rows writes all candidate rows; requires NumPy
node public-check.cjs /path/to/MorphStressTest.gltf /path/to/AnimatedMorphCube.gltf
```
No Lean code execution, source-only mathematical transfer.
