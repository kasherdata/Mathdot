# Constrained inverse corrective morphs and impossible-pose QA

Research only, offline authoring / diagnosis; no engine source, default, wrapper, automatic rig or private character asset changes. No GPU execution or physical user PC. Synthetic known-target examples, not actual character quality evidence. No normal/tangent correction, topology/self-intersection, multi-morph interaction, skeletal weight automatic fitting, arbitrary transforms or runtime interpolation guarantee.

Sources:
* Mathdot scene/3d/mesh_instance_3d.cpp blob96c7f5ebe9273135d6cdfe01b0650f35f995a383 lines546–699 native blendshape bake, lines715–865 native skeleton bake. Official Godot 6b1d9928d blob26ad1713fda40d6bf6395f71adff0988923e30ed contains same relevant relative position blend and weighted position/remainder expressions.
* Current Mathdot RD shader skeleton.glsl blob fd072378b8a6d3248d7533d68cdede2af6a47946 lines310–390: position blend BEFORE bone-weight sum; keep_volume optional distinct path. Current scene/3d/skeleton_3d.cpp blob c1cd14f501dd12d79c4c4ed8d06ef636e8662b82.
* Prior art: [SIGGRAPH 2014 Skinning course: Example-based Shape Deformation](https://www.skinning.org/example-based.pdf) and [Smooth Skinning Decomposition with Rigid Bones](https://graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html). This is an application of standard SVD trust regions, convex QCQP and Lagrangian bounds, not a new skinning theorem.

## Math and safety scope

One relative corrective morph delta in rest space, one scalar authored activation t_j per pose. For vertex p, ordinary linear-blend positions use A_j=sum_i w_i R_ji, translation sum_i w_i t_ji. A morph changes posed position by B_j delta, B_j=activation*A_j. Hold authored weights/transforms and target examples fixed. Shader weights are packed UNORM16; require actual packed weights sum to65535, so the native CPU skeleton bake's remainder identity and shader weighted position agree algebraically. Refuse nonunit native sums, keep-volume path, alternate skin modes. Synthetic transforms here are rigid rotations about origin, zero translations. Translation cancels from corrective residual if fixed, not natively tested here. Relative morph activation above native 1e-4 deadzone. Do not infer activation or target pose from a static mesh.

Minimize ||M delta-r||² where M stacks B_j and r is target minus ordinary LBS, subject to ||delta||≤authored radius R=45mm. SVD M=U S Vᵀ: unconstrained pseudoinverse if feasible; otherwise delta=V diag(s_i/(s_i²+lambda)) Uᵀr, lambda≥0 monotonically chosen by bisection to fit radius. Ordinary SVD radial clip and strong60-value ridge grid (same training data and radius) compared. Adaptive ridge with exactly chosen lambda is mathematically same optimum, no superiority claim. Independent SLSQP solver in unit ball validates trust result. Absolute singular threshold1e-13 in pseudoinverse, binary64 arithmetic, not a general directed-rounding proof.

For every training pose along chosen delta, SSE no worse than raw if 0≤alpha≤2 dot(r_j,B_j delta)/||B_j delta||² when denominator positive. Intersection yields conservative line guard, zero when contradictory. Stronger per-pose convex QCQP minimizes aggregate SSE subject to separate no-worse training residual balls and rest-space radius. Generate candidate using SLSQP, then radial and line feasibility validation, fallback to original line guard. Numerical Lagrangian dual check: for nonnegative multipliers, L=f−sum mu*g; quadratic Hessian positive definite, lower bound c−hᵀH⁻¹h. Require normalized gap ≤2e-6 (observed max2.904e-10); no claimed outward interval cert. Independent per-pose trust region lower bound ||r||²−lambda R²−sum((s_i c_i)²/(s_i²+lambda)) distinguishes unreachable target at given radius; flag only if numerical lower bound exceeds stated 2mm tolerance squared plus1e-12. Valid in real arithmetic, floating-point numerical margin rather than formal outward proof. QA flag conditional on authored target, pose, model and radius.

## Synthetic results

1400 cases ×7 families, 200 each, exact integer skin weights sum65535. 84 independent constrained SLSQP comparisons: zero objective disagreement >2e-8, max normalized gap2.489e-11, max KKT residual2.421e-16, no observed radius or training guard violation > declared numerical margins. 45mm bound means actual recoverable deformation, not arbitrary large correction.

| family | ordinary LBS heldout RMS mm | naive SVD | radial clip | strong ridge | trust region | line guard | all-pose QCQP |
|---|---:|---:|---:|---:|---:|---:|---:|
| planted feasible |10.435|~0|~0|~0|~0|~0|~0|
| planted cap-limited |39.664|~0 (unsafe)|22.471|21.969|21.947|21.947|21.947|
| moderate twist volume target |49.455|30.045 (unsafe)|40.991|40.991|40.991|40.995|40.996|
| near-collapse twist |96.457|75.955 (unsafe)|93.602|93.602|93.602|93.602|93.602|
| noisy planted |10.988|2.866|2.866|2.866|2.866|6.922|4.808|
| deliberately reversed unseen target |10.958|21.915|21.915|21.915|21.915|21.915|21.915|
| contradictory training poses |10.879|3.168|3.168|3.168|3.168|10.879|10.879|

Naive SVD corrections peak135mm cap-limited,225mm moderate twist,767mm near-collapse; all bounded alternatives max45mm. Trust region only marginally beats stronger ridge grid in capped family (train17.84265→17.83880mm); it does not justify a new engine method. 329 unconstrained-per-pose trust fits harmed at least one training pose, line guard no observed training regression but267 cases had heldout per-pose regressions. QCQP 329 attempted,327 numerically dual accepted,135 significant training improvement over line guard (11 twist,113 noisy,11 contradictory tiny), noisy training RMS5.6938→3.9953mm and holdout6.9215→4.8084. Yet unseen motion remains uncertain (95 noisy QCQP cases per-pose holdout regressions, deliberately reversed family all200). Training correctness is not generalization. Strict author choice can refuse contradictory cases; no automatic promotion.

5512 individually unreachable target poses flagged at authored2mm tolerance and45mm correction radius by numerical lower bound (2196 capped,1502 moderate twist,1598 severe,84 noisy,132 contradictory). Exact collapse analytic nullspace preserves ≥30mm residual even with bounded correction; tiny singular values1e-9/1e-5 barely improve. Zero activation no-op. A pre-skin corrective cannot recover missing directions of a singular deformation; no huge morph recommendation.

**Strong alternative for real twist:** existing Mathdot keep-volume blends rotation quaternions and scale. Independent pure-rotation specialization (normalized weighted quaternion, same hemisphere, zero translation/scale) against synthetic slerp target gives moderate heldout3.048mm and near-collapse .000585mm, vastly better than LBS corrective. This is a CPU model of the existing shader specialization, not native GPU result or general dual quaternion guarantee. If twist volume is the primary issue, test existing keep-volume on real assets first rather than enlarging morphs.

## Actual native CPU validation and limits

Official Godot headless preflight actual ArrayMesh relative blendshape CPU bake worked; native MeshInstance3D skeleton bake failed in dummy renderer because no valid registered skeleton RID. Retained explicit failure log; do not call CPU skin emulation native rendered skinning.

Actual native ArrayMesh packed weight readback, relative morph bake, Skeleton3D CPU global pose Basis and separate numerical weighted transform evaluation: 56 synthetic vertices × full authored pose activations =632 checks, PASS. First full4-influence run and second alternating4/8 (8 duplicates each bone with split integer code weights, not independent eight-bone geometry) passed. Native packed weights exactly sum65535. Native morph readback equals expected float32, pose basis max3.265e-7, separate weighted position max2.982e-8m vs Python model, CPU remainder-vs-shader algebra max3.809e-8m; actual float32 morph norm max45.0000018mm (rounding tolerance explicit). Nonunit control native weights sum.6999924; unit vertex remainder-vs-shader difference .3000076m, correctly excluded. No actual GPU or native skeleton bake success. Matching real renderer, normal/tangent/shape topology, full deformation and real held-out animation tests required.

## Reproduce

```sh
python fit.py
godot --headless --path . -s probe.gd
```
NumPy/SciPy1.17 used. Fixed deterministic generator. For locked native fixture, concatenate compressed parts `cat fixture.json.gz.part* | gzip -d > fixture.json`, verify fixture.sha256. preflight.gd expected dummy skeleton bake refusal; do not treat as acceptance. Prior trust-only algorithm and log, initial SciPy read-only-array diagnostic, four-influence native probe/log retained. No private assets. HOLD automatic correction; consider authoring QA plus guarded fit with actual authored target examples only, and strong existing keep-volume test.
