# Original neutral dome boundary fit (Q2 witness only)

**HOLD. Geometry/embedding controls, not dynamic soft-body acceptance.** No native solver, PC, game assets, CI, repo change, actual skin/visual mapping, GPU, rate or cost measured. This follows the earlier ordinary fitted Q2 cubed-shell geometry witness. Original source vertices are never overwritten.

## Source, methods and scope

Exact original neutral geometry extracted from corrected native GitHub Actions artifact 18416441059, candidate `standing-1/manifest.json`, SHA256 `e10585a5b99d037b841a106681f089133a1be6a0b78896fcf1eac199c064c480`. Extract `source-probes.json` contains both actual 770-vertex/1536-face probe records; its SHA256 in manifest. Use left pad's actual 769 exterior vertices (center subtracted in float64); 721 above z=0 and exactly 48 on z=0 at indices721–768, cap center769 is internal not rendered. Actual source `mathdot/checks/soft-flesh/project/soft_body_stage1_native.gd` blob894515daeea52221b58a5ab963828a6ffd8a0507 L71–97; L98–119 merged firm rear cylinder. Actual 48-sided polygon base is a geometric probe mask, **not yet an independently validated real rigid collider**. Check both probes' polygon halfspaces, not infer disk from curved barrel.

For n2,m1 and n4,m1,a=.45 revised Q2 isoparametric fitted elements from previous study, select each outer 9-node Q2 surface. Ordinary nominal radial chart vs bounded per-face closest fitting: use multiseed grid + analytic-gradient L-BFGS-B, conservative numerical de Casteljau subdivision of degree-2 Bezier control net (AABB lower distance), positive evaluated upper distance. Every unpruned patch has lower bound and stop gap2µm; budgets explicit. This is float64 numerical conservatism, not directed-rounding certification. Equator is protected by closest exact 1D quadratic rim-edge stationary cubic roots (bounds+endpoints), not allowed to slide onto a neighboring outer face. Report projected parametric KKT residual (scaled to m), signed outward normal gap, tangential residual, near-tie face mapping discrepancies. The normal sign is a local tangent reference, not global signed-distance or physical collision proof.

Ordinary embedded skin: for original rest p and fitted r, evaluate u(r) on Q2, place p+u(r), **keep p unchanged at rest**. Alternative residual transport adds ∇u(r)(p−r), exact for affine fields since Q2 geometry and displacement share basis; arbitrary gradient extrapolation not validated. Test one fixed affine A and one explicitly smooth synthetic nonaffine nodal field; compare shared seam positions/displacements, radial and transverse residual transport, raw geometric normal jump. A synthetic support hard-normal field vanishes in z on every base node to test actual equator mask separately. No packing, actual mesh normal transport or runtime integration tested.

## Left actual probe results

| Model | Nominal max / RMS | Ordinary closest max / RMS | Signed closest gap | Equator constrained max | Affine embedded max | Affine residual-transport max |
|---|---|---|---|---|---|---|
| n2 revised |4.656729 /1.322879 mm|1.382317 /.636427 mm|-.718475/+1.382317 mm|.046744 mm|.212786 mm|6.96e-18 m|
| n4 revised |1.226756 /.235843 mm|.146529 /.066765 mm|-.109441/+.146529 mm|.005808 mm|.023248 mm|6.31e-18 m|
| n4 safe polygon (one controlled variant) |1.233323 /.240531 mm|.186971 /.081297 mm|-.118381/+.186971 mm|.144979 mm|.035831 mm|6.97e-18 m|

All three 769 fits: numerical lower/upper gap≤2µm, zero search-budget exhaustion, no non-equator vertex mapped to z=0; 48 equator constrained positions z=0 exactly. n2/n4/safe max projected KKT residual4.76e-10/5.92e-11/5.92e-11 m; tangential residual max82.6/2.12/2.83µm respectively. Unconstrained equator rises ≤.905nm/.0446nm/.973µm, so use explicit mask. Near-tie face candidate mapped points differ up to98.21µm/3.19µm/3.88µm, smooth displacement differences11.61/.401/.403µm; transport .0935µm/.416nm/.505nm respectively for tested field. n2 proximity remains over1mm; n4 fit improves physical proximity but not dynamic acceptance.

## One controlled polygon-safe variant

Original revised Q2 rest rims all violate **both actual polygon probes**, 8/8 n2 edges, worst signed inward -.134025mm; 16/16 n4, -.138926mm. These are exact-real quadratic halfspace extrema evaluated numerically, not a sample-only check. Do not reinterpret the original polygon as ideal disk. One variant scales only 32 bottom outer rim nodes of n4 by radius `min measured inradius both actual polygons - 5e-9m` = .06486081700172515m. No retry or source mesh changes. Both original polygons now pass all16 rim-edge quadratic halfspace extrema; minimum numerical inward margin +.256567µm. GL3 volume .9989052352872434 analytic, GL4 difference per cell1.22e-15, all 80 element degree≤5 Bernstein coefficients positive numerically min1.770537e-6m³; support area .995656721664 analytic, min degree3 support Jacobian Bernstein .000213891m², none nonpositive. This is undeformed geometry only.

## Derivatives and refusal

Shared edges (20 n2/88 n4, 17 samples each) agree in positions and nodal displacement to roundoff. Radial .5mm residual transport agrees near roundoff because the radial direction lies in the shared volume face. Transverse synthetic gradient operator jump .0222395 n2 / .0110987 n4, hence worst-direction .5mm residual transport jump11.12/5.55µm, not zero. Raw rest fitted surface normal vector jump .309836 n2 (~17.8°) and .098165 n4 (.098127 safe, ~5.62°): C0 and near-exact affine test do not guarantee smooth normals. The physical hard-normal synthetic field's ordinary and transported displacement at all48 actual equator vertices have exactly zero normal component.

**Signed Q2 adverse control:** actual polygon edge, three distinct deformed points all within polygon by ≥5µm. At t=.75 weights[-.125,.75,.375], interpolated point outside by56.875µm. This is a direct finite-holder counterexample, not a full-pad dynamic simulation. Even rest-safe fitted Q2 cannot use nodal-only constraints as a continuous-support certificate. Need polynomial/interval shape and contact bounds plus actual original source residual boundary constraints (retained source rim sits ~.14mm outward of the safe fitted rim). Nonlinear residual transport and derivatives/actual skin normals need dedicated validation; no hidden rerender/rebuild. Legacy zero and original physical motion/volume gates still outstanding.

## Reproducibility

`fit.py` imports `q2_equal_arc.py` from sibling earlier study `stage2b-curved-bridge-qa` or `stage2b-curved-bridge`. Python + NumPy + SciPy. Source probe file is included. Commands:

- `OPENBLAS_NUM_THREADS=1 python fit.py --n 2 --probe 0 --output n2-p0.json > n2-p0.log`
- `OPENBLAS_NUM_THREADS=1 python fit.py --n 4 --probe 0 --output n4-p0.json > n4-p0.log`
- `OPENBLAS_NUM_THREADS=1 python fit.py --n 4 --probe 0 --safe-polygon --output n4-p0-safe.json > n4-p0-safe.log`
- `OPENBLAS_NUM_THREADS=1 python derivative_support.py > derivative-support.json`

Initial two calculations reached output but NumPy int64 JSON serialization failed; corrected output conversion and repeated unchanged math. Baseline capture used same fit code before adding optional safe polygon constructor/geometry diagnostic; final default math unchanged (optional geometry output null). The recorded run elapsed CPU/cloud wall times are not engine performance tests. No additional fit variants or right probe all-vertex rerun; right polygon support extrema checked exactly numerically. Files are source/measurements only; retain actual source coordinates and uncertainty.
