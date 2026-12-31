# Authored swept-tube skinning specialists (CPU research, opt-in only)

This independent synthetic experiment combines an authored longitudinal material coordinate and a prescribed angular profile with a swept-frame centerline. It does **not** estimate those inputs for a general character. A two-bone tube has a fixed starting point, an endpoint translation and an endpoint rotation. In the synthetic reference the centerline is the integral of the longitudinal tangent rotated by an angle profile: linear, smoothstep or quintic. Rest radial offsets rotate with that profile. The endpoint transform is chosen consistently with the reference. This is suitable as a mathematical model for explicitly authored flexible hair locks, ropes, tapered tentacles or sleeve segments; it is not a physical human-skin simulation, automatic rigging or an engine skinning replacement.

For a single rotation axis u, e=(1,0,0), a=pose angle, t=normalized longitudinal coordinate, constant angular rate gives the exact centerline:
C(t)=Lt [u(u·e)+sinc(at)(e-u(u·e))+cosc(at)(u×e)].
sinc(x)=sin(x)/x and cosc(x)=(1-cos x)/x with Taylor expansions near zero. For nonlinear angular profiles use four-point Gauss-Legendre quadrature with linear endpoint correction to exactly match supplied endpoint. For pure authored axial twists, tangent is unchanged and centerline is exact without integration. A distinctly authored conventional linear deformation uses stock LBS. Avoid switching specialists at pose-angle thresholds, since that introduces a motion discontinuity. In real assets, require explicit matching endpoint/axis/profile semantics; incompatible endpoints, differing rest axes, arbitrary multi-bone influences, nonuniform scales and arbitrary non-tubular topology unsupported. A bone endpoint correction can hide incompatible tangent conditions; no automatic classifier or general mesh safety claim.

Run `node benchmark.js`. Discovery seed 3183 illustrated cutoff behavior; fresh heldout seed 217249 (included) 4 families x18 fixtures x13 poses x9 rings x8 vertices=67,392 vertex-pose queries; independent reference direct composite Simpson 256 compared to 512 samples max discrepancy 3.95e-10m at tested endpoints/intermediate point. LBS and DQS are standard two-rigid-transform blends; simplified CoR rotates radial offset around an LBS center, **not** the optimized per-vertex CoR of Le and Hodgins. Also compare cubic endpoint Hermite, consistently integrated Gauss4, and angle-threshold mixed approximation.

Heldout RMSE in mm:
| Family | LBS | DQS | simplified CoR | Hermite | Gauss4 | static authored |
|---|---:|---:|---:|---:|---:|---:|
| bend |61.306|76.845|60.189|27.226|0.595|0.595|
| twist |31.494|2.835|0|0|0|0|
| combined|36.028|37.798|29.850|16.059|0.470|0.470|
| linear authored |0|29.170|22.464|46.179|38.809|0|

Worst static bend4.734mm and combined5.805mm; temporal residual RMS for bend .217mm vs angle-threshold6.501mm, combined .176mm vs threshold4.231mm. Wrong route (Gauss4 applied to conventional authored linear surfaces) is demonstrably bad, 38.809mm RMS. Per-ring/pose route counts: conventional 2106, twist2106, exact arc1404, Gauss4 2808. Compared with always Gauss4 for 6318 curved cases, static specialist routing cuts Gauss4 per-ring integration calls 55.6%; the remaining analytic route incurs trig and rotational arithmetic, so these are **not** equivalent CPU/GPU timings. Correction endpoint integral and tangent frame can be computed once per pose/ring in a production implementation; current numerical experiment is not a performance harness. No claims of GPU, general topology, actual skin/material quality, or novel mathematical theorem.

Related primary research: Kavan et al., [Geometric Skinning with Approximate Dual Quaternion Blending (2008)](https://doi.org/10.1145/1409625.1409627); Le & Hodgins, [Real-time Skeletal Skinning with Optimized Centers of Rotation (2016)](https://la.disneyresearch.com/publication/skinning-with-optimized-cors/). Original synthetic numerical experiment, no external code copied.

Added a separate CPU JS per-ring center evaluation micro-benchmark: 189,540 ring calls/batch, alternating order, first batch discarded, five repeats. Common pose-level correction prepared before timing; conventional linear cases excluded from both. Median always-Gauss4 771.46ms vs static specialists 495.89ms (~35.7% faster). Host variability high; full vertex motion and normal/tangent handling, setup, allocation, renderer and GPU excluded. This demonstrates only the scalar CPU centerline loop in this synthetic case.

Independent root rerun reproduced all 67,392 queries, reference precision and route counts exactly. Centerline loop medians 789.29→403.37ms in that run. This is not a general engine speed claim; concurrent workloads and host variation influence timing.
