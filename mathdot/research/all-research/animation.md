# Animation, rigging and skinning

79 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Works on paper (37)

<a id="authored-correlated-morph-bounds"></a>
**Authored correlated blendshape support bounds (research only).** Tighter boxes for blend shapes whose weights are tied together. No violation in 38 million samples. Helps culling only.  
*From its notes:* This is a local opt-in static envelope for a mesh with explicitly known immutable blendshape arrays and an enforced authored weight contract, without active skeleton/other vertex deformation. … Disjoint groups of controls each constrained sum q=1. … Native offline greedy vs 81 corner exhaustive roughly 5.5–28x depending profile, 729 corners ~180x on smaller test; normalized 7 corners greedy slower (2.44ms vs 1.13ms); no performance claim for engine runtime.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L3870-L3892), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/OneLift/ComparisonOperator/GluedForms.lean#L25-L45)  
*Where:* [`mathdot/research/authored-correlated-morph-bounds`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/authored-correlated-morph-bounds), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="conditional-medial-joint-deformation"></a>
**Conditional medial clearance and endpoint-constrained joint deformation.** Keep volume at bent elbows and knees with pivot points from the inside of the limb.  
*From its notes:* Numpy/scipy required for diagnostic math; … Blender 4.3.2 Cycles CPU, actual 384-square 64-spp stills. … Ellipses: 80/80 geometric acceptance, median error .020mm medial vs .011mm box/.015mm area; ordinary simple methods win. … Ambiguous same-surface with intentionally noncentral authored inner core: all80 geometric gates admit incorrectly if treated as anatomy; median center error ~10mm, P95 16.56mm.  
*Sources:* [people.csail.mit.edu/jovan/assets/papers/baran-2007-ara.pdf](https://people.csail.mit.edu/jovan/assets/papers/baran-2007-ara.pdf), [users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.html), [la.disneyresearch.com/publication/skinning-with-optimized-co](https://la.disneyresearch.com/publication/skinning-with-optimized-cors/), [researchportal.bath.ac.uk/en/publications/implicit-skinning-](https://researchportal.bath.ac.uk/en/publications/implicit-skinning-real-time-skin-deformation-with-contact-modelin/)  
*Where:* [`mathdot/research/conditional-medial-joint-deformation`](https://github.com/kasherdata/Mathdot/tree/721fd4debc885bc664383cd358694e074c920446/mathdot/research/conditional-medial-joint-deformation), branch `review/conditional-medial-joint-deformation`, commit 721fd4debc, 2026-12-30

<a id="constrained-corrective-morph-qa"></a>
**Constrained inverse corrective morphs and impossible-pose QA.** Compute corrective shapes for bent poses, and detect poses where no correction can work.  
*From its notes:* Synthetic known-target examples, not actual character quality evidence. … No normal/tangent correction, topology/self-intersection, multi-morph interaction, skeletal weight automatic fitting, arbitrary transforms or runtime interpolation guarantee. … 5512 individually unreachable target poses flagged at authored2mm tolerance and45mm correction radius by numerical lower bound (2196 capped,1502 moderate twist,1598 severe,84 noisy,132 contradictory).  
*Sources:* [skinning.org/example-based.pdf](https://www.skinning.org/example-based.pdf), [graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html](https://graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html)  
*Where:* [`mathdot/research/constrained-corrective-morph-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/constrained-corrective-morph-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="convex-morph-orientation"></a>
**Exact projected orientation over a convex blend of three poses.** Find triangles that fold over only when three shapes are mixed, which pair tests miss. Offline check.  
*From its notes:* A mesh importer or offline rig/morph validation tool could inspect a triangle across three authored states under convex weights (nonnegative, sum 1). … Project all three states onto one explicitly chosen, fixed, consistently oriented local 2D tangent basis. … Never quantize arbitrary floating points just to claim correctness: arbitrary native floating inputs need proven error enclosures or exact dyadic/rational representation. … Take (10000,0),(-10000,10000),(-10000,-11000), h=1.  
*Sources:* [doi 10.1016/j.jcp.2012.08.051](https://doi.org/10.1016/j.jcp.2012.08.051), [gmsh.info/doc/preprints/gmsh_curved2_preprint.pdf](https://gmsh.info/doc/preprints/gmsh_curved2_preprint.pdf), [orbi.uliege.be/handle/2268/128340](https://orbi.uliege.be/handle/2268/128340)  
*Where:* [`mathdot/research/convex-morph-orientation`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/convex-morph-orientation), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="dissipative-visual-oscillator"></a>
**Passive quintic visual oscillator: exact dissipative split (HOLD, strong narrow result).** A springy visual motion that never gains energy at any frame rate.  
*From its notes:* This tells neither numerical stability nor physical accuracy. … stiff linear .00001265 / .0152918 / .0001467 (hybrid ~11.6x lower error than four) … stiff nonlinear .0006483 / .0503052 / .0030600 (hybrid ~4.7x lower than four) … Hybrid median213ms, one-step SDIRK2 311ms (~1.46x), four-substep SDIRK2 1162ms (~5.46x).  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/143.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/QuinticLienard.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/Conductivity.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/HarmonicGrowth.lean) and 1 more in the notes  
*Related:* [motion-blur](camera.md#motion-blur)  
*Where:* [`mathdot/research/dissipative-visual-oscillator`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/dissipative-visual-oscillator), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-animation-continuous-bound"></a>
**Continuous orientation bound for linear quaternion key reduction.** Drop rotation keys with a proven error between keys, not only at them.  
*From its notes:* The optional experiment below is a deliberately narrow, plain-linear orientation reducer with an ideal-arithmetic continuous-segment bound and guarded metadata. … It does not change native animation, compression, physics, assets, importer defaults or runtime. … Midpoint error .011048319 radians exceeds .01. … The prototype tries blocks of at most 256 source intervals, checks the bound on each original subinterval, and splits at the worst failing interval until accepted.  
*Sources:* [doi 10.1145/325334.325242](https://doi.org/10.1145/325334.325242), [doi 10.1016/S0146-664X(72](https://doi.org/10.1016/S0146-664X(72)  
*Related:* [proof-cached-slerp](#proof-cached-slerp), [frontier-hermite-error-gate](#frontier-hermite-error-gate), [c/animation-rotation-optimize](#c-animation-rotation-optimize)  
*Where:* [`mathdot/research/frontier-animation-continuous-bound`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-animation-continuous-bound), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-bezier-inverse-free"></a>
**Conditional inverse-free cubic Bézier animation evaluation (HOLD).** Evaluate some Bezier animation curves without solving for time, inside a tolerance.  
*From its notes:* An offline explicit-tolerance evaluator for monotone ordered cubic time handles, not a default runtime patch. … If fail, exact rational de Casteljau split at half, recertify both halves; at most 2 subdivision levels, fail closed. … Strong exact-trivial + Godot-like comparator 816,704 scalar evals→604,544 (-26.0%); strong exact-trivial + safeguarded Newton 613,016→546,710 (-10.8%). … Strong Godot 816,704→778,432 (-4.69%), strong Newton 684,542→671,112 (-1.96%).  
*Sources:* [doi 10.1016/0167-8396(87](https://doi.org/10.1016/0167-8396(87)  
*Where:* [`mathdot/research/frontier-bezier-inverse-free`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-bezier-inverse-free), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-hermite-error-gate"></a>
**Continuous Hermite curve reduction by acceleration energy.** Error between curve keys bounded by the curve's acceleration.  
*From its notes:* Research inspiration: Alpöge–Claude Lean formalization, PackingAndSobolev.lean, New.sobolev_trace and New.sobolev_trace_cube bound point values with derivatives. … Below is an independent classical Green-function analysis, not a result imported from the number-theory proof. … Integral G=t(h−t)/2 = h²/8; integral G²=t²(h−t)²/(3h) = h³/48. … Hybrid retains 43.0% fewer intervals vs global and 2.42% fewer vs local sup, 11.5% fewer for localized bursts at tolerance .02.  
*Sources:* [github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/An](https://github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/Analysis/PackingAndSobolev.lean)  
*Related:* [frontier-animation-continuous-bound](#frontier-animation-continuous-bound)  
*Where:* [`mathdot/research/frontier-hermite-error-gate`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-hermite-error-gate), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-hierarchy-key-minimax"></a>
**Offline hierarchy-aware bottleneck key selection.** Place shared pose keys by the error at the hands and feet, not per bone: 199 mm worst instead of 251 at 8 keys.  
*From its notes:* Independent synthetic follow-up to Bosun's hierarchy-aware shared pose key selection. … Full DP improves dense max vs hierarchy greedy all 18 runs (8 keys median -13.3%, 12 -17.6%); restricted improves 5/9 and 6/9 respectively, no dense-max regressions observed here. … Restricted can still be up to 1.38× full DP dense error. … Offline Python median encode ~10/16ms greedy, 120/285ms restricted and 1983/1842ms full DP; not an engine throughput measure.  
*Where:* [`mathdot/research/frontier-hierarchy-key-minimax`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-hierarchy-key-minimax), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-rig-pose-information"></a>
**Offline rig pose information and error bound.** Which test poses tell most about skin weights: choose by the determinant of their moments.  
*From its notes:* Source and boundary: Alpöge/Claude formal proof library, SpanningTheorem.lean, header and isSpread_goodPoincare near-isometry and Hilbert–Schmidt moment idea. … Analogy only: classical D-optimal pose selection and small Gram-matrix spectral bounds, not RH proof transfer. … Mean L2 weight errors logdet vs uniform mixed .004799 vs .005524; correlated .006811 vs .027889 (75.6% lower); weak .266604 vs .318114, both unreliable.  
*Sources:* [github.com/lsernau/grh-lean/blob/main/grh/src/New/Spanning/S](https://github.com/lsernau/grh-lean/blob/main/grh/src/New/Spanning/SecondMoment/SpanningTheorem.lean)  
*Related:* [heldout-rig-pose-selection](#heldout-rig-pose-selection), [sparse-weight-fit-qa](#sparse-weight-fit-qa), [skin-weight-envelope-quantization](#skin-weight-envelope-quantization)  
*Where:* [`mathdot/research/frontier-rig-pose-information`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rig-pose-information), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-scalar-key-corridor"></a>
**Exact scalar linear animation-key corridor (offline, HOLD native).** Fewest linear keys for a set error, exactly. Offline.  
*From its notes:* No native engine code or importer defaults changed. … This is a classical minimum-cardinality polygonal approximation for an explicit absolute-error budget, not a claim of new mathematics, nor a result about Riemann hypothesis. … The publisher's abstract explicitly addresses a minimum-vertex approximation using source vertices; the exact rational slope-corridor construction below is independently derived for the time-aligned scalar error metric used here.  
*Sources:* [doi 10.1016/S0734-189X(86](https://doi.org/10.1016/S0734-189X(86)  
*Related:* [frontier-animation-continuous-bound](#frontier-animation-continuous-bound)  
*Where:* [`mathdot/research/frontier-scalar-key-corridor`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-scalar-key-corridor), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-scalar-key-specialist"></a>
**Certified specialist selection for scalar linear animation-key reduction (HOLD native).** Picks a quicker method where it is proven to give the same result.  
*From its notes:* Independent follow-up to the exact scalar key corridor study, which adapts the classical Imai–Iri polygonal approximation problem to a piecewise-linear scalar time function. … Bounded dispatch saves approximately 9.9% proxy and 13.9% measured V8 sum against stronger direct DP-first in this cohort, not universally. … Four extra keys (+0.0039% overall vs direct, maximum one per clip), same continuous error guarantee; cap fallback has no global optimality claim.  
*Sources:* [doi 10.1016/S0734-189X(86](https://doi.org/10.1016/S0734-189X(86)  
*Where:* [`mathdot/research/frontier-scalar-key-specialist`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-scalar-key-specialist), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="frontier-swept-skinning"></a>
**Authored swept-tube skinning specialists (CPU research, opt-in only).** Bend tubes (tails, arms) along a smooth center line, so they keep their volume.  
*From its notes:* This independent synthetic experiment combines an authored longitudinal material coordinate and a prescribed angular profile with a swept-frame centerline. … It does not estimate those inputs for a general character. … Median always-Gauss4 771.46ms vs static specialists 495.89ms (~35.7% faster). … Centerline loop medians 789.29→403.37ms in that run.  
*Sources:* [doi 10.1145/1409625.1409627](https://doi.org/10.1145/1409625.1409627), [la.disneyresearch.com/publication/skinning-with-optimized-co](https://la.disneyresearch.com/publication/skinning-with-optimized-cors/)  
*Related:* [guarded-volume-chain-skinning](#guarded-volume-chain-skinning)  
*Where:* [`mathdot/research/frontier-swept-skinning`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-swept-skinning), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gln-jacobian-suffix-composition"></a>
**Guarded suffix rotation composition for long near-straight IK chains.** Long, nearly straight chains in inverse kinematics: combine rotations from the end. Fewer point turns for long chains only.  
*From its notes:* This is not a new inverse kinematics solver, nor anatomy or convergence improvement. … Native usually does only 1–2 active rotations on close targets; composition would be slower there. … 16-link far target: 76.5% fewer modeled point rotations (65.0% fewer even counting each quaternion composition as one additional rotation unit, not measured CPU cost). … Medium target 66.0% fewer rotation calls (58.7% with extra comps), 8 links 53.7% (33.6% with comps).  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/PositiveForm/Basic.lean#L171-L180)  
*Related:* [jacobian-small-chain-normalization](#jacobian-small-chain-normalization)  
*Where:* [`mathdot/research/gln-jacobian-suffix-composition`](https://github.com/kasherdata/Mathdot/tree/4e26986b9f6866f8b39d03a3c81de3b41be80d47/mathdot/research/gln-jacobian-suffix-composition), branch `review/gln-jacobian-suffix-composition`, commit 4e26986b9f, 2026-12-30

<a id="gln-morph-dictionary-certificate"></a>
**GL_n approximate-span transfer: packed morph-target dictionary with refusal (HOLD native).** Pack blend shapes as mixes of a few, with a test that refuses bad fits; about 61 % fewer reads when shapes are related.  
*From its notes:* Independent finite numerical application. … Source abstract near-span is defined over integer generators and is not a practical compression algorithm. … Candidate coefficient cutoff cannot silently reuse abs(weight)1e−4; include every selected α except certified exact zero, or budget skipped error explicitly. … For normalized raw normal/tangent, source lower length bound using ‖base‖−∑ /w_j/ sup‖shape_j−base‖ minus source rounding/base-factor uncertainty.  
*Sources:* [github.com/constantterm/gln](https://github.com/constantterm/gln), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/ApproximateSpans.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Packing/Value.lean), [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/MorphStressTest) and 1 more in the notes  
*Related:* [guarded-morph-area](#guarded-morph-area)  
*Where:* [`mathdot/research/gln-morph-dictionary-certificate`](https://github.com/kasherdata/Mathdot/tree/4047e3b81574fb4e48fbfca999c67339592f578c/mathdot/research/gln-morph-dictionary-certificate), branch `review/gln-morph-dictionary-certificate`, commit 4047e3b815, 2026-12-29

<a id="gln-skin-differential-covariance"></a>
**GL_n linear-combination bound for differential skinning normals (HOLD native).** Better normals on bent skin from how weights change along the surface.  
*From its notes:* Independent finite model and published prior-art comparison, not claim novel general skinning algorithm. … This avoids runtime neighbor loads but costs static 2×(vec3+scalar)=32 bytes per union-support bone, plus joint IDs and offsets; actual runtime transform reads if extra support. … Approximate gradient storage 8×2.63=21B coefficients per vertex plus IDs/offset, absolute/relative moment32×2.63=84B plus IDs/offset (raw global means, eligible subset varies).  
*Sources:* [github.com/constantterm/gln](https://github.com/constantterm/gln), [vcg-legacy.isti.cnr.it/Publications/2014/TPS14/skin_light.pd](https://vcg-legacy.isti.cnr.it/Publications/2014/TPS14/skin_light.pdf), [skinning.org/direct-methods.pdf](https://skinning.org/direct-methods.pdf), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/UnitaryFactors/Gram.lean)  
*Where:* [`mathdot/research/gln-skin-differential-covariance`](https://github.com/kasherdata/Mathdot/tree/18dea167f411a4eb4b2d4ea50ca7a95396d90b37/mathdot/research/gln-skin-differential-covariance), branch `review/gln-skin-differential-covariance`, commit 18dea167f4, 2026-12-29

<a id="gln-stable-spring-coefficients"></a>
**GLₙ recurrence transfer: stable fractional spring-bone free motion coefficients.** Spring bones with exact step coefficients at any frame time, also near critical damping.  
*From its notes:* Mathdot source #, no source/PC/main/shared edits. node witness.mjs. … CPU correctness/possible coefficient reuse, not FPS claim. … Free integration calculated from geometric fractional-step coefficients at 1846–1865: r=1−d, kept r^s, G=(1−r^s)/d, V=rG, P=(s−V)/d, correction_to_velocity=G/P when P0. … Stable max observed relative 1.69511e-11 (reference numerical error also), zero nonfinite or 5e−8 contradictions; integer recurrence max absolute 3.3651e-11.  
*Sources:* [github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AutomorphicForms/GeneralLinear/Proofs/EigenvectorFromZeros/JacobiTrudi/OperatorNorm.lean)  
*Where:* [`mathdot/research/gln-stable-spring-coefficients`](https://github.com/kasherdata/Mathdot/tree/c65bb1c22ce83c2858a05205616b056fa3b7a7ce/mathdot/research/gln-stable-spring-coefficients), branch `review/grumbus-gln-stable-spring-coefficients`, commit c65bb1c22c, 2026-12-29

<a id="google-morph-support-tiles"></a>
**Exact packed morph support tiles (research only).** Store blend shapes only where they move something: up to 87 % less memory for local shapes, same result.  
*From its notes:* Candidate: losslessly avoid storing/loading identical base fields in normalized facial/mesh morph targets; preserve evaluation order. … Sparse storage 82.9% lower than dense on localized but only 1.2% lower than ordinary mask CSR. … Coherent support 86.8% lower than dense, palette stronger. … Dense cohort ideal 3,735,440 vs dense4,003,840 (6.7% lower) but conservative 5,352,400 (33.7% worse); refuse dense absent measured benefit.  
*Sources:* [arXiv 2606.09785](https://arxiv.org/abs/2606.09785), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2606.09785/Papers/arxiv_2606_09785/TreeOrder.lean#L860-L896), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2606.09785/Papers/arxiv_2606_09785/IntervalTree.lean#L1040-L1068)  
*Where:* [`mathdot/research/google-morph-support-tiles`](https://github.com/kasherdata/Mathdot/tree/c23995a5d4efe0d1e4e120be6522cb147341c7ba/mathdot/research/google-morph-support-tiles), branch `review/google-morph-support-tiles`, commit c23995a5d4, 2026-12-29

<a id="google-shared-quaternion-phase"></a>
**Shared phase streams for authored rigid-joint animation.** Several joints that share one motion store it once: 60 % smaller than separate hinges.  
*From its notes:* ACL rotation formats and ACL shell error metrics describe strong production alternatives: variable bit rate drop-largest and object-space shell metrics. … ACL track compression also documents adaptive quantization. … For normalized normals additionally need lower raw norm (if either raw norm is small, refuse). … 1,312 bytes vs independent hinge 3,264 (59.8% smaller), smallest-three 8,064 and full sampled 18,432.  
*Sources:* [arXiv 2610.14692](https://arxiv.org/abs/2610.14692), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2610.14692/Papers/arxiv_2610_14692/Preliminaries.lean#L480-L532), [nfrechette.github.io/acl/latest/rotation_and_vector_formats/](https://nfrechette.github.io/acl/latest/rotation_and_vector_formats/), [nfrechette.github.io/acl/latest/error_metrics/](https://nfrechette.github.io/acl/latest/error_metrics/) and 1 more in the notes  
*Where:* [`mathdot/research/google-shared-quaternion-phase`](https://github.com/kasherdata/Mathdot/tree/db6369748fa19cf91c05dbc3fd050f0a895715b0/mathdot/research/google-shared-quaternion-phase), branch `review/google-shared-quaternion-phase`, commit db6369748f, 2026-12-29

<a id="grh-affine-tetra-volume"></a>
**Direct GRH review: exact signed tetrahedral volume in one affine morph.** Exact test whether a tetrahedron keeps positive volume while its corners move in straight lines. Very small volumes need an authored margin.  
*From its notes:* Sixth recent dedicated direct-source batch, 42 newly screened modules in six passes, not full corpus intake or Lean replay. … First-order arithmetic determinant and earlier fixed-column determinant products motivated an independently derived elementary determinant polynomial; no proof theorem is applied to game geometry. … A separate rational representation or conservative rounding/error interval is necessary for real floating inputs.  
*Where:* [`mathdot/research/grh-affine-tetra-volume`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/grh-affine-tetra-volume), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="grh-gaussian-rbf-tree"></a>
**Direct GRH review: decay, isolation and guarded Gaussian RBF tree.** Sum many Gaussian influences through a tree with an error limit: 27 to 45 % fewer exponentials on clustered sets, almost nothing on even ones.  
*From its notes:* Seven previously unread GRH modules examined at #; coverage.csv records exact statements and hypotheses, including negative dispositions. … Fresh 3500: no observed bound failures beyond tiny numerical roundoff (max 1.71e−13 absolute numerical miss). … Clustered: first-order 24375 vs pure-drop 43086 exponential calls (43.4% fewer) and centroid 33680 (27.6% fewer), signed clustered 22204 vs40541 (45.2% fewer), line/curve-like104037 vs146265 (28.9% fewer).  
*Where:* [`mathdot/research/grh-gaussian-rbf-tree`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/grh-gaussian-rbf-tree), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-local-diffusion"></a>
**Guarded local diffusion correction (research-only; HOLD).** After a local edit, update spread weights only nearby and check the whole result, else solve again.  
*From its notes:* This is an independently authored offline research fixture, not an engine integration. … Pick an index i attaining the largest absolute error. … Six fixtures, each with 24 deterministic xorshift seeds, include 48×48 four-neighbor graphs with randomized positive conductances, a separate 37×53 anisotropic graph family with variable masses and random diagonals, sparse point/cluster sources, dispersed signed sources, stiff coupling, and dense forcing.  
*Sources:* [doi 10.1016/0024-3795(75](https://doi.org/10.1016/0024-3795(75), [arXiv 2609.12076](https://arxiv.org/abs/2609.12076), [arXiv 2608.16339](https://arxiv.org/abs/2608.16339), [github.com/lsernau/grh-lean/blob/main/grh/src/New/Spanning/B](https://github.com/lsernau/grh-lean/blob/main/grh/src/New/Spanning/Bessel/SchurBound.lean) and 1 more in the notes  
*Where:* [`mathdot/research/guarded-local-diffusion`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/guarded-local-diffusion), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-morph-area"></a>
**Guarded true 3D triangle area over convex morphs (research only).** Prove that a triangle keeps its true 3D area over all mixes of blend shapes.  
*From its notes:* This complements the earlier fixed-reference projection test: a signed projected area can cross zero merely because a healthy triangle turns edge-on. … It does not prove physical area collapses. … Certificates of all leaves imply the global lower bound is their minimum; witnesses give exact original convex weights and area ratio; depth/work limit produces UNKNOWN and no global bound. … Do not use a convex envelope when it includes semantically disallowed poses.  
*Sources:* [doi 10.1016/j.jcp.2012.08.051](https://doi.org/10.1016/j.jcp.2012.08.051), [orbi.uliege.be/bitstream/2268/128340/1/jcp.pdf](https://orbi.uliege.be/bitstream/2268/128340/1/jcp.pdf)  
*Related:* [gln-morph-dictionary-certificate](#gln-morph-dictionary-certificate)  
*Where:* [`mathdot/research/guarded-morph-area`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/guarded-morph-area), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="guarded-volume-chain-skinning"></a>
**Guarded minimum-jerk volume-chain skinning (conditional authored specialist).** Smooth bends that keep the volume for tubes such as tails, tentacles or hoses. Only for straight, connected bone chains.  
*From its notes:* Independent C³ minimum-jerk quintic centerline from only sampled bone poses, volume-preserving axial/radial map and compact analytic normal table. … Strong native LBS/DQ and published optimized center-of-rotation controls; authored alternative valid shapes and global self-contact falsify universal claims. … Uniform all-gamma guard uses max scale ratio sqrt(upper λ) to tighten safe volume guard; all three representative final minjerk high poses pass (C² elbow fails stricter margin).  
*Sources:* [users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometri](https://users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometric.html), [la.disneyresearch.com/publication/skinning-with-optimized-co](https://la.disneyresearch.com/publication/skinning-with-optimized-cors/), [s3-us-west-1.amazonaws.com/disneyresearch/wp-content/uploads](https://s3-us-west-1.amazonaws.com/disneyresearch/wp-content/uploads/20160705174939/Real-time-Skeletal-Skinning-with-Optimized-Centers-of-Rotation-Paper.pdf#page=4), [vcg-legacy.isti.cnr.it/Publications/2014/TPS14/skin_light.pd](https://vcg-legacy.isti.cnr.it/Publications/2014/TPS14/skin_light.pdf)  
*Related:* [frontier-swept-skinning](#frontier-swept-skinning)  
*Where:* [`mathdot/research/guarded-volume-chain-skinning`](https://github.com/kasherdata/Mathdot/tree/8b57874ec593de83e32ae97dd0544ec6a789fda3/mathdot/research/guarded-volume-chain-skinning), branch `review/guarded-volume-chain-skinning`, commit 8b57874ec5, 2026-12-30

<a id="heldout-rig-pose-selection"></a>
**Held-out rig pose selection and constrained weight recovery (research only).** Choose the poses for fitting skin weights so that they tell the most, then test on other poses.  
*From its notes:* Follow-up to frontier-rig-pose-information. … The earlier Alpöge/Claude proof-inspired moment/conditioning idea is an analogy only; this uses classical D-optimal experimental design and equality-constrained least squares on a simplex. … This shows low positional error can conceal completely wrong weights when held-out movements are also weak. … Missing independent weight reference returns zero weight-sample count and null error; no noise bound means low-information estimate absent.  
*Related:* [frontier-rig-pose-information](#frontier-rig-pose-information), [sparse-weight-fit-qa](#sparse-weight-fit-qa), [skin-weight-envelope-quantization](#skin-weight-envelope-quantization)  
*Where:* [`mathdot/research/heldout-rig-pose-selection`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/heldout-rig-pose-selection), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="multipose-morph-importer"></a>
**Offline exact projected orientation validator for explicit glTF morph-pose envelopes.** Script that checks a glTF file for triangles that flip in any mix of blend shapes.  
*From its notes:* Standalone Python 3.12 standard-library research tool. … It reads one explicitly selected mesh primitive in a local self-contained GLB and a local authored pose envelope; it writes a JSON report only when requested. … projected_nonpositive: a specific legal convex blend has projected area =0. … Process exit codes: 0 only if every triangle certifies positive, 1 if nonpositive witness exists and no unknowns, 2 if any unknown or unsupported input/output failure.  
*Sources:* [doi 10.1016/j.jcp.2012.08.051](https://doi.org/10.1016/j.jcp.2012.08.051), [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)  
*Where:* [`mathdot/research/multipose-morph-importer`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/multipose-morph-importer), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="multipose-morph-orientation"></a>
**Exact projected orientation over arbitrarily many authored convex poses.** The math for it: test all mixes at once through pairs of side vectors.  
*From its notes:* Original synthetic integer-coordinate tests, no engine or asset edits. … An offline rig/import validation tool may certify a given triangle's strict signed projected area for any convex blend of m authored poses or blendshapes. … A failure can contain a concrete rational-weight witness supported on at most three poses. … Dense enumeration is slower despite fewer triples, so adaptive uses 41,664 straight loop triples.  
*Sources:* [doi 10.1016/j.jcp.2012.08.051](https://doi.org/10.1016/j.jcp.2012.08.051), [doi 10.1007/s10898-006-9037-9](https://doi.org/10.1007/s10898-006-9037-9), [gmsh.info/doc/preprints/gmsh_curved2_preprint.pdf](https://gmsh.info/doc/preprints/gmsh_curved2_preprint.pdf), [raw.githubusercontent.com/leanprover-community/mathlib4/mast](https://raw.githubusercontent.com/leanprover-community/mathlib4/master/Mathlib/Analysis/Convex/Caratheodory.lean)  
*Where:* [`mathdot/research/multipose-morph-orientation`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/multipose-morph-orientation), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="openai-karcher-polynomial-gate"></a>
**Certified close-set Karcher rotation averaging with a positive polynomial.** Average of close rotations by a polynomial with a proven error, without sines.  
*From its notes:* Comparison target is native finite four-step result rather than mathematical minimizer outside close-set domain. … All ≥3-input wide and half-turn cohorts refused (96 each per tolerance), native fallback matches exactly in model. … Actual direct two-input SLERP baseline could win with no need for new gate. … Relaxed cheaper vs quality 907/280/13 vs536/651/13, RMSE .000230 -9.17e-6 (96.0% lower), both remove11968/12256 (97.7%) log calls; all zero bounds violations.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Weak-Hessian-bounds-along-every-geodesic-in-RCD-spaces-September-24-2026/build/main.tex), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Weak-Hessian-bounds-along-every-geodesic-in-RCD-spaces-September-24-2026/build/sections/every-geodesic.tex#L12-L95)  
*Where:* [`mathdot/research/openai-karcher-polynomial-gate`](https://github.com/kasherdata/Mathdot/tree/593a7e4e12e970f1c484fde978476820dfa76203/mathdot/research/openai-karcher-polynomial-gate), branch `review/openai-karcher-polynomial-gate`, commit 593a7e4e12, 2026-12-30

<a id="proof-bezier-grid-range"></a>
**Discrete Bézier range certificate for explicitly bounded scalar animation QA (review only).** Prove that a Bezier curve stays in a range on all frames.  
*From its notes:* Fritsch & Carlson, Monotone Piecewise Cubic Interpolation, SIAM J Numer Anal 17 (1980), 238–246, DOI 10.1137/0717021. … Actual publisher abstract screened: characterizes cubic monotonicity and constructs shape-preserving interpolation. … This is the standard finite-calculus motivation. … For a two-key scalar Bézier segment, strict increasing time coordinate makes the ideal implemented interpolant piecewise linear in time between parameter nodes k/N, N=1024, including endpoints.  
*Sources:* [epubs.siam.org/doi/abs/10.1137/0717021](https://epubs.siam.org/doi/abs/10.1137/0717021), [cin.ufpe.br/~mdlm/files/Farin-5a_edicao.pdf#page=83](https://www.cin.ufpe.br/~mdlm/files/Farin-5a_edicao.pdf#page=83)  
*Where:* [`mathdot/research/proof-bezier-grid-range`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-bezier-grid-range), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-cached-slerp"></a>
**Bounded midpoint polynomial for cached quaternion segments — RESEARCH/HOLD.** Rotation between two stored keys by a short polynomial with a proven error.  
*From its notes:* Native shortest sign selection and near-linear branch remain authoritative. … Not slerpni and not spherical cubic interpolation. … Candidate for repeated sampling of immutable adjacent normalized animation keys only, not generic API replacement. … Refuse extrapolation, nonunit, nonfinite, invalid or stale cache, changing keys, near-native-linear branch and unsupported precision; ordinary native slerp fallback.  
*Sources:* [doi 10.1080/2151237X.2011.610255](https://doi.org/10.1080/2151237X.2011.610255), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/SpecialFunctions/Trigonometric/Series.lean), [geometrictools.com/Documentation/FastAndAccurateSlerp.pdf](https://www.geometrictools.com/Documentation/FastAndAccurateSlerp.pdf)  
*Related:* [frontier-animation-continuous-bound](#frontier-animation-continuous-bound)  
*Where:* [`mathdot/research/proof-cached-slerp`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-cached-slerp), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-modal-sign-certificate"></a>
**Exact modal sign certificate for authored animation/physics response.** Prove that a swinging motion never changes direction in a time span.  
*From its notes:* Relevant to offline validation of fixed-step authored fading modal responses (camera/spring envelope, procedural animation control, nonnegative activation weights). … No arbitrary physics contact skipping, no guarantee between sample times or on a mutable simulation. … Inspected source states integral recurrence, bounded order/height, nonzero roots, class-form, nondegenerate root ratios; sign dominance after tower-five threshold using power-sum lower bounds.  
*Sources:* [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Theorems/Positivity.lean#L135-L149), [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Corollaries/PowerSum/Recurrence/Dichotomy.lean#L37-L65), [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/Theorems/Skolem.lean)  
*Where:* [`mathdot/research/proof-modal-sign-certificate`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-modal-sign-certificate), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-tree-tangent-projection"></a>
**Tree-structured minimum-energy tangent velocity projection.** Smallest correction of joint speeds in a tree of bones, in linear time.  
*From its notes:* Independent finite numerical experiment, no engine change. … Actual theorem relationTangentSpace_le_span_isShort concerns number fields, integer polynomial relations, height bound, growth scales, finite dimension, WittVanishing.HasSmallInterpolants and huge degree/discriminant threshold. … It establishes inclusion of a stronger relation tangent space in a span of short vectors in a weaker tangent space. … This arithmetic theorem is not a runtime constraint solver.  
*Sources:* [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Vojta/ShortBasis/Main.lean#L150-L162), [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/Vojta/TangentVectors/Main.lean)  
*Where:* [`mathdot/research/proof-tree-tangent-projection`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-tree-tangent-projection), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="raw-dec07-quaternion-micro-angle"></a>
**Quaternion near-identity relative angle: subtract first to avoid product cancellation.** Very small rotation angles: subtract first, then measure. Tens of thousands times less error near zero.  
*From its notes:* Cloud-only source screening and independent finite numerical test. … Original statement templates contain sorry, not proof files; no kernel replay. … AbcInequalityRationals: positive coprime integers a+b=c and radical bound with epsilon and triple-tower constant. … AbcInequalityFields: number fields, heights/radical, nonzero x≠1, degrees and discriminants;  
*Sources:* [github.com/AndrewVSutherland/alpoge-anon-claude/tree/d4095ec](https://github.com/AndrewVSutherland/alpoge-anon-claude/tree/d4095ece07abc1a29b3b774a14932f72dc158b13/statements)  
*Where:* [`mathdot/research/raw-dec07-quaternion-micro-angle`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/raw-dec07-quaternion-micro-angle), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="rig-sectional-feature-qa"></a>
**Bounded synthetic sectional feature-lift QA.** Synthetic test for finding limb sections; no rig tool.  
*From its notes:* Local transverse shaft section planes and identity supplied by synthetic author, not inferred. … Six homogeneous conic features (x²,xy,y²,x,y,1) make ellipse constraints linear; robust inlier fit plus angular support (three axial sections) may recover intended shaft center despite one-sided bulge. … 10 improve or preserve clearance, one loses .492mm under declared half-voxel tolerance; strict no-loss tier only10/11. … Reproduce OPENBLAS_NUM_THREADS=1 python benchmark.py (NumPy/SciPy).  
*Sources:* [arXiv 2204.10129](https://arxiv.org/abs/2204.10129), [people.csail.mit.edu/jovan/assets/papers/baran-2007-ara.pdf](https://people.csail.mit.edu/jovan/assets/papers/baran-2007-ara.pdf)  
*Where:* [`mathdot/research/rig-sectional-feature-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rig-sectional-feature-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="skin-weight-envelope-quantization"></a>
**Skin weight quantization: certified radius-envelope research and native source audit.** Round skin weights for smallest error over all poses: about 12 % better than plain rounding.  
*From its notes:* That witness establishes largest-remainder integer-sum rounding and illustrates that an L2 code-space optimum need not minimize a particular posed vertex error. … Weighted-error numerator increment for ceiling i is R_i(S-2r_i). … Envelope bound strictly lower for 600/2400 U8 and 642/2400 U16; no loss, all remaining equal. … Heldout pose RMS improved about12%; per-pose error worsened on 1,758/28,800 U8 and1,829/28,800 U16, improved on5,416/5,862 and equal on remaining.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skinned-me](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skinned-mesh-attributes)  
*Related:* [frontier-rig-pose-information](#frontier-rig-pose-information), [planar-quantization-orientation-guard](geometry.md#planar-quantization-orientation-guard), [skin-weight-simplex-quantization](#skin-weight-simplex-quantization)  
*Where:* [`mathdot/research/skin-weight-envelope-quantization`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/skin-weight-envelope-quantization), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="sparse-weight-fit-qa"></a>
**Bounded sparse skin weight fitting and identifiability QA.** Fit few skin weights per vertex and show when the poses can't tell the right bones.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d native CPU Skeleton3D bone transforms and native ArrayMesh packed weights supply input/control. … Python research reference median strong solve ~5–70ms/vertex, incremental exact ~3–18ms; not a production optimization, full meshes require batching and much cheaper active set methods. … Correlated train target can be zero with wrong bone influence: exact heldout64/34mm and wrong planted bone mass13.5%/5.15%, strong lower.  
*Sources:* [graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html](https://graphics.cs.uh.edu/ble/papers/2012sa-ssdr/index.html)  
*Related:* [frontier-rig-pose-information](#frontier-rig-pose-information), [heldout-rig-pose-selection](#heldout-rig-pose-selection), [skin-weight-envelope-quantization](#skin-weight-envelope-quantization)  
*Where:* [`mathdot/research/sparse-weight-fit-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/sparse-weight-fit-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="vector-animation-envelope"></a>
**Exact synchronous vector animation envelope — research-only HOLD.** Remove position keys while the whole path stays in a set distance.  
*From its notes:* Distinct follow-up to existing mathdot/research/frontier-scalar-key-corridor and frontier-scalar-key-specialist (same scalar semantics), not a new scalar algorithm or new theorem. … Adds a joint 3D Euclidean position envelope, optional absolute segment-velocity envelope and compulsory contact/event source keys. … Not rotation, hierarchy FK, skinned error or animation compression quantization. … Squared norm = e² D² exactly using BigInt.  
*Sources:* [doi 10.1016/S0734-189X(86](https://doi.org/10.1016/S0734-189X(86), [doi 10.1109/ICDE.2015.7113282](https://doi.org/10.1109/ICDE.2015.7113282), [arXiv 1801.05360](https://arxiv.org/abs/1801.05360), [sciencedirect.com/science/article/pii/B9780444704672500114](https://www.sciencedirect.com/science/article/pii/B9780444704672500114)  
*Where:* [`mathdot/research/vector-animation-envelope`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/vector-animation-envelope), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Right but tiny (2)

<a id="affine-chart-skinning-differential"></a>
**Exact affine-chart skinning differential cache (HOLD, actual native CPU).** Reuse bone blend derivatives across small patches when transforming normals. Exact, no clear gain.  
*From its notes:* Actual paper abstract, introduction §§1.1–1.3, Theorem1.1/Cor1.2, §4 Proposition4.10 and §5 Proposition5.4 statement/initial proof read from exact PDF text. … Neither paper fully read or independently proved. … 4 bones, 3 points: .454/.475/.318 (cache loses). … Dense authored patch cache ~2–3× faster than exact direct derivative, often even cheaper than conventional weighted normal (different fidelity) in this CPU fixture, but no GPU/compiler/memory/actual game performance claim.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Bi-Lipschitz-Coordinates-at-Regular-Points-of-Noncollapsed-RCD-Spaces-September-25-2026/paper.pdf), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Strong-diffeomorphic-approximation-in-three-dimensions-for-1-le-p-le-2-September-24-2026/main.pdf)  
*Where:* [`mathdot/research/affine-chart-skinning-differential`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/affine-chart-skinning-differential), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gln-morph-pair-omission"></a>
**Paired nonzero blendshape omissions under an authored error budget.** Leave out pairs of blend shapes that cancel. Little left after skipping zeros.  
*From its notes:* Public proof source was read as text, not executed or validated. … Unrelated 2 extra omissions are not worth work. … A 64-vertex tile with 32 targets, 20 bytes per represented position+normal+tangent record has 40,960 bytes nominal full reads, independent of cache/bandwidth. … Store 32 singles and 16 pair residuals x3 float bounds +2 cone caps=584 bytes/tile (1.43% of target data; add pair indices if not fixed, skin envelopes, live coefficient metadata and masks).  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/SmallEntries/EntryBound.lean#L4-L47)  
*Where:* [`mathdot/research/gln-morph-pair-omission`](https://github.com/kasherdata/Mathdot/tree/1e8706035f779a8e0d6f4bd821174629bd3fe65b/mathdot/research/gln-morph-pair-omission), branch `review/gln-morph-pair-omission`, commit 1e8706035f, 2026-12-30

### Record (1)

<a id="bosun-mathlab"></a>
**Independent Bosun skin-weight integer quantization rerun.** Rerun of Bosun's rounding of skin weights to whole numbers with the right sum. Confirmed on 128,750 cases.  
*From its notes:* Reran both seeds in independent hosted V8. … 480 exhaustive small denominator fixtures, 128,750 feasible allocations, zero nonoptimal squared code allocations, 81 ties. … Independent nearest sum invalid 1,886/4,800 (8-bit), 2,410/4,800 (16-bit); largest remainder loses to repair on 718/845 individual posed-point examples despite lower cohort RMS. … Exact normalized integer sum avoids common translation-induced error but does not itself guarantee best pose.  
*Where:* [`mathdot/research/bosun-mathlab`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/bosun-mathlab), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Failed (5)

<a id="coupled-weight-field-seam-qa"></a>
**Topology-aware skin weight fitting: negative joint result, exact authored seam equality.** Fitting skin weights over the whole mesh at once is no better than smoothing afterwards. Equal weights along seams do work.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d native CPU MeshDataTool edges, ArrayMesh packed weights, Skeleton3D transformations; positional deformation evaluation is independent native-input source math, not actual native renderer skinning. … Current skeleton_3d.cpp #; rendering_server.cpp # packed UNORM16; … Native MeshDataTool21/21, 9375 exact triangle-index graph edges, 7776 native CPU skeletal point controls max4.71e-8m, zero failure.  
*Related:* [proof-markov-coordinate-median-rigging](#proof-markov-coordinate-median-rigging)  
*Where:* [`mathdot/research/coupled-weight-field-seam-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/coupled-weight-field-seam-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="google-math-corpus-inventory-block-logdet-pose-selection"></a>
**Multi-component pose selection: do not confuse leverage sums with determinant increments.** Choosing poses by joint determinant has no steady gain over simpler sums.  
*From its notes:* Reading indicates trace score 72/252 while determinant 97/254 for rank-redundant vs independent blocks; exact mathematical counterexample, not a graphics theorem. … Existing Mathdot D-optimal pose sampling research inspired by second moments. … Related Anthropic abc-lean modular rank transfer idea from the separate proof lane: rank of an exact integer matrix modulo a prime is a lower bound on rational rank, not a floating-point conditioning test.  
*Sources:* [arXiv 2607.13382](https://arxiv.org/abs/2607.13382), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2607.13382/Papers/arxiv_2607_13382/GreedySampling.lean#L471)  
*Where:* [`mathdot/research/google-math-corpus-inventory/block-logdet-pose-selection`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/google-math-corpus-inventory/block-logdet-pose-selection), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="morph-prefix-balance"></a>
**Offline prefix-balanced morph sum (HOLD / negative against robust baseline).** Order blend shapes so that partial sums stay small: loses to an ordinary robust sum.  
*From its notes:* Existence of bounded prefix permutation requires zero total, unit vector norms; signs theorem is separate and cannot authorize changing weights. … Comparator contains sorry; no Lean replay. … 133 ParityLifts, specialized graph construction characterizes a choice system by WL equivalence, not a general faster mesh identity checker; other family comparator results not reviewed here. … Balanced prefix magnitude 59.7% lower, wide 28.6% lower, shifted 31.9% lower; positive same.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/097.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/SteinitzBergstrom.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/NodalLength.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/MarkovType.lean) and 1 more in the notes  
*Where:* [`mathdot/research/morph-prefix-balance`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/morph-prefix-balance), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-markov-coordinate-median-rigging"></a>
**Markov coordinatewise median for skin weights — HOLD.** Median smoothing of skin weights: gains under 1 %.  
*From its notes:* Def1.1 compares weighted squared l1 graph edge variation and movement cost with Cesàro multi-step variation for finite reversible stochastic matrices. … Compare average l1 error to planted truth and RMSE of linear blend of four fixed planar pose rotations. … Best normalized median3 t=1 wins 3/8 weight groups, but marginal: smooth block2 .231473 vs raw .232264 (0.4%); branch block2 .210789 vs ordinary mean1 .212137 (~0.64%); branch block3 .442854 vs mean1 .443289 (~0.10%).  
*Sources:* [github.com/openai/math/blob/main/preprints/Metric-Markov-Cot](https://github.com/openai/math/blob/main/preprints/Metric-Markov-Cotype-Two-of-l1-October-5-2026/l1-markov-cotype.pdf)  
*Related:* [coupled-weight-field-seam-qa](#coupled-weight-field-seam-qa)  
*Where:* [`mathdot/research/proof-markov-coordinate-median-rigging`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-markov-coordinate-median-rigging), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="public-rig-medial-clearance-diagnostic"></a>
**Public rig medial clearance diagnostic — HOLD automatic recentering.** Move joints to the middle of a limb automatically: wrong on two public characters, so not automatic.  
*From its notes:* Logo/trademark excluded by model-specific license, so all rendered adaptations use neutral geometry only, original textures/materials discarded. … Fox, PixelMannen model CC0, tomkranis rig/animation CC BY 4.0, @AsoboStudio and @scurest conversion CC BY 4.0. … Nearest to existing rig author's joint position: ordinary bbox center wins 11/13, area1, medial1. … Read fresh ledger184867db, failed c7d37281, Cloud board8e893943, SWARM_BOARD166528b0 before work.  
*Sources:* [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CesiumMan), [raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/ma](https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CesiumMan/glTF-Binary/CesiumMan.glb), [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Fox), [raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/ma](https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Fox/glTF-Binary/Fox.glb) and 6 more in the notes  
*Where:* [`mathdot/research/public-rig-medial-clearance-diagnostic`](https://github.com/kasherdata/Mathdot/tree/d358043028e8e1d3553071498bfb13fcf1fdf2b2/mathdot/research/public-rig-medial-clearance-diagnostic), branch `review/public-rig-medial-clearance-diagnostic`, commit d358043028, 2026-12-30

## Only for Godot

### Built (7)

<a id="bosun-mathlab-native-skin-weight-packing"></a>
**Native glTF skin-weight packing witness (RESEARCH).** Import skin weights with exact totals. Ran on a Radeon RX 9060 XT. Optional exact packing exists; the difference is invisible in practice.  
*From its notes:* Khronos glTF source valid exact integer totals, no negative or duplicate joint IDs. … Actual GLTFDocument.append_from_file, generate_scene, ArrayMesh.surface_get_arrays and direct ArrayMesh controls read back native 16-bit packed weights as rounded decoded value×65535. … All meshes actual 8-weight flag and three vertices; no errors. … This is GPU-backend native buffer/readback, NOT a posed rendered-skin or visual-quality measurement.  
*Related:* [gltf-exact-skin-weight-packing-native](#gltf-exact-skin-weight-packing-native), [c/skin-weight-size](#c-skin-weight-size), [skin-weight-simplex-quantization](#skin-weight-simplex-quantization)  
*Where:* [`mathdot/research/bosun-mathlab/native-skin-weight-packing`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/bosun-mathlab/native-skin-weight-packing), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="c-animation-rotation-optimize"></a>
**Animation rotation optimize.** Test for a repaired rotation optimizer in animation import (drops keys without exceeding the allowed angle). Script only, no write-up.  
*Related:* [frontier-animation-continuous-bound](#frontier-animation-continuous-bound), [native-animation-key-witness](#native-animation-key-witness)  
*Where:* [`mathdot/checks/animation-rotation-optimize`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/animation-rotation-optimize), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="c-skinning"></a>
**Skinning.** Test for skinning changes. Scripts only.  
*Related:* [c/particles](nature.md#c-particles), [c/scent-tracker](physics.md#c-scent-tracker), [frontier-rendering-labs/research](tools.md#frontier-rendering-labs-research)  
*Where:* [`mathdot/checks/skinning`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/skinning), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gltf-exact-skin-weight-packing-native"></a>
**GLTFDocument opt-in direct skin packing review.** Optional exact packing of skin weights at import (mathdot_exact_skin_weight_packing).  
*From its notes:* Native candidate following weighted skin quantization research and source audit. … Root actual native synthetic 8-influence readback corroborated a few-code deficit on ordinary glTF import, not a per-vec4 normalization bug. … Set true before append_from_file or append_from_buffer. … Exact normalized grid counts c=w2^47, S positive near2^47, numerator65535c2^63; largest remainder exact integer division with stable positive joint ID tie, sum65535 and source zeros retained.  
*Related:* [bosun-mathlab/native-skin-weight-packing](#bosun-mathlab-native-skin-weight-packing), [skin-weight-simplex-quantization](#skin-weight-simplex-quantization), [c/skin-weight-size](#c-skin-weight-size)  
*Where:* [`mathdot/research/gltf-exact-skin-weight-packing-native`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gltf-exact-skin-weight-packing-native), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-root-motion-multi-loop"></a>
**Native root-motion loop audit — whole cycles disappear.** Root motion loses whole loops when one step spans several. Repaired in Mathdot (always on).  
*From its notes:* The existing native capture was recovered from the cloud workspace after interruption. … Current Mathdot binary was not executed for this witness. … From this directory, in a disposable checkout or copy, run godot --headless --path . --script probe.gd. … It creates native.json and logs 416 native runs.  
*Where:* [`mathdot/research/native-root-motion-multi-loop`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-root-motion-multi-loop), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="rd-affine-tangent-frame-native"></a>
**Narrow opt-in native RD affine skin tangent-frame correction.** Optional repair of tangents on mirrored or unevenly scaled bones (rd_affine_tangent_frame, off).  
*From its notes:* Setting rendering/mathdot/rd_affine_tangent_frame (bool, default false, restart required) adds a compile-time define to only existing 3D RD skeleton shader mode at MeshStorage initialization. … The 2D variant, GPU ABI, global mesh packing, GLES3, keep-volume math, position/normal transforms and tangent XYZ transform are unchanged. … No new push constants, no uniform/buffer growth, no default behavior change. … All ineligible/refused cases use original tangent encoder and handedness.  
*Related:* [skin-affine-tangent-frame](#skin-affine-tangent-frame), [rd-affine-tangent-frame-posed](#rd-affine-tangent-frame-posed)  
*Where:* [`mathdot/research/rd-affine-tangent-frame-native`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rd-affine-tangent-frame-native), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="skin-weight-simplex-quantization"></a>
**Sum-preserving UNORM16 skin weights: native evidence and opt-in authoring candidate.** Round skin weights so that they still sum to one. The base of the optional import switch.  
*From its notes:* Source-only review, no registration/main/default/PC/GPU. … Simple weight simplex balance is separate from exploratory pose-specific rounding. … Pure C++ packed code float(q)/65535 reencode checked all65,536 codes, zero failures. … Integer numerator error E=sum_i (code_iD−65535w_i)position_i, exact objective squared numerator in int64 within generated domains; aggregate long double.  
*Sources:* [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Optimization/DiscreteAllocation/SeparableProximity.lean#L611-L624), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Optimization/DiscreteAllocation/SeparableProximity.lean#L750-L756)  
*Related:* [gltf-exact-skin-weight-packing-native](#gltf-exact-skin-weight-packing-native), [c/skin-weight-size](#c-skin-weight-size), [skin-weight-envelope-quantization](#skin-weight-envelope-quantization)  
*Where:* [`mathdot/research/skin-weight-simplex-quantization`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/skin-weight-simplex-quantization), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### On a branch (2)

<a id="jacobian-small-chain-normalization"></a>
**JacobianIK3D small-chain coordinate normalization (review implementation).** Optional repair for inverse kinematics on tiny bone chains (normalize scale before the step). Off by default.  
*From its notes:* This opt-in candidate only changes the existing coordinate step. … Unconstrained rigid nonextended chains only; every active segment has finite cached length =2e−5 and finite measured length within 0.01% of cached length, proper rotation basis, finite positions/target, and normalized target distance =10000. … No game assets, no PC test and no main change. … Additional scope gate: 8 × machine epsilon of real_t × (maximum absolute chain/target coordinate + 2L) must be = CMP_EPSILON × L.  
*Related:* [conditioned-jacobian-ik](#conditioned-jacobian-ik), [gln-jacobian-suffix-composition](#gln-jacobian-suffix-composition)  
*Where:* [`mathdot/research/jacobian-small-chain-normalization`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/jacobian-small-chain-normalization), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="trusted-glb-rig-export"></a>
**Optional trusted already-imported GLB export adapter (HOLD).** Export a loaded character for skin weight tests.  
*From its notes:* This research-only helper prepares a narrow ordinary imported skeletal mesh for native-rig-pose-reference. … That earlier synthetic native gate passed on actual Vulkan: generator OK, six eligible/sampled vertices, 72 reference poses, native reconstruction RMS 1.4523e−8 and max 3.0034e−8, all six solved, 8 train and 4 heldout poses, fitted errors around 1e−8 for all methods (no meaningful improvement). … Negative 8-influence, nonunit weight codes and duplicate clips refused cleanly.  
*Related:* [gltf-exact-skin-weight-packing-native](#gltf-exact-skin-weight-packing-native), [gltf-sampler-wrap-export-role](tools.md#gltf-sampler-wrap-export-role)  
*Where:* [`mathdot/research/trusted-glb-rig-export`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/trusted-glb-rig-export), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Ran on a graphics card (2)

<a id="rd-affine-tangent-frame-posed-colocated"></a>
**Controlled successor: co-located pose/material parity.** Better version of the test with both figures in the same place, after a first run on a Radeon card.  
*From its notes:* Research fixture successor to side-by-side posed test. … No native execution by author, no engine/PC/main changes. … The latter two fail original strict MAE=3. … If diffuse-only passes but original lit still fails, report a remaining lighting/specular issue; if both fail despite exact diagnostics, investigate actual material normal path/backface or geometry precision.  
*Where:* [`mathdot/research/rd-affine-tangent-frame-posed-colocated`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rd-affine-tangent-frame-posed-colocated), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="rd-affine-tangent-frame-readback"></a>
**RD affine skin tangent frame: fixed shader readback and opt-in design.** The skinning program read back from the card, old and repaired.  
*From its notes:* See independent source audit and exact synthetic controls. … Native compile/readback not performed by this branch's author; the root lane can run this on its authorized GPU. … Use a restart-required default-false project setting, e.g. rendering/mathdot/rd_affine_tangent_frame. … RD C++ SkeletonShader::PushConstant L284–306 and shader L39–64 match 12 32-bit words + 6 vec2, 96 bytes total; no unused padding suitable for an extra flag.  
*Where:* [`mathdot/research/rd-affine-tangent-frame-readback`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rd-affine-tangent-frame-readback), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Works on paper (20)

<a id="animation-binding-diagnostics"></a>
**Read-only animation target binding report (research prototype).** Offline report of broken or ambiguous animation targets. Led to native-animation-binding.  
*From its notes:* The separate integrated native MCP review review/native-mcp-current-integration-20261228 exposes a structure-only snapshot (modules/mathdot/mathdot_editor_snapshot.cpp: capture emits identity/parent/order/name/class) plus a fixed two-bone pose viewer and global import scan status; none provides an all-track binding diagnosis. … Missing node and wrong transform type already warn/error (733–739, 801–805). … A partial inventory must set complete=false.  
*Related:* [c/native-animation-binding](#c-native-animation-binding)  
*Where:* [`mathdot/research/animation-binding-diagnostics`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/animation-binding-diagnostics), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="c-native-animation-binding"></a>
**Native local animation binding report — review only.** Report which animation tracks really hit a node or bone before playing. Tested; review only.  
*From its notes:* This is the opt-in typed native version of the separate research classifier and trusted synthetic design (review/typed-animation-binding-design c9d4552...). … Native root previously verified 26 design checks and actual missing-bone native witness. … This new code has not been built or executed by this lane. … ClassDB::class_exists guards get_api_type for absent classes (which otherwise logs an error), only CORE/EDITOR API is admitted;  
*Related:* [animation-binding-diagnostics](#animation-binding-diagnostics)  
*Where:* [`mathdot/checks/native-animation-binding`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/native-animation-binding), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="conditioned-jacobian-ik"></a>
**Scale-conditioned position IK, guarded pair escape (research only).** Inverse kinematics gets stuck on a straight chain and for small scales; scale the tests and bend a pair of joints to escape.  
*From its notes:* At Mathdot #: scene/3d/jacobian_ik_3d.cpp:33–75, specifically lines 47–57: axis = (tip − joint) cross (target − tip). … The solver skips when axis.length_squared() is approximately zero, and the angular step denominator is floored by CMP_EPSILON. core/math/math_funcs.h:577–581 implements an absolute approximate-zero threshold; core/math/math_defs.h:50 defines 1e-5. … No arbitrary bend plane for absent/parallel pole; r=0, reach boundary and tiny chords conservatively excluded.  
*Sources:* [doi 10.1017/9781316661239.009](https://doi.org/10.1017/9781316661239.009), [mathweb.ucsd.edu/~sbuss/ResearchWeb/ikmethods/SdlsPaper.pdf](https://mathweb.ucsd.edu/~sbuss/ResearchWeb/ikmethods/SdlsPaper.pdf)  
*Related:* [jacobian-small-chain-normalization](#jacobian-small-chain-normalization)  
*Where:* [`mathdot/research/conditioned-jacobian-ik`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/conditioned-jacobian-ik), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gltf-cubic-tangent-qa"></a>
**Native glTF cubic tangent animation QA (research only).** Cubic animation tracks with equal keys but curved tangents are dropped as constant: up to 51 mm error.  
*From its notes:* Two independent source defects appear in ordinary-origin, positive-scale skinned assets: … The immutable TRS track check compares the actual CUBICSPLINE knot values against rest but ignores tangent vectors. … Aligned 15 queried times: closed translation native default 50.8551 mm maximum posed-point error, disabled immutable 0.00005mm; closed scale 4.23223mm→0.00004mm. … Original default cubic translation error up to52.293mm, scale4.232mm, rotation20.578mm.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#appendix-c](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#appendix-c-spline-interpolation)  
*Where:* [`mathdot/research/gltf-cubic-tangent-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gltf-cubic-tangent-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gltf-morph-index-default-export-integrity"></a>
**glTF morph target identity, static defaults and animation export integrity.** Blend shape numbers and default weights can shift on export: up to 36 mm in the example.  
*From its notes:* Synthetic triangle morph0 shifts tip 3cm X, morph1 2cm Y. … 101 sampled weights 0→1: missing target max3cm/RMS1.736cm, reversed wrong target max3.606cm/RMS2.087cm. … This is explicit geometric witness, not prevalence across real characters. … Same input can lose smile/blink or animate wrong facial expression.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/Obj](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/ObjectModel.adoc), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_animation_pointer/README.md)  
*Where:* [`mathdot/research/gltf-morph-index-default-export-integrity`](https://github.com/kasherdata/Mathdot/tree/d7e1186f9b907d1a9bb605b1807ef433445651a9/mathdot/research/gltf-morph-index-default-export-integrity), branch `review/gltf-morph-index-default-export-integrity`, commit d7e1186f9b, 2026-12-29

<a id="gltf-signed-scale-channel-qa"></a>
**glTF mixed signed-scale partial animation channels: native import QA.** Mirrored bones with partly missing tracks import wrongly.  
*From its notes:* Mandatory independent numerical limitation: the exact-real fixed-sign identity does not establish native Slerp hemisphere parity near a physical half-turn. … Both paired and canonical author options must refuse ambiguous represented adjacent quaternion pairs. … No false positive claim on all mirrored transforms: error specifically mixed signs whose default decomposition representation differs from original and missing complementary animation channel.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)  
*Related:* [skin-affine-tangent-frame](#skin-affine-tangent-frame)  
*Where:* [`mathdot/research/gltf-signed-scale-channel-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gltf-signed-scale-channel-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="gltf-step-grid-qa"></a>
**Native glTF STEP timing QA (research only).** Stepped animation is moved to a fixed frame grid, so short pulses vanish.  
*From its notes:* A glTF TRS STEP channel is correctly tagged nearest interpolation by the importer, but the general TRS importer resamples all channels on a fixed bake FPS grid, rather than retaining original discontinuity times. … Consequently an authored discontinuity moves to the next sampled frame and a pulse shorter than the grid spacing can vanish entirely. … At all FPS both immutable settings produce the same failure. .25 aligned to 60/120 FPS is exact; not aligned at30, delay to .266667.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#interpolat](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#interpolation)  
*Where:* [`mathdot/research/gltf-step-grid-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gltf-step-grid-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="keep-volume-sign-order-qa"></a>
**Keep-volume sign orientation QA: authored bone order, ambiguity, temporal tradeoff.** Volume-keeping skinning can jump when bones are more than half a turn apart; shows the trade between jumps and volume.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d native Skeleton3D CPU matrices/poses and ArrayMesh native packed weights supply inputs; shader position/dual quaternion math independently reproduced on CPU. … Native MeshInstance3D skeleton bake unavailable in dummy headless; isolated cloud Xorg software-only attempt twice failed creating local Unix display listener; no software renderer initialized and no environment forcing. … 4/8 influences processed in authored array order.  
*Sources:* [binh.graphics/papers/2016s-cor/](https://binh.graphics/papers/2016s-cor/)  
*Where:* [`mathdot/research/keep-volume-sign-order-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/keep-volume-sign-order-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="morph-tangent-independent-packed-sign"></a>
**Independent morph tangent bake and RD packed-sign review.** Baked blend shapes can keep the wrong tangent side on the graphics card. Second check of that fault.  
*From its notes:* A distinct default/morph-only RD source-model tangent re-encode sign boundary means retained pre-pack W alone is NOT universal final GPU handedness parity. … W is categorized by actual native tangent oct encoder (=0 positive). … Actual raw tangent words from noncompressed storage first vertex xyz12×3 bytes then normal4 then tangent4. … Native CPU Vector3::octahedron_tangent_encode first computes oct map y∈[0,1], then res.y=max(res.y,1/32767) before encoding sign in upper/lower half.  
*Related:* [joint-sh-packed-independent-review](bounced-light.md#joint-sh-packed-independent-review), [native-morph-tangent-bake-qa](#native-morph-tangent-bake-qa)  
*Where:* [`mathdot/research/morph-tangent-independent-packed-sign`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/morph-tangent-independent-packed-sign), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-animation-codec-quality-qa"></a>
**Native animation compression quality gate: time grid, bounded key reduction and raw fallback.** When Godot's animation compression is safe: measure the error of positions, keep raw data otherwise.  
*From its notes:* Offline authoring/exporter QA research only. … No rotation/quaternion compression recommendation or hierarchy/world-space/contact error guarantee. … Explicit author thresholds here position .0005m (0.5mm), scale .002 vector norm, blend shape .002 scalar; knot error≤tol−2e-6, actual midpoint and dense≤tol, model residual≤2e-6. … Dense stress default120 duplicate80 times; bracket/uniform120 actual ~4.3KB vs17.8KB raw, bounded RDP+480 codec ~4.07–4.16KB.  
*Where:* [`mathdot/research/native-animation-codec-quality-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-animation-codec-quality-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-animation-key-witness"></a>
**Native animation interpolation, optimization, and compression witnesses — RESEARCH/HOLD.** Godot's animation optimizer can drop a key and change the in-between angle (30 to 15 degrees in the example).  
*From its notes:* Native calls Animation.optimize and Animation.compress were explicit. … Eased rotation/position: 0,.5,1s keys, rotation0/30/60 degrees or position0/1/2 units. … Actual 4→2, removed key error .009800000116rad still within key criterion, actual maximum in 1,001 sampled times .0110483197495rad at .5. … This demonstrates a key-only criterion is not a continuous error guarantee, not a contradiction of the source comment which explicitly promises only removed-key accuracy.  
*Related:* [c/animation-rotation-optimize](#c-animation-rotation-optimize)  
*Where:* [`mathdot/research/native-animation-key-witness`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-animation-key-witness), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-bezier-clock-qa"></a>
**Native Bézier clock inversion and early final key (research QA).** Godot's Bezier tracks: error of the time search, and the last key reached early.  
*From its notes:* Related severe pre/interior future-key extrapolation mechanism is separate. … This quality analysis is not the prior fixed-grid approximation study: explicitly compare actual native, same 10-step bisection plus secant in high precision, and high-precision true cubic inverse to isolate native float and approximate-key behavior. … Right-stationary x=1−(1−u)³ dominates:45 samples error.001, max.169921 units, same ten-step high-precision max.000170.  
*Related:* [native-bezier-prekey-clamp-qa](#native-bezier-prekey-clamp-qa)  
*Where:* [`mathdot/research/native-bezier-clock-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-bezier-clock-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-bezier-prekey-clamp-qa"></a>
**Native Bézier future-key selection can produce extreme pre-key extrapolation.** Bezier tracks just before a key can overshoot far, because the next key is picked too early.  
*From its notes:* Actual native official Godot4.8.stable.6b1d9928d headless CPU. … Current _find around2399 uses approximate match with epsilon max(1e-5,1e-5abs(query)); if it approximately matches a future key returns that index. … Bézier method around3745 clamps only idx0 (before first) and idx=last (after final) but not actual t0 after index selection. … Take first key at positive time T, next after D=.125s.  
*Related:* [native-bezier-clock-qa](#native-bezier-clock-qa)  
*Where:* [`mathdot/research/native-bezier-prekey-clamp-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-bezier-prekey-clamp-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-morph-tangent-bake-qa"></a>
**Native CPU morph tangent bake mismatch (research only).** Baking a blend shape on the processor gives another tangent than the graphics card, so normal maps can tilt.  
*From its notes:* Independent review, mandatory separate packing and inactive gates: complete independent receipt #. … The CPU RGB/W algebra mismatch is confirmed, but actual native raw words and independent RD source-model decode/encode show a distinct packing-policy hazard: 89 ordinary normalized half-blends around −Y with positive base W all produce no-bias RD yword32767 and reconstructed negative W, even though prepack W is positive. … Multi-shape case .2+.3 same signs still ~4.58° wrong.  
*Related:* [morph-tangent-independent-packed-sign](#morph-tangent-independent-packed-sign)  
*Where:* [`mathdot/research/native-morph-tangent-bake-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-morph-tangent-bake-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-retarget-missing-source-qa"></a>
**Native RetargetModifier3D missing-source target-only leaf QA.** RetargetModifier3D: a bone that is missing in the source skeleton gets a wrong pose instead of being skipped.  
*From its notes:* Actual test uses official Godot 4.8.stable.6b1d9928d CPU/headless; matched Mathdot still needs native reproduction. … _retarget_global_pose() (around source lines 296–327) puts Transform3D() into the source pose vector when a profile bone does not exist on the source skeleton. … Target-only missing-source listed leaf global mode max rest-inherited origin error .414564m / .571766m; source present, shared-name profile, and local controls all agree to float precision.  
*Where:* [`mathdot/research/native-retarget-missing-source-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-retarget-missing-source-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-rig-pose-reference"></a>
**Native original-rig reference adapter (review only, not yet executed).** Tool to compare fitted skin weights with the original skeleton. Not run.  
*From its notes:* Continues heldout-rig-pose-selection with a narrowly scoped native coordinate reference. … This is recovery of original packed weights given known skeleton, skin and positive support, not an auto-rigger bone-placement or artist-authored ground-truth test. … Weight error absolute L2 (never divide by tiny/zero reference weights). … A failure blocks claims and should be diagnosed in isolated QA.  
*Where:* [`mathdot/research/native-rig-pose-reference`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-rig-pose-reference), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="native-two-bone-fold-qa"></a>
**TwoBoneIK3D near-folded target: actual native scale/continuity QA.** Two-bone inverse kinematics loses its bend direction when hand and shoulder are closer than about 3 mm, although a valid one exists.  
*From its notes:* Actual native official Godot4.8.stable.6b1d9928d on cloud headless CPU; matched Mathdot binary not yet run. … TwoBoneIK3D _process_joints first refuses an approximately zero root-target vector, then clamps unreachable distance into [/a-b/,a+b]. … 210 nonzero determinate target/pole cases: of124 geometrically feasible, 52 native endpoint errors exceed 0.1mm; of40 unreachable inner clamp cases, four fail (separate near-zero root-vector abort);  
*Where:* [`mathdot/research/native-two-bone-fold-qa`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-two-bone-fold-qa), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="rd-affine-tangent-frame-posed"></a>
**Integrated RD affine tangent-frame posed-material QA (unrun).** Picture test for that repair in the full engine.  
*From its notes:* Standalone synthetic Godot projects for the native correction review 0f26a1e. … Native execution/build is pending; the author did not use the PC. … Actual StandardMaterial3D with constant generated 1×1 normal texture (RGBA8 bytes128,230,204,255), roughness1, directional light from roughly +X,+Y,+Z, low ambient, no shadow. … SubViewport 320×160, orthographic camera identity orientation at +Z, size2, horizontal positions±.9 map to x88 and232, y80.  
*Related:* [skin-affine-tangent-frame](#skin-affine-tangent-frame), [rd-affine-tangent-frame-native](#rd-affine-tangent-frame-native)  
*Where:* [`mathdot/research/rd-affine-tangent-frame-posed`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rd-affine-tangent-frame-posed), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="scalar-curve-exact-cache"></a>
**Scalar Curve exact polynomial cache and local error-bounded bake (quality/performance review).** Godot Curve: store the polynomial per section. A wash against direct evaluation; useful for a bake with a proven error.  
*From its notes:* L524–596 sample_baked uses uniform linear table, resolution1–1000, default100 per curve.h. mark_dirty invalidates source baked cache; native mutation observed below. … Math::bezier_interpolate in math_funcs.h is ordinary polynomial. … V8 cache slower than strong ordinary double direct (median ~711/701 vs607/616 ms), no speed claim from this experiment. … Default global100 samples and1000 upper bound both fail narrow peak; exact cache stores much less than local LUT on many cases.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Real_norm_le_and_norm_integral_cexp_mul_le_mul_inv_one_add_abs_sq_of_piecewise_contDiff_two.lean#L301-L318)  
*Where:* [`mathdot/research/scalar-curve-exact-cache`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/scalar-curve-exact-cache), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="skin-affine-tangent-frame"></a>
**RD skin tangent handedness, encoder seam, and guarded cofactor scale research.** The math behind the tangent repair for mirrored bones.  
*From its notes:* This witness conditions a fixed local 3D affine normal/tangent transform, not the complete deformation gradient of a mesh with spatially varying skin weights, morph targets, geometric normals, derivatives, visibility, or material-specific shading. … RD skeleton.glsl L123–132 already uses the signed cofactor matrix for normals under nonuniform scale and reflection; the matrix rows are stored in columns of m. … Source baseline maximum axial normal-map error ~88.855°.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes), [users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometri](https://users.cs.utah.edu/~ladislav/kavan08geometric/kavan08geometric.html), [eprints.maths.manchester.ac.uk/694/1/high86p.pdf](https://eprints.maths.manchester.ac.uk/694/1/high86p.pdf)  
*Related:* [rd-affine-tangent-frame-native](#rd-affine-tangent-frame-native), [rd-affine-tangent-frame-posed](#rd-affine-tangent-frame-posed), [gltf-signed-scale-channel-qa](#gltf-signed-scale-channel-qa)  
*Where:* [`mathdot/research/skin-affine-tangent-frame`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/skin-affine-tangent-frame), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Right but tiny (1)

<a id="c-skin-weight-size"></a>
**Skin weight size.** Skin weights are cut off instead of rounded on import: at most 0.12 mm on 40 characters, invisible.  
*Related:* [gltf-exact-skin-weight-packing-native](#gltf-exact-skin-weight-packing-native), [bosun-mathlab/native-skin-weight-packing](#bosun-mathlab-native-skin-weight-packing), [skin-weight-simplex-quantization](#skin-weight-simplex-quantization)  
*Where:* [`mathdot/checks/skin-weight-size`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/checks/skin-weight-size), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Record (1)

<a id="native-animation-time-oracle"></a>
**Native deterministic animation timing oracle.** Records exactly when animations loop, turn and finish, as a reference for tests.  
*From its notes:* Fixed original synthetic script builds three one-second position tracks on a Node3D using native manually clocked AnimationPlayer and connects only native animation_started and animation_finished signals. … The independent numeric oracle is linear clamp for nonlooping play, positive modulus for linear loops, triangular wave 1-/elapsed mod 2 - 1/ for ping-pong. … Expected: NATIVE_ANIMATION_TIME_CHECKS=75 FAILED=0 and no engine errors.  
*Related:* [native-animation-inventory](tools.md#native-animation-inventory)  
*Where:* [`mathdot/research/native-animation-time-oracle`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/native-animation-time-oracle), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Failed (1)

<a id="gltf-signed-scale-halfturn-independent"></a>
**Independent signed-scale canonicalization review: native half-turn ambiguity.** Proposed fix is unsafe near half turns.  
*From its notes:* Exact reviewed candidate # is research-only. … Its fixed-sign factorization proof is correct in exact arithmetic. … For authored s with nonzero fixed sign e across every supported LINEAR scale key and rest, sigma=product(e), D=diag(e/sigma), det(D)=+1, R'=R D, s'=sigma abs(s). … 24 synthetic paired/canonical GLBs,48 actual native imports, no failures, max global pose vs represented original ref6.249e−7, max paired/canonical matrix6.557e−7, max point1.641e−7m.  
*Where:* [`mathdot/research/gltf-signed-scale-halfturn-independent`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/gltf-signed-scale-halfturn-independent), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31
