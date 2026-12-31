# Projected derivative-energy bounds for cubic arc length (HOLD)

Research-only, original mathematical combination. Potential offline or opt-in Curve3D arc-length helper, not a replacement for baked interpolation semantics. No engine code, GPU timing, or production path changed.

## Actual engine context
Pinned source [scene/resources/curve.cpp:1536–1550](https://github.com/kasherdata/Mathdot/blob/b4cfdef82b33565b9bdcab7934b21c9433b84c34/scene/resources/curve.cpp#L1536-L1550): `_bake_segment3d_even_length` uses endpoint chord length versus bake interval, recursing only when larger. `_bake` calls tessellation with cap10 at line1627. This can lose an entire nontrivial local cubic when its endpoints coincide (or nearly coincide). Our numerical comparison implements the chord-length stopping rule, not the native cache, tangent/tilt interpolation, editor or PathFollow. The returned baked length is a polyline approximation by design. Do not substitute a true integral for cache offsets: joint changes to sample lookup and cache geometry would require separate design and compatibility tests. No established profiling evidence this is a runtime bottleneck.

## Derivation
Gravesen's classical lower/upper bounds for cubic segments are C = distance endpoints and P = sum of three control-polygon edge lengths. By triangle inequality C ≤ true arc length ≤ P. Exact midpoint de Casteljau subdivision yields additive bounds. Our refinement uses local projection.

For nonzero chord, let u = unit chord, v(t)=B'(t), p(t)=u·v(t), w(t)=v(t)-p(t)u. The quadratic Bernstein derivative control vectors are v_i=3(P_{i+1}-P_i); hence m=min_i u·v_i ≤ p(t) ≤ a=max_i u·v_i and |v(t)|≤M=max_i |v_i|. If m>0, exactly
|v(t)|-p(t)=|w(t)|²/(|v(t)|+p(t)).
Since integral p(t)dt=C and 2m≤denominator≤M+a, the exact real-arithmetic bound is
C + E/(M+a) ≤ arc length ≤ min(P,C+E/(2m)),
where E=integral |w(t)|² dt computed without quadrature using the Bernstein degree-two Gram matrix
[[1/5,1/10,1/30],[1/10,2/15,1/10],[1/30,1/10,1/5]].
The proof requires m>0, nonzero chord and finite data; no projection on a zero chord or derivative-reversal region. Otherwise use original geometry bracket and subdivide. Allocate half local absolute tolerance per child so leaf radii sum to at most global tolerance. Refuse if cap18 is reached unresolved. Skip projection when ordinary bracket already fits. These are exact real-arithmetic bounds, NOT formally outward-rounded floating-point bounds. Do not certify an arbitrary FP32 or binary64 input or silently clamp inconsistent intervals. Future work requires interval evaluation or an analytically verified rounding budget, finite/range guards and explicit refusal of insufficient input precision.

## Heldout numerical result
160 fixtures, seed197923, 8 families ×20, alternating abs tolerance 1e−5 and 1e−3 times local scale. Initial pilot seed68279 (192 curves) motivated pre-gate and cached norms. Numerical oracle uses independent 16-node Gauss Legendre on 256 and 512 panels per x-derivative sign interval, splitting at actual quadratic roots. Earlier unsplit coarse reference showed 19 apparent cusp/nearzero bracket misses; splitting both resolutions resolved all; do not treat unverified coarse quadrature as ground truth. Max reference agreement disagreement 1.51e−9 × requested tolerance. Analytic reversal control also included.

| Family | Classical subdivision nodes | Projected nodes |
|---|---:|---:|
| line |20|20|
| gentle |282|28|
| bend |4566|672|
| zigzag |7140|1540|
| loop |9220|1300|
| cusp |932|932|
| nearzero |940|940|
| random 3D |5662|1086|
| Total |28762|6518|

77.34% fewer subdivision nodes and 4 vector norm evaluations per visited node in both, with cached edge norms. Projected case additionally performs 5400 gate computations, 4484 valid gates, several dot products, matrix energy, divisions and comparisons. Counts are not equal-cost runtime and no speedup claimed without timing. Cusp/nearzero have no node savings and added gate cost. Both methods accepted all 160, zero observed bracket violations relative to reference (comparison slack 1e−8 world units in source); projected maximum midpoint error .6052 tolerance units. Chord bake (interval .2, cap10) misses 91/160 integrator tolerances; fixed single-panel 16-node Gauss misses 52/160. These latter comparisons are illustrative; neither baseline is an adaptive certifier, and baked approximation is solving a different task.

## Negative controls
- Closed local cubic P=[(0,0,0),(1,1,0),(-1,1,0),(0,0,0)] has reference length 2.036693895484153; chord bake returns 0. Projected bracket [2.036690338060097,2.0366978304921286] meets 1e−5. Actual native bug reproduction remains untested.
- Collinear reversal P=[(0,0,0),(1,0,0),(-1,0,0),(0,0,0)] exact length 2/sqrt(3)=1.1547005383792517; one-panel Gauss 1.1585445480382384; chord bake 0; projected bracket encloses analytic result, all attempted projection gates refuse. This is why monotonic projection guard must not be dropped.
- Adding 2^54 to each coordinate before evaluation makes distinct controls indistinguishable in binary64, turning true length 2.03669 into 0; this cannot be recovered. Keep local coordinates before world conversion and refuse precision-lost provenance.
- Depth cap0 and 1e−10 tolerance refuses loop, interval remains wide [0,4.82842712474619]. No fabricated acceptance.

## Reproduction
`node run.cjs > regenerated.json` executes exact synthetic source; output has keys seed, summary, rows and controls. Stored header.json holds seed/summary/controls; concatenate rows-0.json through rows-7.json in order, one 20-row family per file. Compare numerical fields; JS math implementations may differ slightly. No native/GPU/runtime timing. Source [Gravesen, Adaptive subdivision and the length and energy of Bézier curves, Computational Geometry 8(1), 13–31, 1997](https://www.sciencedirect.com/science/article/pii/0925772195000542) is primary for original control-polygon bounds; this projected residual-energy refinement is independently derived, not an assertion of priority or an unverified scientific breakthrough. Bernstein quadratic Gram matrix entries follow elementary integration of products. HOLD until finite-precision guards and native tests validate; compare strong adaptive quadrature, real path workload, and measured cost before integration.
