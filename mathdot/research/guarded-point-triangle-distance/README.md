# Guarded point–triangle distance: interval and edge-tube research

Research-only proposal following [Bosun's point-triangle witness](https://github.com/kasherdata/Mathdot/blob/7df6d469a98356061a34e3b6bce1555cc23f42b9/mathdot/research/bosun-mathlab/point_triangle_distance_witness.mjs). That witness showed scalar cross projection improved distance but did not supply a certified feature predicate. Here we return explicit conservative distance enclosures and **UNCERTAIN** rather than guessing a feature. Independent original synthetic test; no native integration or engine changes.

## Mathematical construction

Let A,B,C be finite binary64 vertices as represented, P the query. Locally subtract A with directed interval rounding, then normalize by a power of two. If the difference interval overflows, first multiply all original coordinates by 1/4 with outward rounding and retry; include this factor in the integer scale exponent. Refuse invalid/nonfinite input. Each elementary interval primitive widens rounded endpoints using the next adjacent binary64 in the proper direction; square uses zero lower bound for intervals spanning zero. Exact represented zeros and identical singleton differences are handled explicitly. Use IEEE binary64 nearest-rounding, gradual underflow, no flush-to-zero or reassociation/fast-math. The actual mathematical inputs are the exact represented dyadics, never inferred intended storage values.

For u=B-A, v=C-A, q=P-A, n=u×v and D=|n|², when D's lower bound is positive, the exact plane distance squared is (q·n)²/D. The three barycentric sign numerators can be computed without reconstructing the projected point:
- s=(q×v)·n
- t=(u×q)·n
- r=((B-P)×(C-P))·n.

They sum to D in exact arithmetic. If all three interval lower bounds are strictly positive, the orthogonal projection lies strictly inside the triangle: feature FACE and plane distance. If any upper bound is strictly negative, the projection lies outside: feature BOUNDARY and minimum of the three segment distances. BOUNDARY does not identify a specific edge/vertex. If n is identically interval zero in every component, the triangle is proven degenerate and the minimum of edge distances is correct (all degenerate triangular hulls are points or segments). Otherwise feature UNCERTAIN. For ambiguous classification, plane distance lower bound (or zero if D not proven positive) and min-edge distance upper bound conservatively enclose triangle distance. An axis-aligned triangle bounding-box distance supplies another lower bound.

### Tight segment enclosure and edge-tube improvement

For a segment A–B and e=B-A, q=P-A, L=e·e, U=q·e, if L>0 the exact segment distance squared is
```
d² = (|q×e|² + max(0, -U, U-L)²) / L.
```
Derivation: decompose q into perpendicular and along-line components; clamping the line projection to a segment gives the second term. If projection is certified before A or after B use its endpoint distance directly; if L may be zero, enclose the point-to-segment residual using the full parameter interval [0,1]. All edges upper-bound triangle distance; if the closest projection is outside or the triangle degenerate the min-edge interval is exact-set enclosing.

For each proven nonzero edge line ℓ, the triangle is contained in a tube around ℓ of radius R=distance(C,ℓ), since the distance to an affine line is convex and zero at the other two vertices. The reverse triangle inequality gives
```
distance(P,triangle) >= max(0,distance(P,ℓ) - R).
```
Use outward-rounded lower distance(P,ℓ) minus upper R and square the clamped lower bound. Max over all usable edge lines, the bounding-box bound, and plane bound. This is especially useful for almost-collinear ambiguous triangles where plane alone is excessively weak. An enclosure can be narrow while the feature remains unknown; never elevate feature confidence because the numerical distance is narrow.

## Test and exact oracle

`node fixture.mjs > results-new.json` (no dependencies). Exact oracle decodes each finite float's bit pattern to a signed integer significand and binary exponent, lifts all coordinates onto a common integer scale, and minimizes squared distance using exact BigInt rational comparisons of the feasible interior stationary point and all clamped edges. Enclosure inclusion checks compare the exact squared rational to the exact dyadic interval endpoints, using shifts and integer multiplication, never rounding the oracle to a double. The Gram baseline runs in normalized float64 with ordinary Gram determinant and scalar projected residual. Its approximate error metric converts the rational to a high-precision floating estimate only for summary, not the interval inclusion proof.

The locked 12-mode corpus includes random triangles/points, thin and near-collinear surfaces, coincident points, exact boundary projections, far queries, and translation/scaling stress. 1,800 generated cases, 19 nonfinite skipped; 1,781 finite cases evaluated under all six vertex permutations. Exponents generated from -1080 to 1019 then bounded to representable factors; 80 cases show intended coordinates changed by world translation/scaling and reverse conversion. The oracle tests actual represented finite input, not the pre-rounding geometry. Seven additional extreme cases explicitly test ±DBL_MAX, smallest subnormal, widely disparate magnitudes, exact zero and overflow-prone local differences; Infinity rejected. A no-tube control holds every other operation fixed. No hardware/engine execution.

## Results

| Metric | With tube | Identical no-tube control |
|---|---:|---:|
| Finite permutation queries | 10,686 | 10,686 |
| Exact rational interval inclusion failures | 0 | 0 |
| Wrong certified feature labels | 0 | 0 |
| UNCERTAIN feature | 3,710 | 3,710 |
| Tight distance enclosure | 10,470 | 9,440 |
| Explicit width refusal | 216 | 1,246 |
| Worst normalized distance interval width | 1.05367e-8 | 2.87440e-4 |

82.66% fewer refusals with edge-tube lower bound; 97.98% tight on this corpus. The 216 remaining refusals are 144 in mode 7 (thin asymmetric triangle) and 72 in mode 8 (near-collinear determinant stress). All seven finite extreme cases contain the exact rational answer; no wrong certified labels. Ordinary Gram baseline: 2,000 feature label disagreements (includes exact degeneracy; distinct from 2,000 false internal projections), 586 scalar squared distances outside final enclosures, 286 normalized scalar distance errors beyond test tolerance, maximum normalized distance error .8660253958. Counts are per permutation, not per distinct mesh/query. No native wall time measured; JS full fixture incl oracle and negative control took ~4.3s in hosted execution, not a native timing comparison.

## Recommended offline API / limits

A bounded query returns status INVALID/TIGHT/REFUSE, feature FACE/BOUNDARY/DEGENERATE/UNCERTAIN, normalized squared interval [lo,hi], normalized distance interval [lo,hi], and signed integer `scale_exp` (physical distances multiply by 2^scale_exp; squared by 2^(2*scale_exp)). Integer exponent may exceed double exponent range, e.g. 1025, so do not eagerly rescale into a float. Format with exponent or compare tolerances at normalized scale; avoid overflow or underflow. Use caller-selected physical tolerance and optional relative bound; repository fixture calls "tight" when outward-rounded width <= 1e-11 + 1e-8*upper distance in normalized units. This is a test tolerance, **not a relative or physical accuracy promise for every asset**. For mixed huge/tiny dimensions the normalized absolute floor can cover an enormous physical interval. A real caller should supply a scale-aware absolute distance tolerance, optionally use lower rather than upper distance in a relative tolerance, and refuse if conversion/tolerance proof cannot be represented. The test threshold RHS uses ordinary rounded operations; a production hard guarantee requires conservative directed rounding of the tolerance comparison as well.

C++ implementation should preserve IEEE 754 binary64 round-to-nearest, gradual underflow, outward `std::nextafter` endpoints, conservative overflow and finite checks, no fast-math, reassociation, FMA contraction or FTZ/DAZ. If internal intervals produce NaN or unbounded upper endpoint, return explicit refusal/error rather than a false certificate. Local inputs should be supplied before lossy world-transform quantization; no algorithm can reconstruct features erased by earlier storage. This method supplies unsigned distance enclosures and coarse closest-feature classification only; no closest point coordinates, edge/vertex identity, signed distance, mesh collision/manifold, containment, topology or contact normal claim. Use as an optional asset QA research candidate or as a fallback where scalar distance is inadequate; benchmark native throughput and exact oracle against actual assets before implementing as a public engine feature.

References: David Eberly, [Distance Between Point and Triangle in 3D](https://www.geometrictools.com/Documentation/DistancePoint3Triangle3.pdf); Jonathan Richard Shewchuk, [Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates](https://www.cs.cmu.edu/~quake/robust.html), Discrete & Computational Geometry 18(3), 305–363 (1997). These motivate robust bounded computations; the tube argument is an elementary geometric bound, not a claim of novel mathematics or general collision proof.
