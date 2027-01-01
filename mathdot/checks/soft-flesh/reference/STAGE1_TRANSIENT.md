# Independent neutral mechanical reference: additional Stage 1 measurements

**Not the complete reference judge; no native solver change.** The published
base fixture still runs separately in hosted native Forward+. The independent
reference here is ordinary nonlinear tetrahedral FEM, on neutral test specimens
only. All materials are assumed test values, not calibrated for an anatomical
model. No comparison is fitted to a target image.

## Static coupled symmetric compression

Two identical mirrored specimens, frictionless symmetry plane, at terminal
half-width 1.04R. The first assumed per-axis slip cap .5R is mathematically
infeasible: outer base point must slide 1.04R; worst unavoidable penetration
35.1mm at R65mm. The original refusal receipt is preserved. A separately
declared long-travel holder model 1.25R is feasible. Its spring and elastic
parameters were kept fixed before varying mesh resolution.

|Weak anchor resolution|Relative volume|Mean top5% stretch|Medial / outer equivalent contact diameter at 1mm slab|
|---|---:|---:|---:|
|n2|.989312|1.31370|74.632 / 73.112 mm|
|n3|.989365|1.29291|77.452 / 72.733 mm|
|n4|.989587|1.26888|80.639 / 76.638 mm|
|n5|.989711|1.26055|81.306 / 77.180 mm|
|n6|.989827|1.25361|81.919 / 78.458 mm|

All optimized static ramps succeeded, no possible nonadjacent numerical
boundary contacts in final states, equal zero medial gap, and the deformed
specimens stayed within the finite outer-plate footprint. At n6 minimum
element determinant .82961. Finest contact-diameter changes .753% and1.656%;
volume error1.0173%; stretch below the user threshold1.4 for this weak
**symmetric static model**, not all force cases. Stronger anchor n3/n4
relative volume .982660/.984182, top5 stretch1.56301/1.57042 **fails** the
stretch target. Do not hide that result. Mirror symmetry is not a generic
paired collision or friction model. Contact diameters are slab-union
measurements, not exact point-contact area.

## Single-specimen time-dependent stop

Independent inertial-world backward Euler and ordinary BDF2 applied to
position/velocity, objective deviatoric Green-strain viscosity with
lag=.012 s (existing independent reference ball.py uses this lag).
These are reference algorithms, not proposed native engine changes.
Prescribed holder stop at t=1 is restarted with backward Euler around the
velocity discontinuity. Common timestamps, no temporal fitting.

|Resolution and integrator|Positive axial peak mm|Negative peak mm|Recorded settling s after stop|
|---|---:|---:|---:|
|n2 BE60|2.084|-.412|.483|
|n2 BE120|2.403|-.702|.567|
|n2 BE240|2.634|-.951|.846|
|n2 BE480|2.742|-1.107|.921|
|n2 BE960|2.786|-1.197|.928|
|n2 BDF2-120|2.750|-1.268|1.350|
|n2 BDF2-240|2.882|-1.292|1.329|
|n2 BDF2-480|2.898|-1.284|1.310|
|n3 BDF2-240|3.071|-1.384|.979|
|n4 BDF2-240|3.166|-1.434|.962|

The first traces used a sustained half-second speed criterion; later
records additionally require that all later sampled local/centroid speeds
remain <1mm/s and centroid position be within1mm of final. In the listed
stop records these are not a calibrated physical damping judge.
n2 BDF2 240→480 vector centroid waveform RMS/max .0141/.1290mm, n3→n4
BDF2-240 .0152/.1028mm. BE960 vs BDF2-480 .0176/.1204mm, but settling
still materially differs. Thus temporal/spatial peak convergence is
encouraging, **settling not cross-integrator-converged**. All listed volume
errors <=1.757%, zero reported optimizer failures. Material centroid
and geometric volume centroid are different; compare native volume proxy
to geometric centroid, not to material centroid unless separately justified.
Trajectory audit uses numerical SAT on sampled nonadjacent faces and
positive tetrahedral determinants, not continuous collision proof. Across
n2/n3/n4 stop, n2/n3 symmetric release, and n2/n3 critical-interface
sensitivity trajectories, 9,609 saved states including each initial state
had no sampled nonadjacent numerical possible contacts or degenerate
boundary faces. Maximum observed material versus volume centroid distance
0.143mm at R65mm; still use matching centroid definitions.

Separate large-attitude dynamic tests under the same independent model:
n3 BDF2 120→240, 75° lean centroid waveform RMS .04605mm, max .14401mm;
down-facing RMS .05035mm, max .16360mm. Max volume errors respectively
.3389% and .3614% at 240, minimum J .97350/.96645; zero optimizer failures.
No sustained 0.5s rest observed by5s, and independent n4 spatial/dynamic
checks are not yet complete. No physical calibration or film acceptance.

## Paired release and interface-damping sensitivity

Original long-travel weak tangential spring without interface damping:
at n2 BDF2 120/240, peak axial rebound ~+20.73/+20.78 and -22.75/-22.71mm;
repeated oscillation, no sustained rest by5s (release ends3.12s).
Spatial n2→n3 at120 centroid waveform RMS1.197mm/max3.930mm,
thus this release is not spatially converged. It also fails the one
quickly damped bounce target.

Separate declared test of tangential interface dashpot in parallel with
spring, not calibrated material truth, derived from a small rigid-slider
mass / spring stiffness estimate. Same held load; unchanged elastic tensor,
strictly separate damping variants. The n2 estimated ω=7.1959rad/s,
critical dashpot lag2/ω=.277935s. Ordinary material-lag (.012s) still rings,
half-critical still has several extrema, full critical sensitivity has one
significant negative rebound and settles. At n2 BDF2 120/240 and n3-120,
critical variant negative peak -6.034/-6.050/-6.423mm; sustained rest
1.030/1.0175/1.0383s; volume error ~1.07%. Material lag and half-critical
do not achieve rest by5s. A parameter worth evaluating after measured native
force decomposition, but this alone does not determine physical damping
nor prove a native change. Do not retune secretly against the film.

## Slanted rigid support

User's visible cylinder: radius .42R, half axial height1R, orientation20°;
native collision maps the same cylinder to a capsule with segment half .58R.
Root verified independent analytic SDF/gradient witness: 40,000
finite-difference samples max gradient error1.19e-9, no capsule-not-in-cylinder
violations. Loaded geometry (neutral unchanged hemisphere) 139,802 of
463,184 points lie inside capsule, 147,336 inside displayed cylinder,
7,534 cylinder-only. Contact at mesh vertices cannot certify continuous
surface/tet clearance; witness endpoints +.08R, midpoint -.42R.

New single-specimen static support model uses ordinary SLSQP with explicit
capsule gap constraints, adaptively adds material points from numerical
segment-to-tetrahedron closest features, and separately checks entire closed
linear tetrahedra at each load continuation step. n2 achieved full support
lift, 173 constraint samples, min continuous gap -0.000175mm
(within declared numerical1e-5R tolerance), per-pad volume ratio .996680,
minimum J .85975, top5 stretch1.29282, zero possible nonadjacent final
boundary contacts. Volume centroid shift x/y/z = -31.201/+38.211/-.213mm.
This is numerical static capsule support, not the exact visible cylinder
nor paired dynamic support; higher-mesh tests pending. Do not claim an
engine result. Actual display cylinder bodies slightly overlap at midline
when two supports used (0.434mm at R65), physics capsules are separate
(14.95mm). Record fixture discrepancy, not engine bug.

Independent 800 ordinary random convex-QP distance oracle cases all
accepted, zero over/under differences >1e-6R, maximum discrepancy
2.8742e-7R, max barycentric reconstruction2.468e-14R. Of 400 deliberately
thin stress cases, new conditioning/witness guards refuse132; accepted268
have no overestimate >1e-6R but 60 lower values than the ill-conditioned
QP, so not proof of exact clearance. Contact Jacobian 50 directional
tests max discrepancy1.958e-10. Axis-intersecting material samples are
explicitly unresolved, no invented gradient. Refined n2 SLSQP multiplier
receipt: 173 nonnegative sample constraints, max complementarity1.589e-10,
min sample gap -1.563e-10R, projected contact-adjusted stationarity
7.958e-6, per-mass RMS .0002491 dimensionless. The raw box-only projected
gradient omits contact forces and is not equilibrium KKT evidence.

The n3 full-load support solve also succeeded: volume .997875,
minimum J .87010, continuous gap -0.000507mm within1e-5R tolerance,
283 material constraints, zero final sampled nonadjacent numerical contacts,
top5 stretch1.26208; volume centroid x/y/z -27.836/+36.864/+.089mm.
Lateral shift changes3.36mm n2→n3, so the detailed direction and centroid
are not yet resolution-independent; n4 pending. The earlier n3 run
predates contact-adjusted multiplier reporting, not an equilibrium
certificate.

## Remaining reference limits

Complete dynamic attitude/front-press convergence and sampled trajectory
checks, mesh refinement and time-to-rest convergence, compare actual native
baseline force readback and motion. No new solver behavior until the
baseline and reference scope are measured. Raw NPZ source trajectories are
generated independently by `neutral_dynamic_reference.py --trajectory`;
large arrays need not be committed to the public repository.
