# Stage 1 reference refinement — mechanical specimens only

Native baseline remains the exact successful run 53140205993, measured engine
commit e78e2b7f70c093067fd91fc9fb447cb5e4ab78a2. No new runtime or solver change.
The motion samples below are extracted from the archived native Forward+ videos,
not newly generated renderings: small load-driven displacement, side contact
fold, rapid release between 3.0–3.2s, no heavy rebound visible at sampled times.

![Native motion samples across nine scenes](../stage1-evidence/stage1-motion-sampled.png)
![Native motion samples around press release and stop](../stage1-evidence/stage1-motion-release-sampled.png)

## Material sensitivity: long hanging neutral test specimen

Independent fixed, predetermined shear modulus powers-of-two sweep (700, 350,
175 Pa) at radius 100mm, density 1000kg/m³, fixed dimensionless tangential
spring .2, half-radius bound, and two bulk choices: K/G=50 and K=35,000Pa.
Strict minimization and nonadjacent numerical boundary witness; no fitting to
film, real tissue, native weights or appearance. The same model predicts both
ordinary small movement and large deformation by changing dimensionless load.

|G (Pa)|K (Pa)|n3 hang ratio|n4 hang ratio|n4 volume ratio|n4 min J|
|---:|---:|---:|---:|---:|---:|
|700|35000|1.19000|1.19484|1.004971|.945935|
|350|17500|1.46225|1.47985|1.010091|.909555|
|350|35000|1.45555|1.47491|1.004994|.936203|
|175|8750|2.17803|2.20547|1.023237|.837830|
|175|35000|2.16395|2.20158|1.005768|.884753|

All 10 static runs returned, positive linear-element determinant, no possible
nonadjacent final boundary contacts; worst volume error 2.41175%, largest
projected gradient inf 4.0494e-5; full numeric receipt in
`modulus-sensitivity/facing-down.jsonl`, generator `modulus_sensitivity.py`.
At fixed K=35000, quarter shear gave hang ratio2.20158 and volume +.5768%;
n3→n4 change1.739%. This is a mechanical parameter sensitivity showing the
large displacement is attainable without major compressibility. It does NOT
calibrate a game body or prescribe any native parameters. At 700Pa the prior
reference still predicts only~1.195, not 2.2.

## Transient refinement

n3 general attitude/front cases 120→240Hz velocity integration, common
sample centroid vector RMS: inversion .05041mm, backward .04368mm, front
.008526mm; all 0 optimizer failures, volume within .73%. n3→n4 at240Hz,
lean75 .27766mm RMS (.81143 max), facing-down .30640 (.83606), inversion
.49044 (.64880). All still settling at5s; no claim of full equilibrium.
Long-travel symmetric pair under **separately declared** critical interface
sensitivity at n3 120→240Hz: axis0 negative peaks -6.42272→-6.34002mm,
positive +7.13403→+7.70485mm, RMS .07415mm, settle1.03833→1.03417s,
volume error1.06615%, optimizer failures0. This does not choose or calibrate
native damping, and does not certify general asymmetric contact.

## Support reference: exact finite-cylinder geometry vs capsule proxy

Dense n4 capsule solve returned no receipt (failed), not a numeric pass.
Working-set variant of ordinary SLSQP keeps prior samples within .25R, adds
new violating material witnesses and checks all closed tetrahedra at each load.
Same n2/n3 full-load solutions vs ordinary all-sample solve: final counts
173→101 and283→95 respectively, volume centroid differences .000229 and
.0000361mm, volume-ratio difference <7.5e-8, clearance within prior 1e-5R
numerical tolerance. Contact-adjusted stationarity 6.84e-6/3.38e-6. No speed
claim, no native simulation change; n4 working-set result pending.

True finite cylinder differs from capsule. A static tet intersection test
clips the tet by the axial slab and computes perpendicular projected convex
hull distance to axis. Cap-only overlap is tangent, not interior, and near
boundary remains uncertain. Reproduced independent 2500 random controls
against ordinary SLSQP convex QP: 309 axially disjoint,2191 QP successes,
0 distance/class mismatch at2e-6, max distance3.0042e-7, maximum squared
distance difference1.4477e-13. 300 rigid transforms/axis reversals, zero
classification changes. Code/receipt `finite_cylinder_witness.py` and
`finite-cylinder-witness.json`; supports diagnostic only, not formally exact
clearance, CCD, force model, or dynamic two-cylinder simulation. A separate
upper-bound witness is not itself a proof of separation; projected support
bound with outward intervals would be needed for a certified predicate.

Remaining gates: actual dynamic true support/reference at both resolutions,
film-like smooth front contact and general paired behavior, additional
long-time spatial checks. Native baseline and numerical reference scope are
recorded; no post-repair native result or final acceptance yet.
