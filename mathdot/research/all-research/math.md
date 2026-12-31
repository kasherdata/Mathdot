# General math

73 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (2)

<a id="c-bosun-lifting"></a>
**Bosun lifting.** Checks for Bosun's lifting ideas. Scripts only, no write-up.  
*Related:* [c/particles](nature.md#c-particles), [c/render](tools.md#c-render)  
*Where:* [`mathdot/checks/bosun-lifting`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/bosun-lifting), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="c-matchups"></a>
**Matchups.** Test for judging how good game characters or weapons are from match results with intransitive (rock-paper-scissors) structure. Scripts only.  
*Where:* [`mathdot/checks/matchups`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/matchups), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### On a branch (1)

<a id="c-tile-symmetry-and-sprt"></a>
**Square tile symmetry and sequential / pairwise test verification.** Symmetry of square tile sets, exact error rates for tests that may stop early, and small test sets that cover all pairs of options.  
*From its notes:* General square-grid and $k$-color Wang tile symmetry (MathdotShapes): MathdotShapes.simplify_tile handles an 8-bit (0..255) autotile neighbor mask. … Three additive static methods close these gaps: … At trial $t \in \{1, \dots, M\}$ ($1 \le M \le 4096$) with $w \in \{0, \dots, t\}$ wins under true win probability $p \in [0, 1]$, the log-likelihood ratio is: … Surviving mass at $t = M$ forms undecided, conserving accept_fine + accept_bad + undecided == 1.0.  
*Sources:* [doi 10.1017/CBO9781139237253](https://doi.org/10.1017/CBO9781139237253), [doi 10.1002/j.1538-7305.1961.tb03975.x](https://doi.org/10.1002/j.1538-7305.1961.tb03975.x), [doi 10.1214/aoms/1177731118](https://doi.org/10.1214/aoms/1177731118), [doi 10.1109/32.605761](https://doi.org/10.1109/32.605761)  
*Where:* [`mathdot/checks/tile-symmetry-and-sprt`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/tile-symmetry-and-sprt), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Works on paper (40)

<a id="adaptive-f32-basis-inverse-qa"></a>
**Adaptive exact represented-F32 determinant and Basis inverse QA (review only).** Compute a 3x3 determinant exactly only when rounding could decide its sign. Fast test first, exact sum second. For near-singular transforms.  
*From its notes:* MATH_CHECKS det==0 reports error and leaves original matrix. … Actual Basis.inverse() native on official and existing custom cloud builds tested. … Error-free expansion arithmetic motif; independent small implementation specialized to F32 operands, no copied library. … Timing 1M ordinary inverse calls×7 rotating repeats, shared cloud GCC14.2.0 source F32 11.95ms, plain F64 adjugate12.35ms, pivot115.5, equilibrated180.3, always exact314.4, adaptive22.41 (ordinary no fallback).  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Matrix_isUnit_and_padicValRat_inv_nonneg_of_not_dvd_det.lean#L9-L27), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_LinearMap_finrank_ker_baseChange_le_padicValInt_det.lean#L74-L92), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html)  
*Related:* [bosun-affine-sign-stress](#bosun-affine-sign-stress)  
*Where:* [`mathdot/research/adaptive-f32-basis-inverse-qa`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/adaptive-f32-basis-inverse-qa), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="authored-normal-jet-certificate"></a>
**Certified authored-chart normal recovery via polynomial jets — research-only HOLD.** Better normals from a height grid by local polynomial fits with an error bound.  
*From its notes:* Cross-disciplinary inspiration: Zienkiewicz and Zhu, finite-element superconvergent patch recovery, International Journal for Numerical Methods in Engineering (1992), ; … Cazals and Pouget, Estimating differential quantities using polynomial fitting of osculating jets, CAGD 2005, and author conference paper ; … Nelson Max, Weights for Computing Vertex Normals from Facet Normals, 1999, . … Mean normal angular error in degrees, float32 Max model→guarded:  
*Sources:* [doi 10.1002/nme.1620330702](https://doi.org/10.1002/nme.1620330702), [doi 10.1016/j.cagd.2004.09.004](https://doi.org/10.1016/j.cagd.2004.09.004), [doi 10.1080/10867651.1999.10487501](https://doi.org/10.1080/10867651.1999.10487501), [diglib.eg.org/items/162a3809-5e38-480d-9739-4c5155313fd3](https://diglib.eg.org/items/162a3809-5e38-480d-9739-4c5155313fd3)  
*Where:* [`mathdot/research/authored-normal-jet-certificate`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/authored-normal-jet-certificate), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="bosun-affine-sign-stress"></a>
**Independent affine determinant sign stress — review only.** The sign of a determinant is unreliable for nearly flat transforms (124 of 1,000 wrong at 1e-8), so mirrored tangents can flip.  
*From its notes:* This reproduces an independent precision caveat on Bosun MathLab PR #2 at … Seed 0x516a7742, LCG, six groups each 1,000 matrices U diag(±1, .8, s) V with independently generated orthonormal right-handed factors. … The source sign loss count compares exact represented sign to the original known sign; it is not a candidate arithmetic failure. … A scalar determinant threshold calibrated in binary64 is not itself a binary32 error bound near singularity.  
*Related:* [adaptive-f32-basis-inverse-qa](#adaptive-f32-basis-inverse-qa)  
*Where:* [`mathdot/research/bosun-affine-sign-stress`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/bosun-affine-sign-stress), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="certified-block-assignment"></a>
**Certified block-geometric assignment (HOLD; promising separated regions).** Match many sources to many targets by whole blocks when their boxes prove it is optimal. Good for separated groups.  
*From its notes:* Public proof source review coordinated with OpenAI and Anthropic corpus lanes: … A regular positive-degree bipartite graph of finite-field matrices provably has Hall bijection; equal label type counts allow compatible block permutation. … Dense Hungarian relax reductions roughly 9–10x in separated cases; actual elapsed native aggregate speed ratios (dense/candidate) accepted 1.8–5.53x depending n and noisy measurement; common-translated 2.68–4.18x.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L8397-L8431), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Determinant/Exchange/ExplicitMatching.lean), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/Lib/General/LinearAlgebra/BlockEmbeddings.lean), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh-compact/src/Lib/General/LinearAlgebra/BlockDiagonalDet.lean)  
*Where:* [`mathdot/research/certified-block-assignment`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/certified-block-assignment), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="exact-f32-polygon-parity"></a>
**Exact represented-F32 point-in-polygon QA (review only).** Exact point-in-polygon test for points near edges.  
*From its notes:* Existing near-edge approximate tolerance is nevertheless observed legacy behavior; do not silently change ordinary near-edge/malformed/self-crossing semantics. … Caller validates finite inputs and contour contract (fixture only generates finite). … Concrete translated native outside misclassified inside: q=(-8388612,-65539.03125), polygon diameter15.717, nearest edge distance0.6211 (3.95% diameter), geometry in raw native receipt. … No production source, PC or default change.  
*Sources:* [doi 10.1016/S0925-7721(01](https://doi.org/10.1016/S0925-7721(01), [inf.usi.ch/hormann/papers/Hormann.2001.TPI.pdf](https://www.inf.usi.ch/hormann/papers/Hormann.2001.TPI.pdf), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_AlgebraicCurve_exists_loops_pathIntegral_reciprocity_raw.lean#L2347-L2389)  
*Related:* [flt-polygon-quadratic-area-filter](textures.md#flt-polygon-quadratic-area-filter)  
*Where:* [`mathdot/research/exact-f32-polygon-parity`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/exact-f32-polygon-parity), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="flt-authored-shear-rotation"></a>
**FLT constructive matrix decomposition: caller-declared shear convention.** Take a rotation out of a sheared matrix in a stable way, if the shear order is known.  
*From its notes:* Its proof reverses row order then constructs Gram-Schmidt orthonormal basis (lines100–180). … Six fresh FLT proof modules reviewed; cumulative recent union29 files/35 selected anchors. … Guard preselected: finite row norm positive above1e−30, min/max row norm≥1e−5; normalized second/last cross norm≥1e−3; normalized first projection on r0≥1e−3; reconstructed lower-triangle leakage≤1e−5 relative row scale, orthogonality max≤1e−5, all recovered diagonal positive.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Matrix_exists_contDiffOn_upperTriangular_pos_diag_mul_orthogonal_eq.lean#L181)  
*Where:* [`mathdot/research/flt-authored-shear-rotation`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-authored-shear-rotation), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="flt-golden-field-orientation"></a>
**FLT constructive source: exact golden-field orientations for authored procedural meshes.** Exact orientation tests for icosahedron-like shapes, using whole numbers and the square root of 5.  
*From its notes:* Re-read proof route and selected statements/arguments in five actual proof modules (seven source anchors in coverage.csv). … This is not verification of the FLT proof or exhaustive dependency screen. … A procedural icosahedron (and other deliberately authored golden-ratio geometry) has integer coordinates in the field basis 1,φ, where φ=(1+sqrt(5))/2. … Its sign is the sign of x+y sqrt(5), where x=2a+b, y=b.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_fermatLastTheoremFive.lean#L49), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_fermatLastTheoremFive.lean#L161), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_fermatLastTheoremFive.lean#L230)  
*Related:* [square-root-slope-mip-covariance](textures.md#square-root-slope-mip-covariance)  
*Where:* [`mathdot/research/flt-golden-field-orientation`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-golden-field-orientation), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="formal-math-minplus-frontier"></a>
**Dense min-plus dual frontier: exact restricted specialization.** Faster lookups of the smallest sum of two lists in dense tables; about 23 % fewer candidates.  
*From its notes:* Cloud-only, no engine source or main changes. … Beyond ABC/topology, actual source pass on Anthropic formal-math 3sum-apsp, primary paper Alman and Vassilevska Williams arXiv:2610.06783v1. … Lemma36a: Fredman's strict/weak identity a'+b' (≤) a+b iff a'−a (≤) b−b'; predecessor/successor reductions for real finite matrices, block minimum. … If lower bound≥incumbent exact min, terminate.  
*Sources:* [arXiv 2610.06783](https://arxiv.org/abs/2610.06783), [github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b/3sum-apsp)  
*Related:* [forward-cluster-exact-range](speed.md#forward-cluster-exact-range)  
*Where:* [`mathdot/research/formal-math-minplus-frontier`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/formal-math-minplus-frontier), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="formal-math-transient-shear"></a>
**Finite-horizon transient amplification audit for authored two-state damping.** A damped two-part system can grow before it decays; compute how much, to catch bad spring settings.  
*From its notes:* Cloud-only research, no PC or engine changes. … Actual source reading across ETH, VP-VNP and invariant subspace project; all 2+5+3 trusted targets' underlying statements read, plus proof wrappers and selected deeper modules. … vp-vnp/Statement.lean and Solution: arithmetic circuits of constants/variables/add/multiply count gates, field characteristic dependent m₀, Hamiltonian cycle and permanent lower bound m^(c log₂^(1/3)m), permanent excludes characteristic 2 in all-fields form;  
*Sources:* [github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b), [github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/eth/MainResults.lean), [github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/eth/Solution.lean), [github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359](https://github.com/anthropics/formal-math/blob/6bb031d7ecd6f25331359cd20e5d4333f389da9b/eth/proof/maintheorem/CountedRoute/Main.lean) and 6 more in the notes  
*Where:* [`mathdot/research/formal-math-transient-shear`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/formal-math-transient-shear), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="frontier-periodic-gaussian-adaptive"></a>
**Adaptive spatial/reciprocal periodic anisotropic Gaussian.** Sum a repeating Gaussian in space or in waves, whichever is shorter.  
*From its notes:* Apply only established Poisson Gaussian identities for bounded offline periodic Gaussian brush/kernel calculation, not an RH theorem implication. … For positive definite covariance C=[[a,c],[c,b]], conditional variance s=b−c²/a. … No general FP/outward-rounding or near-singular guarantee. … 9 authored covariances ×128 shifts, four conditional routes per query (4,608) plus 1,152 full reciprocal comparisons, root repeated all, max absolute error 7.20716e−7 under 1e−6 tolerance.  
*Sources:* [github.com/leanprover-community/riemann-hypothesis/blob/cd18](https://github.com/leanprover-community/riemann-hypothesis/blob/cd181234705059a5719c24808d66945e79a23cab/src/Lib/Analytic/DirichletTheta.lean#L17-L31)  
*Related:* [gln-periodic-gaussian-microtexture](textures.md#gln-periodic-gaussian-microtexture), [ssr-cone-radius-algebra](speed.md#ssr-cone-radius-algebra)  
*Where:* [`mathdot/research/frontier-periodic-gaussian-adaptive`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/frontier-periodic-gaussian-adaptive), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="frontier-skinny-barycentric"></a>
**Compensated planar barycentric queries (CPU prototype; restricted).** Weights in very thin triangles with the lost digits restored where needed.  
*From its notes:* Barycentric weights on a known plane equal signed subtriangle areas divided by the whole signed area. … Standard Gram/dot-product inversion squares the condition number in a nearly collinear basis, and even direct projected signed determinants may round a tiny nonzero area to zero. … Here the determinant is evaluated using two error-free product splits and a subtraction residual, followed by a rounded sum of the leading terms and residuals.  
*Sources:* [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html), [personales.unican.es/segurajj/numsoft12/abstractmuller.pdf](https://personales.unican.es/segurajj/numsoft12/abstractmuller.pdf)  
*Related:* [focus-centered-physical-dof](camera.md#focus-centered-physical-dof)  
*Where:* [`mathdot/research/frontier-skinny-barycentric`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/frontier-skinny-barycentric), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="gaussian-slope-hex-cubature"></a>
**Gaussian slope hexagonal cubature (HOLD; narrow quality/cost menu).** Six- and seven-point sample patterns for a Gaussian of slopes. Small menu of quality against cost.  
*From its notes:* It bounds the sum of squared unnormalized Gaussian first moments of a measurable partition; three 120-degree sectors attain the bound. … Not a quadrature-optimality or shading theorem. … Existing 3×3 tensor Gauss-Hermite (9 evaluations) same degree5, not universally superior/inferior. … Strong direct references numerically generated 40×40 and 64×64 standard-normal Gauss-Hermite, GH low moments checked.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/096.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/GaussianPropeller.lean), [epub.oeaw.ac.at/0xc1aa5572%200x003b8938.pdf](https://epub.oeaw.ac.at/0xc1aa5572%200x003b8938.pdf), [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/) and 4 more in the notes  
*Where:* [`mathdot/research/gaussian-slope-hex-cubature`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/gaussian-slope-hex-cubature), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="gln-heat-coarse-residual"></a>
**Cross-lane GLₙ heat transfer: certified coarse graph time-averaged diffusion.** Spread values over a big graph through a coarse one, with an error bound.  
*From its notes:* For repeated channels and fixed a,b, precompute Q/eigenvalues, GH,B,K, coarse filter and validated spectral gap. … Per-query R projection/initial residual O(n) for hard partition, O(k²) for coarse certificate/filter, plus output lift O(n). … No FPS or author-quality gain established. … Outward-rounded stable H, K divided difference (witness uses Simpson near equality solely F64 preflight), eigensystem residual/PSD verification and near-cancellation error bounds essential.  
*Where:* [`mathdot/research/gln-heat-coarse-residual`](https://github.com/kasherdata/Mathdot/tree/5318823b543e5c433f055597142e8472aad036a2/mathdot/research/gln-heat-coarse-residual), branch `review/grumbus-gln-heat-coarse-residual`, commit 5318823b54, 2026-12-29

<a id="golden-closed-loop-linking"></a>
**Exact fixed-grid closed-loop linking audit for authored rope/cloth/cable assets.** Count how often two closed ropes are linked, exactly. For checking rope and chain assets.  
*From its notes:* KnotCorrectedSeries/Statements: Bott–Taubes absolute integrability of smooth single-knot embedding configuration density, loop-free diagram and edge direction, anomaly-corrected isotopy invariance; distinct from two polygonal curve linking, no hair strand collision theorem. … KnotCompactification/Statements: smooth knot, loop-free graph, compactification manifold-with-corners and extended Gauss maps/differential forms. … Do not infer closures of open hair strands.  
*Sources:* [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Jacobi/KnotCorrectedSeries/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Jacobi/KnotCompactification/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Jacobi/KnotCorrectedSeries/Universality/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Jacobi/ChordSubstitution/Statements.lean) and 2 more in the notes  
*Where:* [`mathdot/research/golden-closed-loop-linking`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/golden-closed-loop-linking), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-guarded-proper-rotation"></a>
**Guarded nearest proper rotation for almost-rigid imported transforms.** Nearest true rotation of a slightly bent matrix, with an error limit.  
*From its notes:* Offline asset QA and optional accuracy-focused rotation extraction. … NumericalAnalysis/LinearAlgebra/UnitaryProcrustes.lean:795–817 SVD unitary factor minimizes Frobenius distance; at positive determinant in real 3x3 case, orthogonal polar factor is proper rotation. … Full inverse-transpose Newton comparator averaged ~3–5.7 iterations, angular error near machine precision; one fixed correction+GS is inadequate for mild/moderate distortions (moderate worst 1.59 degrees).  
*Sources:* [github.com/google-deepmind/formal-papers/tree/829bf655c57354](https://github.com/google-deepmind/formal-papers/tree/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/LinearAlgebra/UnitaryProcrustes.lean#L795)  
*Where:* [`mathdot/research/google-math-corpus-inventory/guarded-proper-rotation`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/guarded-proper-rotation), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-hull-interior-filter"></a>
**Conservative strict-interior filter for 2D hull, isolated C++ witness.** 2D convex hull with inner points removed first: about 3 to 4 times faster on filled sets, guarded by a small test.  
*From its notes:* This is conventional Akl–Toussaint prefiltering. … 9 sorted fast path, else 8-extrema then deterministic 96 evenly-indexed pilot and only filter if =65% strict inside (pilot is performance decision only, not correctness). … Main capacity estimate 4.8MB baseline vs 1.92/1.61/1.61MB for 3 favorable families. … At 20k, 8+pilot vs verified presort baseline speedups 4.01x disk,3.44x square,3.85x cluster; at 2k,1.82/1.75/1.51.  
*Sources:* [arXiv 2303.10581](https://arxiv.org/abs/2303.10581)  
*Related:* [offline-gpu-math-workshop/vulkan-ggx-pilot](materials.md#offline-gpu-math-workshop-vulkan-ggx-pilot)  
*Where:* [`mathdot/research/google-math-corpus-inventory/hull-interior-filter`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/hull-interior-filter), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-interval-dft-zonotope"></a>
**Tight interval DFT amplitude and phase: offline authored spectral QA.** Tighter limits for wave strength and phase from uncertain samples.  
*From its notes:* No Lean proof replay or complete manuscript review. … Held-out small max normalized amplitude difference 1.01e-15, phase span difference 7.15e-16 rad, total amplitude interval width reduced 12.67%, phase interval width reduced 20.69% on pairs with comparable phase. … Held-out larger max normalized amplitude difference 3.67e-15, phase span difference 3.42e-15 rad, total amplitude width reduced 14.15%, phase width reduced 24.48% on pairs with comparable phase;  
*Where:* [`mathdot/research/google-math-corpus-inventory/interval-dft-zonotope`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/interval-dft-zonotope), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-mirror-pair-block-solve"></a>
**Mirror-pair block factorization for authored symmetric offline scalar systems.** Split symmetric equation systems in two halves: 4 times less work.  
*From its notes:* Source: arXiv:2503.08227 BlockInversion.lean, proves storage/count identities at 198/210 and exact decoupling for specific 36-point Poisson box at 356. … Transfer is established symmetry/block diagonalization, not a new theorem or automatic generalization of that mesh. … Dense factor inner updates 4.0007–4.0476x fewer; … 50% dense square matrix/factor storage, not including input/guard workspace.  
*Sources:* [arXiv 2503.08227](https://arxiv.org/abs/2503.08227), [github.com/google-deepmind/formal-papers-2025/blob/2b76adaae](https://github.com/google-deepmind/formal-papers-2025/blob/2b76adaaed316373e74e4d8467083fc1f8d8b6c7/arxiv/2503.08227/Papers/arxiv_2503_08227/BlockInversion.lean#L198)  
*Where:* [`mathdot/research/google-math-corpus-inventory/mirror-pair-block-solve`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/mirror-pair-block-solve), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-weighted-sampler"></a>
**Guarded reusable exact integer weighted sampler (research only).** Exact weighted random choice with whole numbers, for repeated draws.  
*From its notes:* Do not modify existing RandomPCG::rand_weighted, RNG cursor/sequence, zero or invalid input behavior, or any game loot rules. … A new explicit reusable sampler API could accept authored float32 weights only if exact common lattice and total fit in unsigned 64-bit. … Scope not arbitrary binary64, not arbitrary exponent span. … For uniform uint64 source, reject words less than (-T mod T), then r=x mod T.  
*Sources:* [arXiv 2506.14062](https://arxiv.org/abs/2506.14062)  
*Related:* [proof-dyadic-weighted-sampling](#proof-dyadic-weighted-sampling)  
*Where:* [`mathdot/research/google-math-corpus-inventory/weighted-sampler`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/weighted-sampler), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="grh-weighted-schur-transfer"></a>
**Direct GRH review: weighted Schur/Collatz error bound for pruned transfer operators.** Error limit when small entries of a light or heat transfer matrix are dropped, from a weighted row sum.  
*From its notes:* This follows the two dedicated direct-source batches, totaling 21 newly screened modules across the three research passes, not proof replay nor complete corpus ingestion. … The arithmetic SchurTest uses Cauchy–Schwarz with reciprocal weights; … This is optional offline QA of explicitly stored linear transfer matrices when pruning is beneficial, not direct shader approximation, not per-frame gameplay, not general image/perceptual or pointwise error guarantee.  
*Where:* [`mathdot/research/grh-weighted-schur-transfer`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/grh-weighted-schur-transfer), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="guarded-barycentric-precompute"></a>
**Guarded reusable barycentric coordinates (HOLD).** Reusable triangle coordinates with a safe fallback for thin triangles. Not a general replacement.  
*From its notes:* Input coordinates are represented finite local values; no recovery of earlier rounded-away geometry. … The output target is orthogonal projection onto the affine triangle plane, possibly outside the triangle, NOT closest point on bounded triangle, inside/outside collision, UV clamping, or original unrounded geometry. … Source-equivalent real_t Gram: 835/1272 failed tolerance. … Extrapolated T=[(0,0,0),(1,0,0),(1,3×2^-70,0)], P=(.1,.1,.5) produces weights of order ±3.9353e19.  
*Sources:* [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html), [doc.cgal.org/5.5.5/Barycentric_coordinates_2/index.html](https://doc.cgal.org/5.5.5/Barycentric_coordinates_2/index.html)  
*Related:* [native-barycentric](#native-barycentric), [guarded-point-triangle-distance](#guarded-point-triangle-distance)  
*Where:* [`mathdot/research/guarded-barycentric-precompute`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/guarded-barycentric-precompute), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="guarded-curve-arc-length"></a>
**Projected derivative-energy bounds for cubic arc length (HOLD).** Length of a cubic curve with a proven error, where fixed sampling misses the tolerance in about a third to a half of hard cases.  
*From its notes:* Potential offline or opt-in Curve3D arc-length helper, not a replacement for baked interpolation semantics. … 77.34% fewer subdivision nodes and 4 vector norm evaluations per visited node in both, with cached edge norms. … Counts are not equal-cost runtime and no speedup claimed without timing. … Both methods accepted all 160, zero observed bracket violations relative to reference (comparison slack 1e−8 world units in source); projected maximum midpoint error .6052 tolerance units.  
*Sources:* [sciencedirect.com/science/article/pii/0925772195000542](https://www.sciencedirect.com/science/article/pii/0925772195000542)  
*Related:* [native-cubic-arc-length](#native-cubic-arc-length), [proof-certified-bezier-length](#proof-certified-bezier-length), [outward-curve-arc-length](#outward-curve-arc-length)  
*Where:* [`mathdot/research/guarded-curve-arc-length`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/guarded-curve-arc-length), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="guarded-point-triangle-distance"></a>
**Guarded point–triangle distance: interval and edge-tube research.** Distance from a point to a triangle with proven limits, also for thin triangles.  
*From its notes:* That witness showed scalar cross projection improved distance but did not supply a certified feature predicate. … Here we return explicit conservative distance enclosures and UNCERTAIN rather than guessing a feature. … For u=B-A, v=C-A, q=P-A, n=u×v and D=/n/², when D's lower bound is positive, the exact plane distance squared is (q·n)²/D. … 82.66% fewer refusals with edge-tube lower bound;  
*Sources:* [geometrictools.com/Documentation/DistancePoint3Triangle3.pdf](https://www.geometrictools.com/Documentation/DistancePoint3Triangle3.pdf), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html)  
*Related:* [native-segment-distance](physics.md#native-segment-distance), [guarded-segment-distance](physics.md#guarded-segment-distance), [guarded-barycentric-precompute](#guarded-barycentric-precompute)  
*Where:* [`mathdot/research/guarded-point-triangle-distance`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/guarded-point-triangle-distance), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="outward-curve-arc-length"></a>
**Outward-bounded cubic arc length, offline candidate (HOLD).** Curve length with a proven error in 76 % fewer steps than plain splitting.  
*From its notes:* Builds on guarded-curve-arc-length research and Gravesen 1997. … Goal: opt-in arc length of a supplied cubic Bézier independent of baked samples. … Potentially infinite abs budget under scaling is saturated to MAX (safe lower estimate if positive required scaling overflowed). … One minimum-subnormal chord: [0, 2×MIN], midpoint MIN accepted for loose absolute tolerance; pure relative tolerance refuses.  
*Sources:* [sciencedirect.com/science/article/pii/0925772195000542](https://www.sciencedirect.com/science/article/pii/0925772195000542)  
*Related:* [proof-certified-bezier-length](#proof-certified-bezier-length), [native-cubic-arc-length](#native-cubic-arc-length), [guarded-curve-arc-length](#guarded-curve-arc-length)  
*Where:* [`mathdot/research/outward-curve-arc-length`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/outward-curve-arc-length), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-bose-periodic-spectral-diffusion"></a>
**Bose-measure inspired periodic spectral diffusion (research only).** A blur with a positive long-tailed kernel for repeating textures.  
*From its notes:* Source uses independent standard exponential E and standard Gaussian plane vector G, U=√(2E)G. … At r≤1/8 the four-term polynomial a is a lower bound and error ≤2ζ(10)r^102.004 r^10. … For r≥3 a=πr−1 positive lower and error δ=2πr/expm1(2πr), decreasing. … Also compare cheap sqrt model y²/(1+√(4+y²)) (matching two asymptotic orders), observed ≤3.05% symbol relative error, gain abs error up to.01062 in sampled uncalibrated times, independent positivity proof not claimed.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L3977-L4088)  
*Related:* [sss-positive-kernel-aggregation](speed.md#sss-positive-kernel-aggregation), [proof-filtered-spectral-product](textures.md#proof-filtered-spectral-product)  
*Where:* [`mathdot/research/proof-bose-periodic-spectral-diffusion`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-bose-periodic-spectral-diffusion), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-bounded-planar-motion"></a>
**Proof technique inventory V: path displacement and bounded planar endpoint integration.** Limit of how far points can move on a path.  
*From its notes:* Source: OpenAI, The extended Riemann hypothesis for Dedekind zeta functions (11 December 2026), official PDF, searchable mirror. … These are targeted observations, not a complete proof verification. … No outward error certification, F32/native runtime guarantee or repeated-batch drift bound. … Recurrence error vs direct =2.91e-15 across heldout.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=1](https://4unitmaths.com/erh-openai.pdf#page=1)  
*Where:* [`mathdot/research/proof-bounded-planar-motion`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-bounded-planar-motion), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-capped-table-suffix-count"></a>
**Family115 — exact small labeled allocation counts by dynamic cap-suffix symmetry.** Count exactly how many ways items fit into capped slots (loot, puzzles).  
*From its notes:* This model samples uniformly from labeled integer tables with exact row and column margins when the count is tractable. … It does not change existing RNG, loot probabilities, gameplay, equipment rarity, character policy, engine code, or authored constraints. … Separate companion claims FPRAS counting cell-bounded tables, not exact sampler. … All labels distinct; no lower bounds, costs, probabilities, symmetry-breaking adjacency, or other constraints except caps.  
*Sources:* [arXiv 1301.6635](https://arxiv.org/abs/1301.6635), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Exact-Uniform-Sampling-of-Contingency-Tables-with-Arbitrary-Margins-September-24-2026/build/sections/introduction.tex#L18-L41), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Exact-Uniform-Sampling-of-Contingency-Tables-with-Arbitrary-Margins-September-24-2026/build/sections/model-and-graph.tex), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Exact-Uniform-Sampling-of-Contingency-Tables-with-Arbitrary-Margins-September-24-2026/build/sections/signatures.tex) and 2 more in the notes  
*Where:* [`mathdot/research/proof-capped-table-suffix-count`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-capped-table-suffix-count), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-certified-bezier-length"></a>
**Certified cubic Bezier length QA (proof transfer VII; research-only).** Curve length with a proven error, first version.  
*From its notes:* All512 per certificate method meet =1mm interval, zero independent oracle discrepancies (2e-9 comparison allowance only for numeric oracle). … Widest bound evals67,816 vs uniform129,344 (47.6% fewer) vs local96,582 (29.8% fewer). … Positive upper/lower certification is exact, not inferred from oracle testing. … Worst priority midpoint error .000315652.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=1](https://4unitmaths.com/erh-openai.pdf#page=1), [sciencedirect.com/science/article/pii/0925772195000542](https://www.sciencedirect.com/science/article/pii/0925772195000542), [orbit.dtu.dk/en/publications/adaptive-subdivision-and-the-le](https://orbit.dtu.dk/en/publications/adaptive-subdivision-and-the-length-and-energy-of-b%C3%A9zier-curves/)  
*Related:* [native-cubic-arc-length](#native-cubic-arc-length), [outward-curve-arc-length](#outward-curve-arc-length), [guarded-curve-arc-length](#guarded-curve-arc-length)  
*Where:* [`mathdot/research/proof-certified-bezier-length`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-certified-bezier-length), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-delayed-carry-accumulation"></a>
**Proof technique inventory III: activation, precision and delayed carry.** Add many small numbers in whole-number form without losing digits.  
*From its notes:* Source: OpenAI, The extended Riemann hypothesis for Dedekind zeta functions (11 December 2026), official PDF, searchable mirror. … Assume explicit authored input grid 2^-24, finite nonnegative input weights, known count bound N=8192 and maximum term cap M, declared absolute pre-output quantization error tolerance E. … Then total quantization error is bounded by N2^(-p-1), or exactly zero when p=24 on this admitted grid. … Use one unsigned 32-bit accumulator if NQmax=2^32-1.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=1](https://4unitmaths.com/erh-openai.pdf#page=1)  
*Related:* [raw-dec07-sphere-entry-stability](#raw-dec07-sphere-entry-stability)  
*Where:* [`mathdot/research/proof-delayed-carry-accumulation`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-delayed-carry-accumulation), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-directional-hessian"></a>
**Directional Hessian reconstruction using a fourth-moment frame (HOLD).** Curvature of a field from few directions: 9 to 20 % better at equal cost.  
*From its notes:* Results: all fourth-moment entries matched to 2.22e−16; quadratic RMS 3.31e−14. … Equal-budget candidate improves smooth-wave RMS ~9–10%, quantized ~16%, sphere ~20%. … Compared with 19 calls candidate slightly improves smooth waves, worsens sphere ~1.1%, worsens quantized ~2.9%, and has some per-case regressions. … Near cusp at radius 0.01 with h=.05, all RMS errors ~100: smooth-region restriction vital; no generic SDF claim.  
*Sources:* [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Derivatives/Vacuum/TightFrames.lean)  
*Where:* [`mathdot/research/proof-directional-hessian`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-directional-hessian), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-dpp-fourier-sample-variance"></a>
**Finite Fourier projection determinantal sampling — variance witness (HOLD).** Sample points that repel each other lower noise for simple waves. Not for general shading.  
*From its notes:* No proof verification, original forest theorem not used. … Finite projection DPP and Fourier variance are established mathematics. … Candidate independently compares exact expected sample error in a deliberately authored finite periodic patch, not a new theorem or paper algorithm. … This candidate estimates the mean of a larger finite authored periodic patch via sub-sampling; it is not that operation and is not a replacement for exact 2×2.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/231.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/StronglyRayleighDPP.lean#L153-L179)  
*Where:* [`mathdot/research/proof-dpp-fourier-sample-variance`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-dpp-fourier-sample-variance), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-dyadic-weighted-sampling"></a>
**Exact-sequence weighted sampler for immutable authored dyadic distributions (proof transfer VI).** Weighted random choice with the same results as Godot's, faster for big fixed tables.  
*From its notes:* Assumptions: weights already binary32, finite nonnegative; declared common quantum q=2^k, integer k in [-32,32]; each w_i/q is a nonnegative integer and cumulative sum M=2^24; table length 1..65536; exact immutable owned snapshot. … No rounding/quantizing arbitrary input to qualify. … For heldout balanced 4096 entries, 12 tables and 4,272 draws, strong cached-linear sum build + query visits 8,818,875 vs prefix build + query100,441 (98.86% reduction, ~87.8x fewer visits).  
*Sources:* [doi 10.1145/355744.355749](https://doi.org/10.1145/355744.355749), [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=1](https://4unitmaths.com/erh-openai.pdf#page=1)  
*Related:* [google-math-corpus-inventory/weighted-sampler](#google-math-corpus-inventory-weighted-sampler)  
*Where:* [`mathdot/research/proof-dyadic-weighted-sampling`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-dyadic-weighted-sampling), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-endpoint-projector-purification"></a>
**Proof technique inventory: angular and operator-filtering ideas.** Clean up masks that should be 0 or 1 by a smooth step polynomial.  
*From its notes:* Source: OpenAI, The extended Riemann hypothesis for Dedekind zeta functions, December 11, 2026, official publication, searchable PDF mirror. … Page numbers are printed page numbers, line ranges refer to retrieved mirror text and may vary with extraction. … This is a targeted reading, not complete verification of the 145-page proof. … For eps=.05, mean Frobenius error .080523→.008911 after cubic.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf](https://4unitmaths.com/erh-openai.pdf)  
*Related:* [smooth-normal-sector-invariance](geometry.md#smooth-normal-sector-invariance)  
*Where:* [`mathdot/research/proof-endpoint-projector-purification`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-endpoint-projector-purification), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-laguerre-temporal-certificates"></a>
**Proof-transfer research: guarded temporal certificates for finite Laguerre fields.** Moving cell patterns: skip the search while the old winner is provably still nearest.  
*From its notes:* OpenAI math release family 374, Sharp One-Third Stability of Brenier Maps, September 25 2026. … Coherent common drift cancellation drastically improves point cache score counts (1.79%,6.05%,13.54% direct for 16/64/256); large motion near direct (~96.6–99.8%). … Small motion 15.07% / 10.85% / 23.77% for 16/64/256, top4 better on16 (8.20%). … Coherent common affine gauge 0.737% /0.696% /0.406%.  
*Sources:* [github.com/openai/math/blob/main/preprints/Sharp-One-Third-S](https://github.com/openai/math/blob/main/preprints/Sharp-One-Third-Stability-of-Brenier-Maps-September-25-2026/article.pdf), [github.com/openai/math/blob/main/lean/docs/374.md](https://github.com/openai/math/blob/main/lean/docs/374.md), [github.com/openai/math/blob/main/lean/ComparatorChallenges/B](https://github.com/openai/math/blob/main/lean/ComparatorChallenges/Brenier.lean)  
*Where:* [`mathdot/research/proof-laguerre-temporal-certificates`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-laguerre-temporal-certificates), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-metric-medoid-proxy-certificate"></a>
**Family125: exact small-budget metric medoid selection by certified proxy groups.** Choose a few best examples exactly, with 19 % of the work for tight groups.  
*From its notes:* Read actual p.2 §1.1, Theorem1.1 introductory statement via PDF text streams; … Lean scope describes exact-budget recovery from an anchor with sufficiently low proxy-assignment error and few missing distinct proxies. … Sum these lower and upper bounds across groups. … Choose a promising subset using smallest upper bound, evaluate its true cost, then visit subsets sorted by lower bound, while lower bound = incumbent.  
*Sources:* [github.com/openai/math/blob/main/preprints/Single-Exponentia](https://github.com/openai/math/blob/main/preprints/Single-Exponential-Recovery-and-Bounded-Price-Strictness-for-Metric-k-Median-September-24-2026/paper.pdf), [github.com/openai/math/blob/main/lean/docs/125.md](https://github.com/openai/math/blob/main/lean/docs/125.md)  
*Where:* [`mathdot/research/proof-metric-medoid-proxy-certificate`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-metric-medoid-proxy-certificate), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-parametric-linear-basis-cache"></a>
**Exact parametric weighted linear-basis interval cache (research only).** Keep the best independent set while weights change along a line.  
*From its notes:* Our finite algorithm follows classical weighted matroid greedy/fundamental circuit optimality, not proof implementation or original theorem. … A finite fixed table of authored integer coefficient vectors in Q^d, full rank d, e.g. conceptual symbolic channels in a generated procedural asset pipeline. … Sufficiency via candidate replacement/exchange or threshold ranks; necessity via improving exchange. … Check only exact support for potential failing candidates; build echelon lazily.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L4250-L4301), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L4395-L4449), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/RemainingTerms/SiegelLemma.lean#L98-L116)  
*Where:* [`mathdot/research/proof-parametric-linear-basis-cache`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-parametric-linear-basis-cache), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="ramanujan-lps-so3q"></a>
**$\mathrm{GL}_2$ Ramanujan–Petersson Spectral Geometry Witness (ramanujan-lps-so3q).** Well-spread rotations and well-connected networks from number theory, in exact fractions that agree on every machine.  
*From its notes:* Standalone, zero-conflict C++17 reference header and benchmark witness evaluating two discrete constructions from $\mathrm{GL}_2$ Ramanujan–Petersson spectral theory for game-engine graph topology and cross-platform deterministic 3D rotations: … This directory touches no shared engine source, registration tables, shaders, or defaults. … results.json — Structured output emitted identically across -O2, -O2 -DNDEBUG, and -O1 -g -fsanitize=address,undefined.  
*Sources:* [doi 10.1007/BF02126799](https://doi.org/10.1007/BF02126799), [doi 10.1002/cpa.3160390710](https://doi.org/10.1002/cpa.3160390710), [doi 10.1016/j.aim.2017.06.022](https://doi.org/10.1016/j.aim.2017.06.022), [doi 10.1109/CVPR52688.2022.00811](https://doi.org/10.1109/CVPR52688.2022.00811)  
*Where:* [`mathdot/research/ramanujan-lps-so3q`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/ramanujan-lps-so3q), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="raw-dec07-sphere-entry-stability"></a>
**Raw Dec7 source screen and sphere-entry cancellation witness.** Ray enters a sphere: a form without canceling digits, for far or huge spheres.  
*From its notes:* Raw files intentionally contain sorry as statement templates; no raw proof replay, no claim semantic equivalence across rewritten corpora. … BogomolovMiyaokaYau: arithmetic stable curve model over number fields, genus≥2, bounded degree, determinant global sections frames/degree identities, node sums and arithmetic discriminant/conductor, computable bounds. … Does not give floating-point error/cancellation bound, especially not low-degree quadratic.  
*Sources:* [github.com/AndrewVSutherland/alpoge-anon-claude/tree/d4095ec](https://github.com/AndrewVSutherland/alpoge-anon-claude/tree/d4095ece07abc1a29b3b774a14932f72dc158b13/statements), [math.mit.edu/~drew/alpoge-anon-claude/](https://math.mit.edu/~drew/alpoge-anon-claude/)  
*Related:* [proof-delayed-carry-accumulation](#proof-delayed-carry-accumulation)  
*Where:* [`mathdot/research/raw-dec07-sphere-entry-stability`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/raw-dec07-sphere-entry-stability), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="ray-triangle-integer-reference"></a>
**Closed-triangle incidence reference: shared vertex/edge misses (HOLD).** Exact whole-number reference for rays that hit an edge or corner shared by triangles.  
*From its notes:* An offline numerical research fixture, not a replacement ray, picker, collision or engine API. … Shewchuk, 1997 (adaptive robust predicates). … The shearing baseline in this experiment is a naive double implementation, not a faithful implementation of the paper. … witness.gd reports native outputs on two independently exact t=2 shared-vertex pairs, not a passing correctness test for the current engine.  
*Sources:* [jcgt.org/published/0002/01/05/](https://jcgt.org/published/0002/01/05/), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html)  
*Related:* [triangle-shared-edge-missing-only](physics.md#triangle-shared-edge-missing-only)  
*Where:* [`mathdot/research/ray-triangle-integer-reference`](https://github.com/kasherdata/Mathdot/tree/e81f44a5be64994b638b4f680a110d64c7cee4db/mathdot/research/ray-triangle-integer-reference), branch `review/ray-triangle-integer-reference`, commit e81f44a5be, 2026-12-27

<a id="weighted-coarse-diffusion-qa"></a>
**Variable-mass aggregate diffusion, interval guard and strong PCG controls.** Spreading values in groups, with an error limit; an ordinary solver stays the baseline.  
*From its notes:* For an authored fixed partition a(i), define group mass M_a=Σ_i m_i, group concentration bar_a=Σ_i b_i/M_a, cross-group rate q_ij (here group-indexed q_ib)=Σ_{j in b}w_ij/m_i, and group-average rate Q_ab=Σ_{i in a}m_i q_ib/M_a. … Gap bounds l_ab≤q_ib−Q_ab≤h_ab are computed once from the actual topology/masses. … Maximum accumulated error observed 0.#; maximum accumulated observed residual bound 0.#. … Guard failures fall back to previous-state PCG.  
*Where:* [`mathdot/research/weighted-coarse-diffusion-qa`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/weighted-coarse-diffusion-qa), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Idea (1)

<a id="cross-lane-synthesis"></a>
**Cross-lane synthesis — living research queue.** Dots' running list of ideas that combine several studies.  
*From its notes:* The goal is to connect independent validated research results into stronger candidate methods, not call familiar mathematical identities new theorems. … Each proposal has explicit domains, strong controls, costs, and a falsifiable outcome. … Maximum absolute joint error 6.66e−16 vs explicitly expanded per-texel reference. … For bone segment length L and independently certified endpoint lower bounds a,b, the entire segment has lower bound max(a−L,b−L,(a+b−L)/2).  
*Sources:* [arXiv 2612.21477](https://arxiv.org/abs/2612.21477)  
*Related:* [efficiency-memory-portfolio](speed.md#efficiency-memory-portfolio), [frontier-beckmann-mixture](materials.md#frontier-beckmann-mixture)  
*Where:* [`mathdot/research/cross-lane-synthesis`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/cross-lane-synthesis), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Right but tiny (3)

<a id="flt-authored-grid-plane-feasibility"></a>
**Authored dyadic convex plane triple validation (QA candidate, ordinary double baseline equally good).** Whole-number test for which three planes make a corner of a convex body. Plain doubles do as well.  
*From its notes:* Native test directly calls Geometry3D.compute_convex_mesh_points; candidate standalone only. … Cleared data prime q≠2,3, good reduction and rational model change; chooses cleared denominator not divisible by q via products of local denominators. … Shared-cloud standalone C++ GCC14.2.0 -O3 7 rotating runs, 8×171,804 triples per repeat, cache creation and output vectors included: medians source float59.45ms, double cached reciprocal59.97, double cached divide51.72, exact grid49.14.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_WeierstrassProjModel_exists_zChartAway_equiv_coordinateRing.lean#L627-L660), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_FLT_ModelTransfer_exists_clearedData_not_dvd.lean#L265-L290), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_WeierstrassProjModel_variableChange_eq_one_of_projMap_eq_id.lean#L21-L46)  
*Where:* [`mathdot/research/flt-authored-grid-plane-feasibility`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-authored-grid-plane-feasibility), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="flt-rational-denominator-cert"></a>
**FLT constructive source: modular rational-denominator root exclusion.** Prove that a polynomial has no rational root from remainders. A tool for exact checks only.  
*From its notes:* They convert rational root a/b to a homogeneous integer zero with coprime a,b, then show no nonzero projective solution modulo 7. … If P(a/b)=0 for reduced a,b, then homogenized P(a,b)=0 and (a,b) is a nonzero pair mod every prime. … Random degree3–7: 2634/2700 absence certificates, exact candidate evaluations191582→8260, median 176.5→39ms (4.5× in this specific JS benchmark). … Planted rational roots all1300 require fallback, overhead 117→164ms (1.40× slower).  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_ModularCurve_fifteenIsogenyJ_of_hauptmodul_memberships.lean#L151)  
*Where:* [`mathdot/research/flt-rational-denominator-cert`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-rational-denominator-cert), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-progressive-triangle-sampling"></a>
**Quasi-uniform triangle area sampling: measured conditional benefit, no generic replacement.** Evenly spread points on a triangle that can be extended; helps in some shapes only.  
*From its notes:* Corrected formula: partial mesh ratio bound depends on maximum median, longest side/area and shortest side, not the printed false min or exact arbitrary-shape separation rescale. … Equilateral complete prefixes have ratio 2. … Deterministic centroid wins 71/84 shape/family/budget heldout cells relative to best randomized comparator, loses 13; worst 1.64x RMSE. … Randomized vdC wins only 18/84 and loses 66, worst 2.58x.  
*Sources:* [arXiv 2511.07909](https://arxiv.org/abs/2511.07909)  
*Related:* [google-qmc-lightmapper](bounced-light.md#google-qmc-lightmapper)  
*Where:* [`mathdot/research/google-math-corpus-inventory/progressive-triangle-sampling`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/progressive-triangle-sampling), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Record (4)

<a id="gln-corpus-heat-transfer"></a>
**constantterm/gln public corpus: pinned inventory + heat-kernel transfer.** List of a public proof collection and one idea from it: averages of spreading heat over a time span.  
*From its notes:* GaussianModel largest immediate groups: FormsAsCovers 5,970; … ForMathlib Analysis 47, LinearAlgebra 47. … AllRanks/Ball/Gap/HeatKernel:48–94 uses normalized Gaussian density, Fourier/cosine transform and integrates time over st. … Fine for exact algebra, not generic nonnormal operator error/FFT performance.  
*Sources:* [github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/README.md), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Challenge.lean#L1-L20), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/comparator.json) and 3 more in the notes  
*Where:* [`mathdot/research/gln-corpus-heat-transfer`](https://github.com/kasherdata/Mathdot/tree/6df060f10300954612808f72e595843c60e33d15/mathdot/research/gln-corpus-heat-transfer), branch `review/gln-corpus-heat-transfer`, commit 6df060f103, 2026-12-29

<a id="gln-deeper-analysis-identities"></a>
**Deeper GLn analysis body screen.** Ten more proof files screened; no direct use.  
*From its notes:* 10 previously unindexed source-module excerpts selected from ForMathlib Analysis and Calculus. … This is a textual selected-body review, not any theorem or headline validation, no proof execution or dependencies installed. … Local lexical absence/presence of sorry does not establish transitive validity.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Analysis/TentFunction.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Analysis/HomogeneousLatticeSum.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Analysis/Mellin/Laplace.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Analysis/Mellin/SmoothMean.lean) and 6 more in the notes  
*Related:* [convex-geometry-screening-notes](#convex-geometry-screening-notes)  
*Where:* [`mathdot/research/gln-deeper-analysis-identities`](https://github.com/kasherdata/Mathdot/tree/0b47d5325f984640388e5440021ee6d978b34a68/mathdot/research/gln-deeper-analysis-identities), branch `review/gln-deeper-analysis-identities`, commit 0b47d5325f, 2026-12-30

<a id="proof-balanced-periodic-representative"></a>
**Proof technique inventory II: balanced representatives and nearest periodic image.** Nearest copy in a repeating lattice; the classic method.  
*From its notes:* Source: OpenAI, The extended Riemann hypothesis for Dedekind zeta functions (11 December 2026), official paper, searchable PDF mirror. … This pass selectively examines sections not used for the earlier endpoint-projector experiment. … These are readings of the paper's arithmetic tensor argument, not direct applications of its conclusion. … Any integer row outside floor/ceil(beta) is at least one row spacing away, squared lower bound D²/U, strictly exceeding that upper bound.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=1](https://4unitmaths.com/erh-openai.pdf#page=1)  
*Related:* [proof-periodic-support-lattice](textures.md#proof-periodic-support-lattice)  
*Where:* [`mathdot/research/proof-balanced-periodic-representative`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-balanced-periodic-representative), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="riemann-transfer"></a>
**Research note: December 2026 Riemann proof methods and possible graphics transfer.** Notes on the December 2026 proofs about the Riemann hypothesis and what could carry over to graphics.  
*From its notes:* Andrew Sutherland's MIT independent GRH verification and ERH verification report checking formal statements across independent proof systems. … We did not independently prove these theorems or execute their proofs. … No reliance on RH is required for the proposed graphics research. … Measure actual simulated finite-cache traffic, scheduling cost, failure on disjoint and dynamic dependency patterns, then real cache/GPU hardware before adoption.  
*Sources:* [claymath.org/news/millennium-prize-problems-update-2/](https://www.claymath.org/news/millennium-prize-problems-update-2/), [math.mit.edu/~drew/grh/](https://math.mit.edu/~drew/grh/), [math.mit.edu/~drew/erh/index.html](https://math.mit.edu/~drew/erh/index.html), [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L660-L1050) and 4 more in the notes  
*Where:* [`mathdot/research/riemann-transfer`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/riemann-transfer), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Failed (8)

<a id="convex-geometry-screening-notes"></a>
**Additional actual source triage: convex/metric geometry, no implementation selected.** Convex geometry theorems screened for use: nothing usable.  
*From its notes:* Read family scopes plus comparator theorem statements below. … Comparators contain sorry; no Lean kernel replay, full proof or paper ingestion. … Reviewer distinguishes statements from practical finite algorithms. … These screens are negative/deferred intentionally: actual hypotheses do not match general graphics, physics or animation runtime.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/MahlerConjecture.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/GeneralMahler.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/SymmetricPolar.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/HyperbolicCones.lean) and 3 more in the notes  
*Related:* [gln-deeper-analysis-identities](#gln-deeper-analysis-identities)  
*Where:* [`mathdot/research/convex-geometry-screening-notes`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/convex-geometry-screening-notes), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="flt-centered-matrix-power"></a>
**Centered Cayley–Hamilton update fast-forward (HOLD).** Skip many steps of a constant 2x2 update at once: with its safety test it's slower than stepping.  
*From its notes:* An explicitly constant isolated 2x2 discrete linear update, such as an offline linear two-state animation/filter, can be skipped by matrix powering. … No eligible candidate exceeded baseline error by 1e−12. … Unguarded reduced timings medians ~73/69 ms vs scalar baseline 94/93 ms; guarded total ~109/108 ms, slower than strong scalar binary. … Closed form ~45 ms but loses some precision in near-repeated/elliptic cases.  
*Sources:* [github.com/anthropics/fermats-last-theorem/tree/6e837e753555](https://github.com/anthropics/fermats-last-theorem/tree/6e837e75355538c7f80bab5b956861e86c4eacc2), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Matrix_trace_pow_eq_of_trace_eq_of_det_eq.lean#L5-L15), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Matrix_trace_pow_eq_sum_pow.lean#L5-L16), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_Matrix_pow_five_eq_one_of_trace_sq_add_trace_sub_one.lean#L14-L39) and 1 more in the notes  
*Where:* [`mathdot/research/flt-centered-matrix-power`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-centered-matrix-power), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="gln-heat-sparse-challenge"></a>
**Sparse graph challenge: coarse heat residual vs positive Chebyshev baseline.** Against a strong ordinary method (Chebyshev) the coarse way loses.  
*From its notes:* HOLD general coarse graph implementation. … Independent challenge of root GLₙ heat/coarse synthesis, base #. … Since t/(1+dt)≤h_d(t)≤t, and h_d increasing, lower=max(H(m)h_d(a),M1/(1+d b)), upper=min(H(m)h_d(b),M1), intersect with cell bounds. … Basis1 hard 4×4 blocks k36; basis2 overlapping bilinear tents k49, sparse P and R=P chol(PᵀP)^{-T}; basis3 tiny separable low-frequency cosine3×3 k9, authored smooth coordinate domain only.  
*Where:* [`mathdot/research/gln-heat-sparse-challenge`](https://github.com/kasherdata/Mathdot/tree/cfafe2432a38ce27200608d60c3eb541e0815800/mathdot/research/gln-heat-sparse-challenge), branch `review/grumbus-gln-heat-sparse-challenge`, commit cfafe2432a, 2026-12-29

<a id="google-math-corpus-inventory-raster-zernike-edge"></a>
**Raster Zernike polynomial moments: strong row-run baseline wins.** Shape moments along edges lose to plain row sums.  
*From its notes:* MeshAndAlgorithm.lean:987 internal raster edge cancellation exact Clenshaw–Curtis. … An offline diagnostic can compare source mask moments after simplification/resampling, not replace the bitmap/polygon creator. … Edge loses strong row-run in all these medians, even rectangle with four merged boundaries because full raster scans dominate; no savings from already-known explicit polygon boundary evaluated in isolation. … Rotation magnitude error =8.9e-100 on exact 90° grid rotation.  
*Sources:* [arXiv 2607.11158](https://arxiv.org/abs/2607.11158)  
*Where:* [`mathdot/research/google-math-corpus-inventory/raster-zernike-edge`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/raster-zernike-edge), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-rpchol-landmark-selection"></a>
**Randomly pivoted PSD Cholesky landmark selection: outlier niche, failed universal hybrid.** Random pivots for low-rank approximation help only with outliers.  
*From its notes:* Source line611 supplies weaker rank-k expected trace error bound. … Transfer is standard randomized pivoted Cholesky, not new theorem. … Actual diagonal residual trace compared to rebuilt full residual, not SVD optimality; relative Frobenius error also measured. … Both diagonal/random require 512 residual matrix entries per rank-8 build; exhaustive 31,488 (61.5x).  
*Sources:* [arXiv 2601.22344](https://arxiv.org/abs/2601.22344), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2601.22344/Papers/arxiv_2601_22344/RPCholeskyBounds.lean#L1341)  
*Where:* [`mathdot/research/google-math-corpus-inventory/rpchol-landmark-selection`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/rpchol-landmark-selection), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="google-math-corpus-inventory-simplex-gradient-recovery"></a>
**Gradient-aware simplex minimax scalar recovery: strong negative for mesh-wide use.** Tighter worst case inside a triangle, but larger average error.  
*From its notes:* No current actual authored gradient field workflow established. … This is an offline CPU/JS real-arithmetic analogy only. … Skinny triangles diagnostic mean can favor minimax vs cubic but nearly all are refused and numerical cancellation/worst error remain; no selective win claimed. … Only consider offline single-simplex error-budget QA with explicit gradients and global Hessian bound.  
*Sources:* [arXiv 2212.11070](https://arxiv.org/abs/2212.11070)  
*Where:* [`mathdot/research/google-math-corpus-inventory/simplex-gradient-recovery`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/simplex-gradient-recovery), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="native-local-diffusion-benchmark"></a>
**Native guarded local diffusion benchmark (offline research).** Speed of the local weight update in real code: 0.93 times, so slower, on spread-out edits.  
*From its notes:* Scope: reusable local scalar smoothing correction with strictly positive masses and symmetric finite positive conductances, not an existing Godot smoothing solver, not nonlinear cloth, not general rigging accuracy, and not a GPU or runtime physics result. … Previous guarded-local-diffusion derived max pointwise error = max normalized residual for exact real arithmetic. … 16 distributed accepts, median speed ratio 0.93×, worst graph 0.78× p50 and .33× p95.  
*Related:* [native-local-diffusion-fixture](#native-local-diffusion-fixture)  
*Where:* [`mathdot/research/native-local-diffusion-benchmark`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/native-local-diffusion-benchmark), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="openai-spectral-discrepancy-rounding"></a>
**Discrepancy-controlled periodic spectral coefficient rounding — HOLD.** Clever rounding of wave weights loses to ordinary rounding with a local search.  
*From its notes:* Different from stochastic-spectral-microdetail (synthesizes plausible random texture), baked-spectral-microtiles (moves waves into actual native texture), GLn periodic Gaussian filtering (known Gaussian coefficients) and fractional LOD remap (unchanged quantized mips). … Periodic lattice integration controls sample placement, not rounding. … All 156 method×fixtures fixed-width holdouts within certificate (12×7+12×6); raw log included. … No broad new graphics improvement claimed.  
*Sources:* [github.com/openai/math/tree/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/tree/0364b3e06d1c3b91010358658966a9ae79491f15), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Ultraflat-real-Littlewood-polynomials-October-5-2026/build/sections/rounding.tex#L11-L101)  
*Where:* [`mathdot/research/openai-spectral-discrepancy-rounding`](https://github.com/kasherdata/Mathdot/tree/d97dbf05686e3d7453c8a22346c368f715940afb/mathdot/research/openai-spectral-discrepancy-rounding), branch `review/openai-spectral-discrepancy-rounding`, commit d97dbf0568, 2026-12-30

## Only for Godot

### Built (2)

<a id="c-delaunay-circle"></a>
**Delaunay circle.** Test for a more reliable in-circle check in Delaunay triangulation. Script only.  
*Where:* [`mathdot/checks/delaunay-circle`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/delaunay-circle), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="sphere-small-chord-entry"></a>
**Strict outside-start small-chord sphere entry — review only.** Godot's segment and sphere test returns a point inside for grazing hits.  
*From its notes:* Existing epsilon on squared chord depth skips square-root subtraction and returns the midpoint inside the sphere. … Script binder core/core_bind.cpp line1248. … Reproduce node witness.mjs results.json; node witness.mjs --native cases.txt; g++ -std=c++17 -O3 -ffp-contract=off exact.cpp -o exact; ./exact cases.txt; repeat with -DDOUBLE_REAL. … F32 translated error remains ~1.98e-5 radii due point quantization; admitted tiny axial/oblique point worst 6e-8 radii, grazing 6.5e-11.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-critical-loga](https://github.com/openai/math/blob/main/preprints/The-critical-logarithmic-correction-for-the-planar-XY-model-October-5-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Square-lattice-FK](https://github.com/openai/math/blob/main/preprints/Square-lattice-FK-interfaces-and-nested-loops-for-1-leq-q-lt-4-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/From-critical-cro](https://github.com/openai/math/blob/main/preprints/From-critical-crossings-to-quenched-near-critical-universality-in-Voronoi-percolation-October-5-2026/critical-crossings-quenched-near-critical-universality-voronoi-percolation.pdf), [github.com/openai/math/blob/main/preprints/The-Gaussian-free](https://github.com/openai/math/blob/main/preprints/The-Gaussian-free-field-limit-of-the-balanced-six-vertex-model-with-variance-multiplier-1-over-arcsin-c-over-2-September-23-2026/The-Gaussian-free-field-limit-of-the-balanced-six-vertex-model-with-variance-multiplier-1-over-arcsin-c-over-2-September-23-2026.pdf) and 2 more in the notes  
*Related:* [frontier-sphere-box-sweep](physics.md#frontier-sphere-box-sweep), [frontier-cubic-swept-sphere](physics.md#frontier-cubic-swept-sphere), [point-segment-range-projection](#point-segment-range-projection)  
*Where:* [`mathdot/research/sphere-small-chord-entry`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/sphere-small-chord-entry), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### On a branch (4)

<a id="guarded-point-triangle-native"></a>
**Opt-in native guarded point–triangle distance QA candidate.** The same as an optional checking class in Mathdot.  
*From its notes:* This branch adds the bounded pure C++ header and explicit MathdotTriangleDistance ClassDB wrapper; no Face3/default/collision/rendering changes. … No native compilation or execution was available to the author of the branch: native validation pending. … Do not merge solely on synthetic JS evidence. … The native gate is stronger than prior JS test: width = absolute normalized tolerance + relative tolerance times the lower bound, computed with outward rounding.  
*Related:* [native-local-diffusion-fixture](#native-local-diffusion-fixture), [native-barycentric](#native-barycentric)  
*Where:* [`mathdot/research/guarded-point-triangle-native`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/guarded-point-triangle-native), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="native-barycentric"></a>
**Native projected barycentric candidate (UNBUILT / HOLD).** Exact triangle coordinates as a class. Written, not built.  
*From its notes:* Separate review-only draft based on current main #. … Research basis: review/guarded-barycentric-precompute exact offline reference at #. … Algebra: n'=n/2^ne, det'=n'·n', g=(b×n')/det' × 2^-ne, h=(n'×a)/det' × 2^-ne, v=(P-A)/scale·g, w=...·h, u=1-v-w. … All basic operations use outward endpoints or existing checked Ops; positive denominator lower required; any unsupported/nonfinite/overflow or uncertain determinant refuses.  
*Related:* [native-cubic-arc-length](#native-cubic-arc-length), [native-segment-distance](physics.md#native-segment-distance), [guarded-barycentric-precompute](#guarded-barycentric-precompute)  
*Where:* [`mathdot/research/native-barycentric`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/native-barycentric), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="native-cubic-arc-length"></a>
**Native cubic arc-length candidate (UNBUILT / HOLD).** Curve length with a proven error as a class. Written, not built.  
*From its notes:* This review-only C++ port uses existing checked primitive operations from mathdot_triangle_distance_math.h; no changes to its implementation or Curve3D cache. … It is intended for root's independent toolchain validation, NOT claimed compiled or test-passing. … C++ precision and node counts may differ. … Exact monotonic collinear fast path restricted to axis-aligned comparisons or small integer points with signed 64-bit cross-product bound; otherwise ordinary subdivision.  
*Related:* [proof-certified-bezier-length](#proof-certified-bezier-length), [outward-curve-arc-length](#outward-curve-arc-length), [guarded-curve-arc-length](#guarded-curve-arc-length)  
*Where:* [`mathdot/research/native-cubic-arc-length`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/native-cubic-arc-length), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="native-local-diffusion-fixture"></a>
**Optional native scalar screened diffusion correction — review only.** The local weight update as an optional class.  
*From its notes:* This isolated review adds MathdotLocalDiffusion, an explicitly configured scalar solver for the exact-real matrix A=M+tau L. … godot --headless --path . --script res://probe.gd … A failed configure invalidates the object. … solve(rhs, tolerance=1e-4, force_pcg=false) returns ok=false with error and no partial solution if input, scale, arithmetic or convergence is unsupported. force_pcg=true is an explicit matched baseline using the identical system, global audit and PCG fallback.  
*Related:* [native-local-diffusion-benchmark](#native-local-diffusion-benchmark), [guarded-point-triangle-native](#guarded-point-triangle-native)  
*Where:* [`mathdot/research/native-local-diffusion-fixture`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/native-local-diffusion-fixture), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Works on paper (4)

<a id="authored-tangent-alignment"></a>
**Authored tangent alignment / reversal policy (research only).** Turning a direction by exactly 180 degrees has no unique axis; needs an explicit rule instead of a random twist.  
*From its notes:* Exact tangent reversal has no unique shortest-arc rotation axis; only explicit authored axis/prior-up rule or resampling/refusal is valid. … Regular smooth rotation-minimizing frame approximation theory does not promise a unique frame through a cusp/reversal. … Independent stable algebra below, not new theorem. … Timing on cloud CPU varies; heldout legacy FP32 source ~100ms / 1M pairs, F64 atan2 151ms, stable 173ms, direct F64 37ms but less accurate near anti; no performance win.  
*Sources:* [cs.brown.edu/people/jhughes/papers/Moller-EBA-1999/paper.pdf](https://cs.brown.edu/people/jhughes/papers/Moller-EBA-1999/paper.pdf#page=2), [ag.jku.at/pubs/2007wjzl.pdf#page=6](https://www.ag.jku.at/pubs/2007wjzl.pdf#page=6)  
*Where:* [`mathdot/research/authored-tangent-alignment`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/authored-tangent-alignment), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="bosun-native-face3-audit"></a>
**Actual native Face3 entrypoint audit, exact representable-input oracle (HOLD runtime changes).** Closest point on a thin triangle can be badly off in single precision (226 cases over the tolerance).  
*From its notes:* Follow-up to Bosun's point-triangle witness at PR2 #. … Actual current engine core/math/face3.cpp:282 computes Gram determinant in real_t. … Normal 36 permutation queries: all finite and within normalized tolerance1e-5, max scalar scaled error ~1.77e-15. … No claims about frequency in authored game geometry or general failure on ordinary triangles.  
*Where:* [`mathdot/research/bosun-native-face3-audit`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/bosun-native-face3-audit), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="flt-vector-angle-widen"></a>
**Finite float32 vector angles: widening before cross/dot (REVIEW).** Angles between very long or very short vectors overflow in single precision; compute them in double.  
*From its notes:* For standard float32 build, finite stored vectors can overflow products or squared cross length and underflow to zero, even when the mathematical angle is well-defined. … This work is unsigned angle only, not normalize, signed_angle_to, axis sign, quaternion, tangent generation or surface normals. … L74–98 proves sphere-restriction zero implies polynomial zero; … Widened direct and widened hypot: no nonfinite, threshold failures or observed f32 disagreements against oracle.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_LanglandsTunnell_CubicInduction_exists_sum_mul_eval_sphere_eq_of_isHomogeneous.lean#L18-L30), [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_NumberField_mixedEmbedding_exists_contDiff_periodic_normAtPlace_eq_exp_polarCoord_units_and_fst_eq_and_snd_eq.lean#L166-L193)  
*Related:* [vector-angle-range-gate-independent](#vector-angle-range-gate-independent), [unbounded-ray-box-precision](physics.md#unbounded-ray-box-precision)  
*Where:* [`mathdot/research/flt-vector-angle-widen`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/flt-vector-angle-widen), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="lookat-scale-invariant-numerical-qa"></a>
**Basis / Transform3D look-at scale invariance: actual native failure and guarded wrapper (review only).** Godot's look-at gives different results or fails for very small or large vectors; a guarded wrapper scales them first.  
*From its notes:* No production changes, no GPU/PC, no matched current full engine or core patch. … core/math/basis.cpp #, 1056–1080 look-at, 97–108 orthogonal/orthonormal checks. … Actual Node3D with original positive scale (2,3,4) restores scale but recomposition produces forward along +Y instead of target; aim error 36.87°. … A wrong eligible result exceeds orthonormal/determinant error1e-5 or any axis direction error .001 rad.  
*Where:* [`mathdot/research/lookat-scale-invariant-numerical-qa`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/lookat-scale-invariant-numerical-qa), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Right but tiny (3)

<a id="point-segment-range-projection"></a>
**Extreme represented point-to-segment projection — evidence only.** Nearest point on a segment fails for astronomically large coordinates only.  
*From its notes:* This is an actual native baseline reproduction plus standalone numerical research for IEEE binary32 input coordinates. … Ordinary coordinates and deliberate tiny-segment behavior are intentionally untouched; this does not claim to repair lost coordinate precision, double-real engine builds, or all downstream distance/physics errors. … Endpoints ±3e38 cause difference overflow; large opposite coordinates and two large cancelling dot terms also fail.  
*Related:* [sphere-small-chord-entry](#sphere-small-chord-entry)  
*Where:* [`mathdot/research/point-segment-range-projection`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/point-segment-range-projection), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="projective-near-adjustment-range"></a>
**Homogeneous near-plane adjustment without reconstructing far distance (review only).** Change the near plane without computing the far distance again, for extreme ranges.  
*From its notes:* Standard perspective constructor L364–389 and off-axis frustum L476–506 store canonical negative-z-forward projection, clip NDC depth -1 near/+1 far before depth correction. … Important: builder separately stores z_far and passes inv_z_far and z_far (L455,L562); adjusting finite matrix alone does not establish clustered renderer correctness with represented infinite far. … Medians legacy22.4ms,narrow34.6ms,homogeneous22.8ms,direct23.4ms,reciprocal24.1ms.  
*Sources:* [github.com/anthropics/fermats-last-theorem/blob/6e837e753555](https://github.com/anthropics/fermats-last-theorem/blob/6e837e75355538c7f80bab5b956861e86c4eacc2/P2M/Sol/S_WeierstrassProjModel_exists_yChartAway_equiv_coordinateRing.lean#L849-L883)  
*Where:* [`mathdot/research/projective-near-adjustment-range`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/projective-near-adjustment-range), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="vector-angle-range-gate-independent"></a>
**Independent review of Vector3.angle_to float32 range gate.** Angle between extremely long or short vectors. Only the range repair is worth it.  
*From its notes:* Candidate under review: # (research-only strict input and post-result range screens, not engine patch). … This branch independently tests its exact isolated function definitions, fresh adversarial data, FMA contraction, and selected actual old native Mathdot baseline behavior. … Relative error /error//exact≈16.28, tiny absolute. … Under FMA independent accepted set had example up to79.82× relative error (different witness, tiny absolute).  
*Related:* [flt-vector-angle-widen](#flt-vector-angle-widen)  
*Where:* [`mathdot/research/vector-angle-range-gate-independent`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/vector-angle-range-gate-independent), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Record (1)

<a id="lookat-scale-invariant-independent-challenge"></a>
**Independent look-at scale guard adversarial challenge (scope correction).** Second check of the look-at repair: found roll errors just above the promised limit.  
*From its notes:* Actual Godot official 4.8 6b1d9928d and original Mathdot custom # cloud binary both return exactly identical columns for both front conventions. … Mathdot binary has exact relevant source parity established in original report. … Both directions pass existing approximate-zero gate and finite. … But x/y roll error 0.0010397249 rad/0.0010397210 rad vs exact represented up/target reference, exceeding candidate stated .001 rad wrong-eligible threshold.  
*Where:* [`mathdot/research/lookat-scale-invariant-independent-challenge`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/lookat-scale-invariant-independent-challenge), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31
