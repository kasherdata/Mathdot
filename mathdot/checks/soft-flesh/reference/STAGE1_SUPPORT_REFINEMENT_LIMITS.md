# Supplemental neutral support refinement and negative automatic-plane study

An independent numerical reference only. The first native Stage2A candidate
is now compiling in its own linked workflow (exact native commit
9a5bc14240980d55ff335ace45574e4b13cb77d7); nothing in this note changes
its engine code or neutral fixture.

## Static reference mesh convergence

The n4 ordinary working-set SLSQP capsule solve finally completed all21
load samples, volume ratio .99824686, min J .845101, final numerical
continuous-tet gap -0.0004931mm within 1e-5R, zero violating tets, projected
contact-adjusted stationarity2.366e-6, complementarity2.56e-11. Volume
centroid delta -27.600/+36.758/+.285mm. n3→n4 vector difference .32475mm.
This resolves the largest static capsule mesh discrepancy, not the true
cylinder transient. Candidate static is not proven exactly or visually.

Ordinary sparse augmented-Lagrangian/L-BFGS-B fallback did **worse**: n2
only load.55 achieved, 29,246 inner iterations, penalty1e6, residual
.00031956 > declared 1e-5 despite near feasibility. No promotion or n3/4
rerun. Existing SLSQP stronger. Source retained for reproduction.

## Same conservative sample margin dynamic cross-check

60Hz v4 n2 300/300 frames, 62 numerical KKT fallback, max volume error
.350643%, max residual .016889, 55 solver-success frames over1e-4. Against
same-margin 120Hz v4 on 300 common samples, vector centroid RMS .23408mm,
max .51931mm. No complete motion equilibrium; end local speeds still
39.89 and36.27mm/s. n3 60Hz v4 only54/300 frames, stops .9167s due to
iteration limit and KKT stationarity1.502e-6 outside prior1e-6 gate,
though sample gap positive6.456nm and no violating tets. Common-prefix
comparison doesn't test loaded state and is not spatial convergence.
No relaxation of thresholds or claim of full reference judge.

## Voxel interface fit cannot certify continuous planar support

360 synthetic cases (72 planes,216 cylinders,72 right-angle corners),
24 each for windows2/3/4 lattice radii per shape. Ordinary finite grid
oriented-face normal. Six possible dominant-axis charts of separating
plane LP; bound normalized-direction uncertainty <5° using the component
bounds and a conservative normalization/angular envelope. No true-plane
normal exceeded the numerical bound. However only18/72 true planes were
admitted and **9/216 curved cylinders** also passed. All72 corners refused.
At window4 ordinary plane normals had max error4.11° and median2.36°.
The finite label fit is not a proof of planar underlying geometry; do not
use it to admit automatic long travel. Prefer actual analytic core
primitive provenance and unique geometry; ordinary oriented faces only
as a diagnostic. No native inference, arbitrary-body model, or visual
improvement claim. Source `voxel_interface_plane_guard.py` and compact
summary with seed and all category counts.
