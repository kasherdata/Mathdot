# Held-out rig pose selection and constrained weight recovery (research only)

Follow-up to [frontier-rig-pose-information](../frontier-rig-pose-information/README.md). The earlier Alpöge/Claude proof-inspired moment/conditioning idea is an analogy only; this uses classical D-optimal experimental design and equality-constrained least squares on a simplex. This is **weight fitting with fixed skeleton and four explicitly given candidates per vertex**, not an auto-rigger that discovers skeletons, joints, correspondence, or influences. No engine or asset changes.

## Model
A known posed skin matrix maps each rest point into mesh-local position q_{pj}, and linear blend skinning predicts y_p=Σ_j w_j q_{pj}, with w>=0 and sum 1. Write w=1/4+H x with orthonormal Helmert H. For each vertex and pose form A_p=Q_p H, G_p=A_p^T A_p. Greedily choose eight training poses maximizing the sum of per-vertex logdet(G_selected+lambda I), lambda=.01 mean pose trace(G)/3, ignoring identically zero blocks. Only rest positions, candidate joints and training skin matrices determine this selection. Baseline chooses chronological uniform poses at evenly spaced indices; full training is a higher-budget reference, not equal-cost. 
Fit each vertex using all 15 nonempty active supports of four weights. Use twice-reorthogonalized modified Gram-Schmidt QR for affine face least squares, conservatively refuse rank-deficient full candidate simplex (relative column norm cutoff 1e-10), discard infeasible faces beyond numerical tolerance, choose smallest measured residual among feasible faces. This is numeric, not a certified exact solution; no arbitrary precision. Candidate support choice is frozen. 
The determinant/inverse-trace quantity det(G)/e2(G) is a mathematical lower bound on lambda_min for positive-definite exact G. Binary64 calculation here is merely a conditioning estimate. With exact constrained least squares, true feasible weights and known coordinate-wise training observation error bounded by epsilon, projection onto the feasible response set is nonexpansive, hence ||w_est−w_true||₂ <= epsilon sqrt(3n)/sqrt(lambda_min). The estimated bound uses lower eigen estimate, flags >.15 as low-information, but this is **not a rigorous confidence or acceptance bound** in this implementation. Stronger bounded-noise estimate may worsen with extra samples even when observed RMS improves. Unknown real noise means no such metric. This diagnostic returns all solved fits' aggregate errors regardless of low-information flag.

## Synthetic validation
Run `node run.cjs --synthetic` and compare results.json. Exact core executed in V8; local CLI not executed by author. Four families ×12 seeded hierarchical four-joint rigs, 20 vertices/rig, 48 chronological training and 12 separately sampled held-out poses. Skin matrices formed by hierarchical affine composition; reference posed positions generated independently by directly rotating/translating the point through its ancestor chain, then applying exact known synthetic normalized weights. Training coordinate noise ±.0005; heldout reference not noisy. Candidate sets contain true support, including one-hot, two-influence, and dense weights; this is a best-case known skeleton/support test. 
- Mixed motions: 8 selected vs uniform held-out RMS .000119758 vs .000140901, weight RMS .0215536 vs .0217532; 9/12 rigs improve and 3/12 worsen. Full48 better (.000063843 heldout RMS). 
- Deliberately correlated training clips with sparse independently exciting frames between uniform sampling indices: .000105040 vs .003326949 held-out RMS, .0188621 vs .377429 weight RMS. All12 improve; full48 heldout .000105008. This artificial rare-motion fixture shows what identifying motions can do, not expected real-world gain.
- Weak motions: .000091920 vs .000104770 held-out RMS, but .623830 vs .643861 weight RMS; all 240 low-information. This shows low positional error can conceal completely wrong weights when held-out movements are also weak. Full48 reduces weight RMS to .466814, still poor.
- Duplicate-response joint pair: all 240 vertices refused by each method, no invented fitted results. 
- Six malformed inputs rejected. Replacing all held-out observations and reference weights leaves selected training IDs and training-fit metrics unchanged. Missing independent weight reference returns zero weight-sample count and null error; no noise bound means low-information estimate absent. No claim of universally better selected poses.

## Anonymous local adapter
No real assets are included or accessed. To run a local trial, create an untracked JSON file on the authorized computer and invoke
```
node run.cjs --input <local-json> --budget 8
```
The process uses only the explicitly provided local file (regular file ≤16 MiB), no network, no persistence, prints aggregate JSON only, no vertex IDs, transforms, positions, candidate IDs, chosen pose IDs, input paths, or raw weights. Errors are generic. Keep input and raw reference outputs local; do not upload them to Mathdot. Pure JS finite inputs bounded: 3–128 poses, 4–32 bones, 1–256 vertices, each vertex exactly four distinct candidate bone indices, 12 matrix scalars per bone bounded by ±1e4, rest coordinates ±1e4, observations ±1e8. Budget 2..number of train poses. This small study is not a full asset importer.

Schema (illustrative, not a complete usable payload):
```json
{
 "schema": 1,
 "observation_source": "independent_native",
 "weights_source": "independent_reference",
 "noise_bound": 0.0005,
 "poses": [
   {"split":"train", "skin":[[1,0,0,0,0,1,0,0,0,0,1,0]]},
   {"split":"heldout", "skin":[[1,0,0,0,0,1,0,0,0,0,1,0]]}
 ],
 "vertices": [
  {"rest":[0,0,0],"joints":[0,1,2,3],
   "observed":[[0,0,0],[0,0,0]],
   "reference_weights":[1,0,0,0]}
 ]
}
```
Actual payload needs all bones in each pose, all observed points in pose order, ≥2 train plus ≥1 heldout, and the caps above. Skin matrices must be row-major 3×4 affine matrices mapping original rest mesh-local vertex to current posed mesh-local vertex, including original inverse-bind and mesh coordinate convention; not bare bone local/global transforms. Optional noise_bound is independently justified per-coordinate bound in these same position units; omit if unknown. Optional reference_weights requires weights_source="independent_reference" and four nonnegative weights summing to one, in given candidate order. Include only when original full influence support genuinely covered; do not truncate eight influences, renormalize incomplete support, or call self-derived weights ground truth. Omit field for unknown/incomplete truth; incomplete support may still show positional mismatch. The source attestation is supplied by caller and cannot be verified by this diagnostic.

## Actual rig protocol, pending authorized execution
1. Prepare original well-rigged synthetic/real asset in an authorized local reference workflow. Freeze mesh vertex correspondence and the candidate joints produced by the auto-rigger **before** looking at held-out poses or reference weights. If evaluating known-rig recovery, use original full skin weights as independent reference; if candidate joint set differs, include only complete support for weight error and track omitted-reference percentage. Four-influence scope only. Actual auto-rigger bone placement, skeleton taxonomy, envelope assignment and missing candidates require separate evaluation.
2. Export original rest positions and applied 3×4 mesh-local skin matrices from authoritative rig transform/inverse-bind path. Confirm convention with identity rest and a known single-joint rigid transform, including nonidentity parent/mesh transform. Use evaluated production skinned geometry via independent native GPU/CPU readback or independent original rig evaluator for observed positions; do not generate these observations by calling this fitting script on its own predicted weights. Match original vertex topology/IDs locally, freeze sampled vertices before selection, include joint bends, fingertips, seams, weak articulation, high-twist/large-bend motions and ordinary locomotion. Preserve units.
3. Split by disjoint animation clips or nonoverlapping motion sequences before looking at results. Candidate training poses may be selected using only training rest and skin matrices. Heldout clips must include independent movements that distinguish candidate bones (near-identical poses cannot identify weights). Keep training observation count equal for uniform/selected, report full budget separately. Avoid fitting or selecting on heldout vertices' native results. Compare skin modes only against the matching linear blend model; dual-quaternion, corrective morphs, non-affine effects can create irreducible discrepancy and must be identified separately, not called weight error.
4. Repeat with multiple fixed clip splits and region-stratified vertex samples, predeclare acceptable absolute and normalized-to-limb-length deformation errors and reference-weight error thresholds; report rank refusal, low-information if independently justified noise known, weight-reference coverage, median/p95/worst region held-out errors and fit costs. Results emitted here aggregate vertices; run separate anonymous strata locally if needed. Independently render and inspect silhouette, joint collapse/stretch, cloth and facial motion. Report aggregate metrics only; no private identifiers or raw geometry in repo. 
5. Promote to optional offline auto-rig candidate only if truly independent references show better per-region heldout deformation and weight fidelity without losses beyond stated tolerances, and runtime/asset preprocessing cost justified. A visually plausible reference rig does not itself establish anatomical correctness. Without original weights or independent posed observations, do not claim auto-rigging accuracy. Current synthetic result is identifiability and constrained known-support fitting evidence only.
