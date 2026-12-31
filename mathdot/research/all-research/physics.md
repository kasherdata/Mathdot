# Physics and collision

50 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (4)

<a id="c-deadline-walk"></a>
**Deadline-conditioned wandering (#133).** Random wandering that is certain to arrive in time: condition each step on the chance of still reaching the goal (Doob transform). Exact against path enumeration. Optional class.  
*From its notes:* An optional native reference-counted class, not a navigation replacement. … Given the base transition matrix P and final allowed goals, h(t,i) is the probability of success from state i at time t. … Bayes' rule gives P(i,j)=P(i,j) h(t+1,j)/h(t,i). … Clean rerun table setup 5.536 ms, entire sample/legality/replay loop 438.162 ms (~1.46 microseconds per step, including GDScript binding/validation).  
*Where:* [`mathdot/checks/deadline-walk`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/deadline-walk), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-k-nearest-labels"></a>
**Exact nearest distinct labels.** For each point of a graph, the nearest K different owners (territories, shops) in one search instead of K searches. Exact on 12,000 random graphs.  
*From its notes:* An optional graph tool, not an engine behavior change. … The input is a directed graph, nonnegative integer costs, and seed points with labels. … For each point the result is the exact first K distinct labels in (distance, label) order. … A single standalone CPU run on a synthetic 64×32×16 grid (32,768 points, 189,440 directed arcs, 64 labels with ten seeds per label) found exactly equal outputs:  
*Sources:* [arXiv 1607.07818](https://arxiv.org/abs/1607.07818), [doi 10.1109/TVCG.2014.2321563](https://doi.org/10.1109/TVCG.2014.2321563)  
*Where:* [`mathdot/checks/k-nearest-labels`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/k-nearest-labels), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-scent-tracker"></a>
**Scent tracker.** Test for tracking a scent through wind. Scripts only.  
*Related:* [frontier-rendering-labs/research](tools.md#frontier-rendering-labs-research), [gln-balanced-spectral-wind](nature.md#gln-balanced-spectral-wind), [c/skinning](animation.md#c-skinning)  
*Where:* [`mathdot/checks/scent-tracker`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/scent-tracker), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-surface-flow"></a>
**Brief 134: surface vorticity (optional native CPU class).** Swirling flow directly on a closed mesh that keeps energy and total spin, for patterns on spheres and blobs. Processor class.  
*From its notes:* Godot wrapper syntax-compiles; actual ClassDB runtime and renderer demonstrations pending. … Do not treat this as a renderer optimization or a physically complete fluid simulation. … With no anticipated term, enstrophy stayed within 0.1%; with it, enstrophy declined. … Unit sphere analytical streamfunction psi=z with spin=2z: relative nodal L2 errors 0.6534%, 0.1458%, 0.03184%, 0.007411% as mesh subdivides.  
*Related:* [proof-closed-mesh-link-guard](geometry.md#proof-closed-mesh-link-guard)  
*Where:* [`mathdot/checks/surface-flow`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/surface-flow), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (18)

<a id="anthropic-modal-band-commutator"></a>
**Modal band coupling: commutator-cut partition, cheap residual and passive implicit update.** Split vibration modes into weakly coupled groups and check cheaply that the error stays small. 85 % less work in an example.  
*From its notes:* PCG with B preconditioner uses original A, real κ ≤(1+η)/(1−η) when η1; poor η not a theorem of divergence, just no bound. … Full nonlinear/contact system not modeled. … Approx y=v passes relative error 0.1998% at 1% target, yet injects +.0015 energy; exact implicit step decreases energy by .004488. … Weak width16 cut 1884 proxy (85.3% lower), etaCheap .00333, cheap 1% admits3/4 and actual admitted maximum .0002232 (0.0224%); fourth refuses.  
*Sources:* [github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13dc0cf9d977207), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Appendix/DiscreteSeries/GaussianShape.lean#L87-L108)  
*Where:* [`mathdot/research/anthropic-modal-band-commutator`](https://github.com/kasherdata/Mathdot/tree/fa5537e4a3465a8c7579b9fff434c53b425c5458/mathdot/research/anthropic-modal-band-commutator), branch `review/anthropic-modal-band-commutator`, commit fa5537e4a3, 2026-12-30

<a id="c-sparse-portal-route-oracle"></a>
**Sparse portal route oracle (review only).** Exact shortest paths when a few portals change, with a landmark table: 3 to 4 times faster than Dijkstra on big graphs, slower on a real 143-node level.  
*From its notes:* Math: Goldberg & Harrelson, Computing the shortest path: A search meets graph theory; … Delling & Wagner, Landmark-Based Routing in Dynamic Graphs. … Three cheap links Dijkstra 1110/1234 ms vs 255/364 +37/43 ms overlay prep; base landmarks 332/412 ms. … Godot official 143-node demo ordinary A 23ms vs 32ms overlay (500 queries).  
*Sources:* [microsoft.com/en-us/research/wp-content/uploads/2005/01/soda](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf), [i11www.iti.kit.edu/extra/publications/dw-lbrdg-07.pdf](https://i11www.iti.kit.edu/extra/publications/dw-lbrdg-07.pdf)  
*Where:* [`mathdot/checks/sparse-portal-route-oracle`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/sparse-portal-route-oracle), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="discrete-wave-local-replay"></a>
**Exact finite-stencil localized edit replay (research only).** Replay a local edit of a wave grid only where it can have reached. 1.6 to 7 times faster when it applies.  
*From its notes:* Narrow authoring use: repeated local edits of a known initial displacement field in a deterministic authored five-point visual wave grid, when immutable exact baseline history is already cached. … Actual selected proof body read directly. … Fixed gate accepts 16/72; all 16 faster than full replay (1.61–7.37x), 14/16 faster than rectangular local replay (0.655–1.87x compared to that baseline). … Across eligible rows Manhattan updates 0.287% of full, 52.82% of rectangle-union updates.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L10992-L11037), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Unfolding/MomentBounds.lean#L441), [github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/blob/72fead102f663d5c7a407964a13dc0cf9d977207/grh/src/New/Spanning/Unfolding/Moments.lean#L1230)  
*Where:* [`mathdot/research/discrete-wave-local-replay`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/discrete-wave-local-replay), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-affine-local-inertia"></a>
**Affine local mass properties without transforming mesh vertices.** Mass and inertia of a stretched or moved mesh from its local values, without touching vertices. Stays exact far from the origin.  
*From its notes:* Two disjoint seeds, 96 models per each of three conditioning families (576 total); all use three analytically disjoint tetrahedra. … Direct transformed local vertex degree-two barycentric quadrature reference (independent point rule), and exact local covariance formula cross-check max local error 5e-16. … In heldout at1e12 moderate condition 15 all96 local vs28/96 world64 recenter and0/96 world32 (all invalid); mid condition up to1556 all96 local vs16/96 world64 and0 world32.  
*Where:* [`mathdot/research/frontier-affine-local-inertia`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-affine-local-inertia), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-chain-constraint"></a>
**Guarded tridiagonal distance-constraint projection (CPU study).** Solve a rope's lengths in one linear pass per step instead of many sweeps.  
*From its notes:* At nonzero edge length the unit edge u_i yields two Jacobian entries −u_i,+u_i. … The linearized mass-weighted correction is dx=M^-1 J^T λ, where (J M^-1 J^T)λ=−C. … Straight guarded exact-oracle error ≤1e−13, GS max grows over5 units in long chains. … Warmed alternating CPU JS medians for 2160 solves/batch (five measured batches): GS185.31ms, direct-only171.89, guarded219.20; guarded ~18% slower in mixed stress despite lower error.  
*Sources:* [doi 10.1111/cgf.13326](https://doi.org/10.1111/cgf.13326), [matthias-research.github.io/pages/publications/posBasedDyn.p](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf), [diglib.eg.org/server/api/core/bitstreams/9461d931-06f0-4721-](https://diglib.eg.org/server/api/core/bitstreams/9461d931-06f0-4721-8697-cc2d03f2cb74/content), [mmacklin.com/xpbd.pdf](https://mmacklin.com/xpbd.pdf)  
*Related:* [google-contact-chain-schur-queue](#google-contact-chain-schur-queue)  
*Where:* [`mathdot/research/frontier-chain-constraint`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-chain-constraint), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-cubic-swept-sphere"></a>
**Guarded cubic swept-sphere collision (offline).** Sphere moving along a cubic curve: 37 % less work, and no missed hits between samples.  
*From its notes:* Motivated by the squared-distance convexity discussion in the OpenAI ERH manuscript lines7368–7376, but this is independent classical Bézier geometry, not a consequence of the theorem. … This is a boolean geometric collision, not collision time or force. … Actual lane V8 microbenchmark (400 cases ×10, warm then seven alternating) median BigInt baseline→hybrid line-near42→15ms, line-far38→12ms, high-curvature42→54ms, random59→73ms, nearly grazing52→53ms.  
*Sources:* [raw.githubusercontent.com/openai/math/main/preprints/The-ext](https://raw.githubusercontent.com/openai/math/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex)  
*Related:* [frontier-sphere-box-sweep](#frontier-sphere-box-sweep), [sphere-small-chord-entry](math.md#sphere-small-chord-entry)  
*Where:* [`mathdot/research/frontier-cubic-swept-sphere`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-cubic-swept-sphere), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-multistencil-navigation"></a>
**Multi-stencil Eikonal distance field (CPU navigation experiment; HOLD).** Distance fields for path finding with diagonal steps; about half the error of 16-neighbor Dijkstra.  
*From its notes:* Original Cartesian/diagonal fast marching style solver for a unit-cost two-dimensional regular grid. … Compare Dijkstra8 and stronger Dijkstra16 with exact segment visibility against one analytic circular obstacle, Cartesian FMM4, seeded variants and diagonal FMM8. … Root n129 FMM8 relative RMS .864%,1.168%,1.765%,1.723% vs Dijkstra16 1.680%,1.784%,1.685%,1.859%. … FMM8 slower in all even though some one-shot timing reversed.  
*Sources:* [doi 10.1073/pnas.93.4.1591](https://doi.org/10.1073/pnas.93.4.1591)  
*Where:* [`mathdot/research/frontier-multistencil-navigation`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-multistencil-navigation), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-sphere-box-sweep"></a>
**Local sphere versus box swept contact (restricted CPU research).** Exact time at which a moving ball hits a box.  
*From its notes:* This is the special case of a spherical game collider translating along a straight segment relative to a fixed axis-aligned box; not a general CCD solver or game physics change. … Warmed alternating-order CPU JS timings of 105,000 queries per batch (five batches after first): CA24 median122.37ms, full piece 68.55ms, hybrid39.54ms; separate first run medians were slower on same host. … All 160,000: zero decided errors and zero observed input error bound violations.  
*Sources:* [gamedevs.org/uploads/continuous-collision-detection-and-phys](https://www.gamedevs.org/uploads/continuous-collision-detection-and-physics.pdf), [gamma-web.iacs.umd.edu/papers/documents/articles/2009/tang09](https://gamma-web.iacs.umd.edu/papers/documents/articles/2009/tang09.pdf), [continuous-collision-detection.github.io/tight_inclusion/](https://continuous-collision-detection.github.io/tight_inclusion/)  
*Related:* [frontier-cubic-swept-sphere](#frontier-cubic-swept-sphere), [sphere-small-chord-entry](math.md#sphere-small-chord-entry)  
*Where:* [`mathdot/research/frontier-sphere-box-sweep`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-sphere-box-sweep), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="golden-axisymmetric-free-top"></a>
**Exact axisymmetric free rigid-body rotation specialist.** Exact spin of a symmetric free body (coin, spear) in closed form.  
*From its notes:* Cloud-only review research; no PC/native engine changes. … QuasiHamiltonian/Statements: compact Lie groups, positive-definite invariant pairing, group-valued moment maps, fusion/reduction; not a Newtonian rigid-body timestep solver. … Derivation body-to-world R, world angular momentum L fixed, symmetry axis n=R e_k. … Angular velocity in world is a L + (c−a)(L·n)n; n'=a L×n, so L·n is invariant.  
*Sources:* [doi 10.1103/PhysRevE.75.056701](https://doi.org/10.1103/PhysRevE.75.056701), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Geometry/Manifold/QuasiHamiltonian/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Goldman/SymplecticForm/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Goldman/VerlindeAsymptotic/Statements.lean) and 3 more in the notes  
*Where:* [`mathdot/research/golden-axisymmetric-free-top`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/golden-axisymmetric-free-top), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="google-contact-chain-schur-queue"></a>
**Linear-time active-set Schur queue for compliant scalar contact paths.** Solve a stack of contacts in linear time instead of many sweeps. Simple stacks only.  
*From its notes:* Nicolás Honorato-Droguett, Linear-Time Transformations Between Connectivity Maintenance and Points Spreading on Linear and Cyclic Domains, arXiv:2608.22219v1. … L323–348 proves gap/monotonicity transformation by actual inequalities. … Warm32 path mean33.05×row, RMSE .00050695 vs PGS .00108078 (~53.1% less), SOR .0019095; warm64 path mean65.56×row, .00013593 vs PGS .00042331 (~67.9% less). … Warm8 path RMSE .003102 vs PGS .005683 but max .002433 vs .002371; budget overhead ~17%.  
*Sources:* [arXiv 2608.22219](https://arxiv.org/abs/2608.22219), [arXiv 1904.04761](https://arxiv.org/abs/1904.04761), [box2d.org/files/ErinCatto_UnderstandingConstraints_GDC2014.p](https://box2d.org/files/ErinCatto_UnderstandingConstraints_GDC2014.pdf), [box2d.org/posts/2024/02/solver2d/](https://box2d.org/posts/2024/02/solver2d/) and 2 more in the notes  
*Related:* [frontier-chain-constraint](#frontier-chain-constraint)  
*Where:* [`mathdot/research/google-contact-chain-schur-queue`](https://github.com/kasherdata/Mathdot/tree/0a5b720d1d54a484fd96e9a59589c03ef7f1fa58/mathdot/research/google-contact-chain-schur-queue), branch `review/google-contact-chain-schur-queue`, commit 0a5b720d1d, 2026-12-29

<a id="google-math-corpus-inventory-softened-ring-field"></a>
**Softened ring field from the axisymmetric modal Green function.** Exact pull of a ring (portals, puzzles) with constant work.  
*From its notes:* Not engine gravity replacement, not a general fast multipole solver. … Derivatives.lean:119,131 zero-/one-mode complete elliptic integrals. … Independent reference tolerance does not guarantee error at floating precision. … Recommendation: review-only candidate for a named optional authored attraction field; next robust C++ real_t precision, rescaling, near-axis limit, transformed field and timestep stability.  
*Sources:* [arXiv 2301.01179](https://arxiv.org/abs/2301.01179), [github.com/google-deepmind/formal-papers-2023/blob/b88130070](https://github.com/google-deepmind/formal-papers-2023/blob/b88130070ffb844bc77a5c0ce553e87c8954dea7/arxiv/2301.01179/Papers/arxiv_2301_01179/Derivatives.lean#L119)  
*Where:* [`mathdot/research/google-math-corpus-inventory/softened-ring-field`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/google-math-corpus-inventory/softened-ring-field), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="grh-adjoint-cage-mass"></a>
**Direct GRH review: adjoint virtual work and lumped-vs-consistent cage mass.** Move forces and mass between a coarse cage and the fine mesh consistently.  
*From its notes:* Seven new original GRH source modules inspected at #. … Seventh recent dedicated direct-source batch: 49 newly screened modules in these seven passes, not full corpus or Lean replay. … Heldout 6000 solves: Richardson accepts 1407, CG accepts 2312, zero observed error tolerance failures in accepted cases. … Max accepted Richardson relative normalized error 8.08e−4 across eps 1e−3/1e−4/1e−5.  
*Related:* [virtual-cloud-detail-mass-transport](nature.md#virtual-cloud-detail-mass-transport)  
*Where:* [`mathdot/research/grh-adjoint-cage-mass`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/grh-adjoint-cage-mass), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="grh-grid-owner-cell"></a>
**Grh grid owner cell.** Box pairs that share several grid cells are tested only in their first common cell, so none is counted twice. Sparse scenes lose to an ordinary sweep.  
*From its notes:* This supplements the previous seven-module quadric study; not a full corpus read, proof validation, or Lean replay. … The actual arithmetic partition theorem involves admissible finite-place/real-place filling data, not game geometry. … 600 deterministic synthetic scenes, 50–200 boxes each, six deliberately distinct workloads. … Guard rejects grid construction if total cell membership 32N; fallback ordinary sweep, no claim about optimal threshold.  
*Where:* [`mathdot/research/grh-grid-owner-cell`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/grh-grid-owner-cell), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="guarded-segment-distance"></a>
**Guarded segment-pair distance (HOLD).** Distance between two line segments with proven limits; Godot's test for nearly parallel ones is a fixed cutoff.  
*From its notes:* Arithmetic relies on IEEE binary64 round-to-nearest with gradual underflow for basic operations; represented neighbors enclose rounded primitives and sqrt validated separately. … Integers/differences and scale are bounded so no overflow in the narrow domain. … Approximate distance error metrics use floating sqrt only for readability. … Worst near-cross source candidate error ~8 units, rotated near-cross ~24, synthetic scaled case 1.31 million — these fixtures differ greatly in scale.  
*Sources:* [geometrictools.com/Documentation/DistanceLine3Line3.pdf](https://www.geometrictools.com/Documentation/DistanceLine3Line3.pdf), [proceedings.mlr.press/v28/jaggi13.html](https://proceedings.mlr.press/v28/jaggi13.html)  
*Related:* [proof-near-parallel-segment-distance](#proof-near-parallel-segment-distance), [native-segment-distance](#native-segment-distance), [guarded-point-triangle-distance](math.md#guarded-point-triangle-distance)  
*Where:* [`mathdot/research/guarded-segment-distance`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/guarded-segment-distance), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="nedo-incremental-potential"></a>
**Neural Deformable Optimizer Incremental-Potential Witness (nedo-incremental-potential).** Test of a December 2026 paper on cloth that learns its own step sizes: far closer than plain descent in small examples, with a safeguard for sudden stiffness.  
*From its notes:* Standalone, zero-conflict C++17 reference header and verification harness studying the Neural Deformable Optimizer (NeDO) iterative primal framework (arXiv:2612.31513v2, 22 Dec 2026) for implicit-Euler cloth and deformable simulation: … 30), but zero safeguard blows up by 956x when a game script activates a stiff tether, ragdoll clamp, or impact penalty 10,000x stiffer than the carried-over scale $s^{(k-1)}$. … Band 1 (18.2% energy): NeDO = 0.20, PCG = 0.30, GD = 0.14  
*Sources:* [arXiv 2612.31513](https://arxiv.org/abs/2612.31513), [doi 10.1145/3658179](https://doi.org/10.1145/3658179), [doi 10.1145/3731208](https://doi.org/10.1145/3731208), [doi 10.1145/3180491](https://doi.org/10.1145/3180491)  
*Where:* [`mathdot/research/nedo-incremental-potential`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/nedo-incremental-potential), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="openai-stein-pin-chain"></a>
**Frozen bilateral pin-chain direct solve vs positive-metric certificate.** Solve a chain of joints directly instead of by repeated steps. Only if a game really has such chains.  
*From its notes:* OpenAI corpus family325 actual proof-body follow-up, not a proof validation. … The manuscript constructs a strictly feasible positive metric from convergent sum of adjoint/product powers of a stable finite matrix and then obtains a similarity to contraction via positive congruence. … Second examines energy contraction bound versus ordinary residual, with approximate power iteration on T^T T to demonstrate Euclidean amplification (lower witness, not certified spectral norm).  
*Where:* [`mathdot/research/openai-stein-pin-chain`](https://github.com/kasherdata/Mathdot/tree/958c21c0a5f4bfef66f5d2a1c30b37daf2a21ffd/mathdot/research/openai-stein-pin-chain), branch `review/openai-stein-pin-chain`, commit 958c21c0a5, 2026-12-29

<a id="proof-segment-box-predicate"></a>
**Certified division-free closed segment/box boolean predicate — RESEARCH/HOLD.** Does a line segment touch a box, without division and exactly at borders.  
*From its notes:* Native computes clipped per-axis time intervals by division, updates running min/max; this proposal covers boolean result only, null intersection point/normal. … It is not a ray test, swept sphere, support table, broadphase bounds change, or change to native hit-point/normal semantics. … Each rounded cross-product is formed from two rounded differences and product, so relative error ≤gamma3 with binary64 unit roundoff (normal arithmetic nearest-even).  
*Sources:* [doi 10.1080/2151237X.2005.10129188](https://doi.org/10.1080/2151237X.2005.10129188), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Algebra/Order/Field/Basic.lean)  
*Where:* [`mathdot/research/proof-segment-box-predicate`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-segment-box-predicate), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-support-direction-cells"></a>
**Certified cube-face normal-cone lookup for convex support queries — RESEARCH/HOLD.** Farthest point of a convex shape from a direction table; provable for 47 % of queries, the rest falls back.  
*From its notes:* Setup precomputes extremal IDs in 26 directions at lines 1100–1136, then runtime evaluates those seeds and hill-climbs convex adjacency. … Provenance: Alpöge/Claude GRH manifest pins Mathlib #. … 86,400 queries, 40,237 certifiable (46.57%), zero exact or modeled rounded strict-winner failures, center-only wrong in 12,825 queries (14.84%). … Aggregate baseline 1,586,156 dots; hybrid ordinary fallback 968,213 (-39.0%); warm baseline 716,310 vs hybrid warm fallback 457,161 (-36.2%).  
*Sources:* [doi 10.1109/56.2083](https://doi.org/10.1109/56.2083), [doi 10.1080/10867651.1999.10487502](https://doi.org/10.1080/10867651.1999.10487502), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/Convex/Hull.lean)  
*Where:* [`mathdot/research/proof-support-direction-cells`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-support-direction-cells), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Record (4)

<a id="bosun-15-presentation-boundary-review"></a>
**Bosun PR15: presentation reconciliation scope review.** Review of smoothing corrections in online play: a fade that restarts mid-fade jumps, unless it starts from its present value.  
*From its notes:* The network authority portion is not independently audited here; graphics/audio presentation focus only. … On a logical repeated cancellation at 2.5ms into a 5ms fade and committed audio advanced to that time, source-model new fade start corresponds to W(0)=1 vs already reached W(.5)=.5; a gain jump .5, not continuous. … Persistent repeated cancellations 1/2/4ms apart can keep restarting envelope, whereas with no restart original fade retires by 5ms.  
*Sources:* [github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef62](https://github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef621d1e282eb563/mathdot/research/seam-handover-event-projectile-splice/handover_splice.h#L1125-L1244), [github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef62](https://github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef621d1e282eb563/mathdot/research/seam-handover-event-projectile-splice/handover_splice.h#L1247-L1273), [github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef62](https://github.com/saephul/Mathdot/blob/62ecbd6577c028a252e47166ef621d1e282eb563/mathdot/research/seam-handover-event-projectile-splice/handover_splice.h#L875-L908)  
*Where:* [`mathdot/research/bosun-15-presentation-boundary-review`](https://github.com/kasherdata/Mathdot/tree/803458903a796def078741d7cda4e00c57d30285/mathdot/research/bosun-15-presentation-boundary-review), branch `review/bosun-15-presentation-boundary-review`, commit 803458903a, 2026-12-29

<a id="bosun-pr12-14-independent-numerical"></a>
**Independent Bosun #12–14 standalone numerical review.** Two number faults in the proposed online play scheduler, found by rerunning it. Read before using pull requests 12 to 14.  
*From its notes:* Exact published fork heads: #12 #; #13 #; #14 #. … Reproduced on disposable cloud scratch using g++ Debian 14.2.0-19, -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror (#14 also -pedantic). … All output JSON byte-identical to published. … IDs1,2,3; utilities 1, 1+0.75e-12, 1+1.5e-12) returned comparator(a,b)=1, comparator(b,c)=1, comparator(c,a)=1.  
*Where:* [`mathdot/research/bosun-pr12-14-independent-numerical`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/bosun-pr12-14-independent-numerical), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="google-math-corpus-inventory-two-row-contact-projection"></a>
**Two-row frozen linear contact projection (research only).** Solving two contacts at once equals the known Box2D block solver.  
*From its notes:* Held-out: 8,000 admissions maximum relative correction error 1.73e-14 against independent position-space reference; no observed positive Fejér inequality excess. … 8,000 refusals, including 2,000 intentionally contradictory rows and 6,000 duplicate/near-dependent rows. … Warm PGS 8 sweeps: acute 1955/2000 pass, obtuse 1381/2000, orthogonal 2000/2000, mixed 1754/2000 at normalized error and violation 1e-5. … Warm PGS 32: acute 1992, obtuse 1717, orthogonal 2000, mixed 1882.  
*Sources:* [github.com/erincatto/box2d/blob/v2.4.1/src/dynamics/b2_conta](https://github.com/erincatto/box2d/blob/v2.4.1/src/dynamics/b2_contact_solver.cpp#L223-L245)  
*Where:* [`mathdot/research/google-math-corpus-inventory/two-row-contact-projection`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/google-math-corpus-inventory/two-row-contact-projection), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="near-parallel-cylinder-counterexample"></a>
**Independent review: nearest-axis is not nearest finite cylinder.** Shows that a repair for nearly parallel capsules is wrong for cylinders: nearest axes aren't nearest cylinders.  
*From its notes:* The candidate's local and rounded axis-distance improvement is valuable for capsule/capsule, but is not valid for every caller of the general helper. … A separately scoped capsule/capsule candidate is possible, with old public helper and capsule/cylinder call unchanged. … Unlike a capsule, a finite cylinder has flat ends. … No PC/GPU/main. controls.cpp adds 100,000 seeded near-aligned represented segment pairs, including 10% nominal parallel, no false claims of certification.  
*Related:* [strict-capsule-rescue-independent](#strict-capsule-rescue-independent)  
*Where:* [`mathdot/research/near-parallel-cylinder-counterexample`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/near-parallel-cylinder-counterexample), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Failed (1)

<a id="ruled-sweep-prism-broadphase"></a>
**Ruled moving-segment prism broad phase — negative vs corner hull.** First test for moving segments by covering prisms: loses to the simple hull of corners.  
*From its notes:* Specialized infinite cylinder covers and finite ruled-set approximations under compactness and differential assumptions, including a regular tetrahedron area-bound counterexample. … Area savings do not imply faster collision rejection, nor do their hypotheses transfer to moving finite segments. … Engineering model: a finite segment with endpoints moving linearly over one step traces a bilinear ruled patch, exact P(u,t)=(1-u)(1-t)p00+u(1-t)p10+(1-u)t p01+ut p11, 0=u,t=1.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/100.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/RuledCovering.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/TriangularCovering.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/PlanarL1.lean) and 3 more in the notes  
*Where:* [`mathdot/research/ruled-sweep-prism-broadphase`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ruled-sweep-prism-broadphase), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

## Only for Godot

### Built (2)

<a id="capsule-capsule-missed-contact"></a>
**Caller-only missed capsule/capsule contact rescue — review only.** Two nearly parallel long capsules can touch without a contact. A narrow rescue for this one caller; the global fix was unsafe.  
*From its notes:* This replaces the unsafe global candidate, NOT the public helper. … Global source branch review/native-near-parallel-segment-guard MUST HOLD; do not merge it. … Reject nonfinite/negative effective radii, invalid sum; if old center distance=radius_sum, preserve both old points exactly and existing collision behavior, including tangency. … Require double local residual + conservative heuristic error guard (1.5e-14 sum absolute input coordinates) strictly radius sum by 1e-6 relative.  
*Related:* [strict-capsule-rescue-independent](#strict-capsule-rescue-independent)  
*Where:* [`mathdot/research/capsule-capsule-missed-contact`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/capsule-capsule-missed-contact), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="dynamic-mesh-face-cache-invalidation"></a>
**Dynamic mesh face-cache invalidation (actual native geometry and fresh collision).** Changed meshes kept their old collision triangles. Fixed in batch 3.  
*From its notes:* Actual headless official Godot 4.8.stable.official.6b1d9928d native Mesh, fresh ConcavePolygonShape3D, static physics bodies and ray queries. … No game assets, PC, engine changes, or GPU rendering. … The freshly generated shapes and native face queries agree with the erroneous old geometry in all failing cases. … This is a collision/render-geometry consistency failure, not a demonstrated rendered screenshot artifact.  
*Where:* [`mathdot/research/dynamic-mesh-face-cache-invalidation`](https://github.com/kasherdata/Mathdot/tree/4c6836ab5c8d49de6583863daddc70003ddc18f9/mathdot/research/dynamic-mesh-face-cache-invalidation), branch `review/dynamic-mesh-face-cache-invalidation`, commit 4c6836ab5c, 2026-12-29

### On a branch (1)

<a id="native-segment-distance"></a>
**Native opt-in scalar segment distance (UNBUILT / HOLD).** Segment distance with proven limits as a class. Written, not built.  
*From its notes:* Separate draft built against exact main #, where audited cubic arc helper exists. … No Geometry3D/physics/collision defaults changed. … Convex tangent lower bound plus optional two support-axis lower bounds; failure of optional support gives zero contribution. … World-unit interval rounded outward; midpoint radius rounded up compared to downward absolute+relative times lower; refuses invalid/overflow or too wide.  
*Related:* [native-cubic-arc-length](math.md#native-cubic-arc-length), [guarded-point-triangle-distance](math.md#guarded-point-triangle-distance), [native-barycentric](math.md#native-barycentric)  
*Where:* [`mathdot/research/native-segment-distance`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-segment-distance), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (18)

<a id="capped-bvh-layer-summary"></a>
**Exact capped-prefix layer summaries (research only, HOLD native).** Skip branches of the collision tree when their first results can't matter for the asked layer.  
*From its notes:* godot_broad_phase_3d_bvh.cpp:81–86: segment/AABB queries pass the all-tree mask and null tester. … godot_space_3d.cpp:43–59,210–221: geometric shape results then layer/type filter; godot_space_3d.h:100 fixed cap 2048. … bvh_cull.inc:181–201,326–415: binary stack traversal, fully-contained subtree avoids item geometry tests, lazy cap at leaves and truncation on translation. … This source describes the non-contained leaf loop as a profiling hotspot.  
*Sources:* [doi 10.1145/362686.362692](https://doi.org/10.1145/362686.362692), [cs.cmu.edu/~15721-f24/papers/R-tree.pdf](https://www.cs.cmu.edu/~15721-f24/papers/R-tree.pdf)  
*Where:* [`mathdot/research/capped-bvh-layer-summary`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/capped-bvh-layer-summary), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-cap-source-receipt-v3"></a>
**Convex cap missing-only recovery: source review v3 (HOLD).** Safest plan for the lost convex contacts: let the hull builder report which faces it cut off.  
*From its notes:* This supersedes only the implementation sketch of source review v2. … Capsule and sphere corrections on current main are unrelated and not duplicated. … The current GodotConvexPolygonShape3D::_setup (shape.cpp:1081–1137) likewise logs an error and continues. … Recommended future change: optional output receipt on the existing hull builder, initialized false; collect completeness without changing existing outcomes or warnings.  
*Related:* [convex-contact-face-cap-fallback](#convex-contact-face-cap-fallback)  
*Where:* [`mathdot/research/convex-cap-source-receipt-v3`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-cap-source-receipt-v3), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-contact-face-cap-diagnosis"></a>
**Verified large convex planar face contact loss (native diagnosis; separate from incidence optimization).** Godot Physics keeps only 16 points of a big flat face, so 760 overlapping cases gave no contact. Jolt isn't affected.  
*From its notes:* Native cloud executable: official Godot4.8.stable, commit6b1d9928daae3867beddb1110a99468b4b09cf34. … godot_shape_3d.cpp, #: first strict max vertex; face loop checks matching normal and vertex membership, then copies only the first MIN(p_max,face_size) ordered vertices (937–943). … Native shape data stores hull vertices (1081–1085,1139–1149). … They motivated this diagnosis; this controlled upright construction does not prove all three tall/oriented failures have the same mechanism.  
*Related:* [godotphysics-soft-contact-index-audit](#godotphysics-soft-contact-index-audit)  
*Where:* [`mathdot/research/convex-contact-face-cap-diagnosis`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-contact-face-cap-diagnosis), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-contact-face-cap-fallback"></a>
**Bounded missing-contact-only full-face recovery (mathematical witness, no engine patch).** Recover only those lost contacts by clipping the full face.  
*From its notes:* This is a separate candidate following the confirmed native diagnosis, which observed 760 empty native contact sets despite true overlap, all predicted by the two actually truncated first-16 face polygons. … Additional B projection plane residual tolerance and positive clearance margin32×EPS32×max(scale,world translation) intentionally refuse near boundaries, shallow/large-coordinate uncertainty. … Starting with m, n clipping halfspaces ⇒ intermediate size≤m+n (512 at cap).  
*Sources:* [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html)  
*Related:* [convex-cap-source-receipt-v3](#convex-cap-source-receipt-v3)  
*Where:* [`mathdot/research/convex-contact-face-cap-fallback`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-contact-face-cap-fallback), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-contact-face-cap-world-guard"></a>
**Missing-only convex face recovery: tightened actual source-world guard (review only).** Stricter test for the recovery after a counterexample.  
*From its notes:* Revision of 033f212 bounded full-face candidate following independent challenge review/convex-face-cap-independent-world. … This is a source-review witness, not a general physics correction. … Real 256-ring native overlap at world (10000,10000,0), old empty contacts, collider top first3 after actual native Transform3D all y=10001 and z=.1. … Positive source depth on actual rounded world plane is required; conservative min depth=max(1e−4×face size scale,64×EPS32×world scale).  
*Related:* [convex-face-cap-independent-world](#convex-face-cap-independent-world)  
*Where:* [`mathdot/research/convex-contact-face-cap-world-guard`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-contact-face-cap-world-guard), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-face-cap-v2-independent-structure"></a>
**Independent v2 convex cap world guard: structured rigid admission, native world pair verification.** Second check: all found cases recovered, still held back.  
*From its notes:* Exact revised candidate review/convex-contact-face-cap-world-guard # reviewed. … Current approximate-rigid predicate is internally consistent if intentionally admitting near-rigid error neighborhood, but contradicts stated strict no-nonuniform/no-shear scope, especially actual x.z!=0. … This tolerance permits ordinary component rounding of exact unit sin/cos: relative error≤u for normal rounded components, each square perturbation≤(2u+u²) component², sum≤2u+u².  
*Where:* [`mathdot/research/convex-face-cap-v2-independent-structure`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-face-cap-v2-independent-structure), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="convex-segment-near-plane"></a>
**Native convex halfspace segment near-parallel errors — helper only, no production patch.** A ray nearly parallel to a face of a convex shape can miss it, because of a fixed threshold.  
*From its notes:* Actual public Geometry3D.segment_intersects_convex native regression on ordinary ten-unit rays, distinct from earlier finite-cylinder direct/physics intersection. … F32×F32 original coordinate products exact in binary64). … Using full interval for returned exact point, widened nominal slab position cast F32 once only if every coordinate's maximum absolute error relative to interval endpoints ≤2e−6max(1,max/plane d/); no exact surface equality/bit parity claim.  
*Where:* [`mathdot/research/convex-segment-near-plane`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-segment-near-plane), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="cylinder-near-axis-segment"></a>
**Actual near-axis finite-cylinder ray intersection errors — research only.** Rays along a cylinder's axis can miss it in Godot Physics.  
*From its notes:* Native baseline issue reproduced on ordinary 10-unit and long 4,000-unit rays against radius1 height2 cylinder, and actual capsule ray caller. … A narrow widened finite-cylinder calculation can fix a clearly scoped wrong-assumption branch while preserving ordinary and exact-axis paths. … Compute constant dist=axis_dir·p_from; reject dist=radius or w²=radius²−dist²CMP_EPSILON (deliberate near-tangent/numerical cutoff); use 2D rectangle clip in side_dir×axial plane.  
*Where:* [`mathdot/research/cylinder-near-axis-segment`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/cylinder-near-axis-segment), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="local-closest-volume-source-qa"></a>
**Local cylinder cap and box closest-volume arithmetic — source-only QA.** Godot Physics: closest points on very small cylinders skip the edge limit below 3 mm. Read from code.  
*From its notes:* Two separate mathematical local closest-volume observations. … Actual old native Mathdot edf98d6e8 binding probe confirms GodotPhysicsDirectSpaceState3D has no GDScript-visible get_closest_point_to_object_volume method, so the actual implementation is not exercised by this fixture. … For valid local radius1mm height4mm, p=(.002,.01,0), source-like old cap result (.002,.00200000033,0) outside disk; exact closest (.001,.002,0). … Need actual C++/native test before release.  
*Where:* [`mathdot/research/local-closest-volume-source-qa`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/local-closest-volume-source-qa), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="ordered-contact-incidence-independent"></a>
**Independent ordered convex contact incidence review.** Second check of a reordering in contact tests: same results on valid meshes, but it needs a safety flag.  
*From its notes:* Candidate # (review/proof-ordered-contact-incidence), simple edge-incidence-before-normalization optimization. … Result-only equivalence verified on valid immutable meshes; … Mixed total source139.1–152.5ms vs runtime verified guard61.1–61.5ms (~2.28–2.48×), plain reorder50.0–54.3ms, query guard53.4–54.2ms. … Face-only 24,576 exact face queries zero edge normalizations in either, source3.25–5.08ms vs verified3.30–5.00ms (noise, no benefit).  
*Where:* [`mathdot/research/ordered-contact-incidence-independent`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ordered-contact-incidence-independent), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-contact-effective-mass"></a>
**Cached contact effective-mass quadratic with conservative roundoff guard — RESEARCH/HOLD.** Godot Physics friction: reuse part of the math between steps; roundoff needs a guard.  
*From its notes:* Only accumulator friction denominator considered; no change to normal solve, friction clamp, tangent selection, solver iterations, physics settings or softbody paths. … Provenance: Catto, Sequential Impulses GDC 2006, friction impulse slide gives the same effective-mass expression. … A first-pass lazy setup may help but a single-use contact loses; refused queries pay extra guard+cache evaluation. … Near-parallel gate should avoid enabling on known poorly conditioned families.  
*Sources:* [box2d.org/files/ErinCatto_SequentialImpulses_GDC2006.pdf#pag](https://box2d.org/files/ErinCatto_SequentialImpulses_GDC2006.pdf#page=25), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/LinearAlgebra/Matrix/PosDef.lean)  
*Related:* [proof-friction-effective-mass](#proof-friction-effective-mass)  
*Where:* [`mathdot/research/proof-contact-effective-mass`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-contact-effective-mass), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-friction-effective-mass"></a>
**Friction effective mass: scalar triple product and guarded quadratic cache (HOLD).** The same friction math as above, written as a triple product.  
*From its notes:* Soft version one rigid rotational term + soft node inverse mass. … F64 unguarded near-null still fails max .00996 because cached polynomial cancellation. … But long alternating warmed setup-included benchmark (actual active denominator eval count K, min/median/max) guarded F64 at ordinary K16 source14.93ms vs guarded93.97ms (6.3× slower), K32 source17.86 vs70.04 (3.9× slower). … Still typically loses: K16 ordinary source14.40→shared16.77ms, static13.02→15.80, soft7.41→13.91;  
*Sources:* [box2d.org/files/ErinCatto_UnderstandingConstraints_GDC2014.p](https://box2d.org/files/ErinCatto_UnderstandingConstraints_GDC2014.pdf#page=17), [box2d.org/files/ErinCatto_IterativeDynamicsSlides_GDC2005.pd](https://box2d.org/files/ErinCatto_IterativeDynamicsSlides_GDC2005.pdf#page=5)  
*Related:* [proof-contact-effective-mass](#proof-contact-effective-mass)  
*Where:* [`mathdot/research/proof-friction-effective-mass`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-friction-effective-mass), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-hinge-angle-limit"></a>
**Hinge angle-limit classification by certified oriented determinants — RESEARCH/HOLD.** Hinge limits decided exactly at the border instead of by a fast angle estimate.  
*From its notes:* It uses linear self-normalized approximation, not libm atan2. … This research targets ONLY the hinge limit decision and correction, not other users of atan2fast or a replacement of motor/constraint solver. … Legacy max observed error .071114661 rad (~4.075°), all within .073. … Direct rounded F32 atan2 differs from exact threshold classification in359 near-rounding cases (a true angle near lower/upper may round to exact threshold; native inclusive branch activates).  
*Sources:* [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/SpecialFunctions/Trigonometric/ArctanDeriv.lean#L69-L87), [raw.githubusercontent.com/leanprover-community/mathlib4/56a0](https://raw.githubusercontent.com/leanprover-community/mathlib4/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/SpecialFunctions/Trigonometric/Series.lean#L91-L105)  
*Where:* [`mathdot/research/proof-hinge-angle-limit`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-hinge-angle-limit), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-near-parallel-segment-distance"></a>
**Near-parallel segment closest points — research only.** Godot misses crossings of nearly parallel long segments by its fixed cutoff; a better solution for them.  
*From its notes:* Current code sets s=0 for det=1e-10ac, even if nonparallel. … A=(0,0,0)-(1,0,0), B=(0,-4e-6,0)-(1,4e-6,0) intersect at the middle but the approximation starts at the endpoint and gives ~4e-6 separation. … Each native output family lists (legacy, Gram-only, hybrid) four columns: worst local distance error, F32 output-point distance error, F64 output-point distance error, exact intersections missed by local 1e-4. … F32 output error reaches .2864 in full corpus.  
*Sources:* [github.com/openai/math/blob/main/preprints/Infinitely-many-c](https://github.com/openai/math/blob/main/preprints/Infinitely-many-closed-geodesic-images-on-every-Riemannian-sphere-September-24-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Zero-Plane-Rigidi](https://github.com/openai/math/blob/main/preprints/Zero-Plane-Rigidity-for-Einstein-Four-Manifolds-October-4-2026/einstein-boundary.pdf), [github.com/openai/math/blob/main/preprints/The-Solomon-Yau-l](https://github.com/openai/math/blob/main/preprints/The-Solomon-Yau-least-volume-theorem-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/A-finite-time-sin](https://github.com/openai/math/blob/main/preprints/A-finite-time-singularity-of-Calabi-flow-on-projective-space-September-24-2026/paper.pdf) and 2 more in the notes  
*Related:* [guarded-segment-distance](#guarded-segment-distance)  
*Where:* [`mathdot/research/proof-near-parallel-segment-distance`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-near-parallel-segment-distance), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-ordered-contact-incidence"></a>
**Ordered incidence filter for convex contact feature lookup (research only).** Find the face for a contact by checking corner membership first. Same result; little proven gain.  
*From its notes:* Face threshold .9998 and edge threshold sqrt(1−.99999998²) (lines55–62). … Existing get_support 839–892 has a different extreme-vertex/hill-walk optimization, and is untouched; its tie semantics differ. _setup1081–1137 constructs a hull and existing neighbor lists for that other lookup; set_data1139 rebuilds. … Final run: simple edge incidence-first improved source median every generated topology, roughly1.3–3.3× mixed and1.2–3.9× uniform; … 6-vertex bipyramid mixed1.201→.634→.838 ms.  
*Sources:* [doi 10.1145/282918.282923](https://doi.org/10.1145/282918.282923), [wias-berlin.de/people/si/course/files/GuibasStolfi85-QuadEdg](https://www.wias-berlin.de/people/si/course/files/GuibasStolfi85-QuadEdge.pdf#page=23)  
*Where:* [`mathdot/research/proof-ordered-contact-incidence`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-ordered-contact-incidence), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="strict-capsule-rescue-independent"></a>
**Independent strict capsule/capsule missed-contact review.** Second check: capsules that nearly run parallel can miss contacts in Godot Physics; the narrow repair holds in 11,615 cases.  
*From its notes:* HOLD until matched native Godot solver/manifold test. … This is independent adversarial testing of source e27aa93a, reviewed on branch head #. … Prior globally scoped change 0ce6f132 was rejected after an exact finite-cylinder counterexample (review/near-parallel-cylinder-counterexample 06f54de1). … GCC14.2 c++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off test.cpp -o f32 && ./f32, similarly -DREAL64.  
*Related:* [capsule-capsule-missed-contact](#capsule-capsule-missed-contact), [near-parallel-cylinder-counterexample](#near-parallel-cylinder-counterexample)  
*Where:* [`mathdot/research/strict-capsule-rescue-independent`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/strict-capsule-rescue-independent), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="triangle-shared-edge-missing-only"></a>
**Shared-edge triangle ray crack: actual native concave ray, bounded missing-only exact dyadic QA.** Rays that hit exactly the shared edge of two triangles pass through in Godot Physics; a second exact test finds them.  
*From its notes:* Actual public ray/segment triangle helpers and GodotPhysics3D concave collider raycast both miss exact shared-edge intersections on ordinary-scale well-conditioned geometry. … Independent bounded dyadic exact edge predicate repairs a restricted missing-only pair witness, not a blanket watertight engine/BVH change. … This is NOT a current matched Mathdot native build. … No fallback for old hit, range error, parallel/degenerate/nonfinite or unsupported difference/exponent grid.  
*Sources:* [jcgt.org/published/0002/01/05/](https://jcgt.org/published/0002/01/05/)  
*Related:* [ray-triangle-integer-reference](math.md#ray-triangle-integer-reference)  
*Where:* [`mathdot/research/triangle-shared-edge-missing-only`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/triangle-shared-edge-missing-only), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="unbounded-ray-box-precision"></a>
**Unbounded ray-box precision and narrow public old-miss rescue.** Ray and box test misses for very long or short directions; an exact second test.  
*From its notes:* HOLD generic/default/internal BVH replacement. … Actual public ray helper has a direction-scaling regression; standalone narrow compatibility rescue is a candidate for public binding/explicit new opt-in only. … Current exact ratio arithmetic is slower than ordinary FP64, useful as diagnostic and strict rare rescue. … Timing fair boolean-only direct FP64 81ms vs reciprocal107ms vs filtered exact251ms for 2.4 million cases in heldout; full exact299ms, ordinary FP32 legacy63ms.  
*Sources:* [perso.univ-lyon1.fr/jean-claude.iehl/Public/educ/M1IMAGE/wil](https://perso.univ-lyon1.fr/jean-claude.iehl/Public/educ/M1IMAGE/williams_box.pdf), [people.eecs.berkeley.edu/~jrs/papers/robust-predicates.pdf](https://people.eecs.berkeley.edu/~jrs/papers/robust-predicates.pdf)  
*Related:* [flt-vector-angle-widen](math.md#flt-vector-angle-widen)  
*Where:* [`mathdot/research/unbounded-ray-box-precision`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/unbounded-ray-box-precision), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Idea (1)

<a id="godotphysics-soft-contact-index-audit"></a>
**GodotPhysics3D rigid/soft contact node indexing — low-priority source-only HOLD.** Slow search for contact nodes in Godot Physics soft bodies. Not measured; Jolt isn't affected.  
*From its notes:* Not Jolt; not ordinary rigid-body game performance. … Jolt uses its existing PhysicsSystem update (space L187–216), not the proposed legacy contact path. … For N unique newly encountered nodes, starting empty, the exact source scan counts N(N−1)/2 failed index equality tests. … Unknown allocation failure, callback concurrency or reentrancy, invalid node and unsupported body modes must retain ordinary behavior.  
*Related:* [convex-contact-face-cap-diagnosis](#convex-contact-face-cap-diagnosis)  
*Where:* [`mathdot/research/godotphysics-soft-contact-index-audit`](https://github.com/kasherdata/Mathdot/tree/f55096b3bc30588cf80e7b97ac279d349465c53b/mathdot/research/godotphysics-soft-contact-index-audit), branch `review/godotphysics-soft-contact-index-audit`, commit f55096b3bc, 2026-12-31

### Failed (1)

<a id="convex-face-cap-independent-world"></a>
**Independent face-cap recovery challenge — source-world plane degeneration.** Counterexample: far from the origin the face's plane becomes zero.  
*From its notes:* Its narrow planar local model remains useful, but the transformed-world guard explicitly proposed there is mandatory. … This study supplies an actual native-backed counterexample to broadening the witness without it. … Check every write, max scratch capacity m+n=512, work including validation/reselection bounded, local heap arrays, all candidate output validated before calling any callback; no partially emitted fallback on error/budget/uncertain.  
*Related:* [convex-contact-face-cap-world-guard](#convex-contact-face-cap-world-guard)  
*Where:* [`mathdot/research/convex-face-cap-independent-world`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/convex-face-cap-independent-world), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31
