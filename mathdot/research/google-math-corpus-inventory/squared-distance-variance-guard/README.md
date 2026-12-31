# Conservative squared-distance texture filter for optional broad rejection

Offline research; not a replacement for the engine's signed-distance contact solver, no PC/GPU changes.

## Source screen and provenance
Pinned [Google PaperLib](https://github.com/google-deepmind/formal-papers/tree/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib):
- [Geometry/Metric/HadamardBarycenter.lean:356](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Geometry/Metric/HadamardBarycenter.lean#L356) Sturm variance inequality for quadratic Fréchet barycenters in CAT(0) spaces. **Do not use the general one-sided inequality to infer the lower bound below:** only Euclidean exact variance equality (elementary expansion) used here.
- Geometry/Euclidean/Barycentric.lean:172 affine combination in affine span; tetrahedral positive barycentric weights used in direct independent algebra.
- [Geometry/Euclidean/FedererReach.lean:511](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Geometry/Euclidean/FedererReach.lean#L511) squared-distance derivative needs unique nearest point and closed nonempty set; our unsigned bound needs NO differentiability or unique closest point. Defer arbitrary normal projection/offset.
- NumericalAnalysis/IntervalArithmetic/RealInterval.lean:563 real interval multiplication; exact intervals inspire downward rounding requirement, but binary64/GPU not certified by that theorem.
- NumericalAnalysis/FiniteVolume/BarycentricBox.lean:45–75 dual-box flux module screened, no direct transfer to this distance bound; defer finite-volume mesh integration.
- Actual [Mathdot particles.glsl:595–630](https://github.com/kasherdata/Mathdot/blob/8b88d100257050990229398a8fc4af1172580d15/servers/rendering/renderer_rd/shaders/particles.glsl#L595) uses linearly sampled **signed** SDF and gradient finite differences for penetration response. This is NOT the measured baseline or same texture semantics. If ever integrated, squared unsigned field is an optional separate early-clear certificate in metric-correct local coordinates, not a replacement for sign, contact depth, normal, outside-grid handling or swept collision.

## Algebra
For arbitrary nonempty closed obstacle set S in Euclidean space and cell corners v_i, let d_i=inf_{p∈S}||v_i-p||≥0. At query x=∑w_i v_i (w_i≥0, sum1), V=∑w_i||v_i−x||². For every p∈S:
∑w_i d_i² ≤ ∑w_i||v_i−p||² = ||x−p||²+V.
Taking inf gives **d(x,S)² ≥ max(0,∑w_i d_i²−V)**. Also any provable lower bound q_i≤d_i² can replace d_i², using nonnegative interpolation weights. For an axis-aligned rectangular grid and trilinear fractions t, V=∑_k h_k² t_k(1−t_k). Thus a single exact trilinear filtered read of the squared unsigned field and variance correction suffices: declare a point/sphere of radius r *clear only if* lower squared distance >r². No square root needed for rejection. If not clear, return inconclusive to existing authorized exact/contact procedure; never infer collision from failed lower bound. Not for swept movement between time samples.

Baseline ordinary 1-Lipschitz lower bounds: max_i(d_i−||x−v_i||), nearest single corner, or trilinear d minus sqrt(V) (Jensen). Squared bound with same exact d_i and weights never worse than the latter for nonnegative distances. On rectangular corners, V independent of any convex representation of x (||v_i||² affine on corners), so maximize convex combination of d_i² among compatible tetrahedra. Tested 4 body-diagonal Freudenthal choices, hybrid max including trilinear, and all nondegenerate tetrahedra as expensive finite oracle (feasibility epsilon numerical). Combination with corner Lipschitz bound stronger but costs corner reads/square roots. These are classical geometric identities with a small original application to guarded texture-field rejection. Not a new geometry theorem.

## Witness
`node experiment.js > results.json`. 12,600 seeded analytic shape/query cells (1,800 each point, plane halfspace, sphere, solid AABB, capsule, union, sheet), anisotropic cell side lengths, 5 sphere radii per query (incl deliberately tight lower/equal/upper true-distance thresholds), including 5,891 genuinely near-boundary positive-distance queries (<0.2 units). 29,017 actually clear tests, 10,474 near-clear. 6,000 separate integer exactness tests (BigInt, point and AABB, rational weights), zero squared-bound violations and all 3,000 point equality cases exact. Binary64 experiment uses 1e−11 squared margin, not certified real hardware outward rounding.

| method | clear recall among truly clear | near-clear recall | false clear decisions |
|---|---:|---:|---:|
| raw trilinear unsigned distance (unsafe) |99.72%|99.68%|24774|
| weighted Lipschitz minus sqrt(V) |42.07%|1.43%|0|
| weighted exact vertex radii |42.65%|2.75%|0|
| nearest single corner |45.95%|11.57%|0|
| all 8 corner Lipschitz |52.20%|27.25%|0|
| squared trilinear variance |55.93%|14.39%|0|
| squared + 4 tetra max |56.41%|15.61%|0|
| all tetra oracle |56.42%|15.65%|0|
| squared hybrid + corner max |62.39%|31.98%|0|
| squared floor quantization (1/65536 units²) |54.41%|10.29%|0|
| nearest-float32 squared storage, no margin (unsafe) |55.93%|14.39%|1459|

Raw overshoots true distance in 11,397/12,600 sampled cells (not a statement about native signed texture). Round-to-nearest float32 storage alone gives 1,450 sampled lower-bound breaches even with otherwise binary64 algebra. Downward-floor witness only for exact analytic samples under test; actual bake would need certified per-vertex lower bounds including geometry approximation/quantization and conservative GPU interpolation/multiplication error (e.g. hardware filter weights and cell fraction precision). Nonuniform object transforms must include metric or conservative scale bounds, no arbitrary SDF/texture filtering assumption.

The simple squared method increases true-clear recall from 42.07% to55.93% vs same filtered Lipschitz baseline, but near contact all-corner Lipschitz significantly stronger than squared alone; 4 tetra adds only .48 percentage points aggregate, exact tetra oracle little additional. Point source exact in ideal arithmetic; planar/tangential directions overconservative; near-clear recall may be very poor. Unconditional extra eight reads not justified; all actual contact fallback remains essential.

**Review only** numerical prospect: one filtered squared field + 3 variance terms and comparison, potential cheap broadphase certificate for prevalidated unsigned distance textures. Extra texture storage, bake quality, precision, actual scene clear frequencies, GPU timing, current shader interactions and exact fallback not measured. Never enable by default or use unverified hardware filtering as a guaranteed collision result. No speed claim.
