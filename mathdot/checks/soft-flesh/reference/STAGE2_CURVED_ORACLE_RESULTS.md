# Generic finite cylindrical side constraint oracle

Neutral mechanical preflight only, independent of native engine. Fixed
dimensionless radius1, angle=intrinsic distance/R, axial coordinate z/R,
bounded side chart, intrinsic disk constraint and 1–4 simultaneous walls.
Source curved_support_oracle.py; seeded180 known feasible cases (witness
withheld from all methods) plus five explicit controls. Agent run22s and root
independent rerun20.37s (cloud CPU total including comparators, no game time).
Raw root output curved-support-oracle.log.

| Method | Actual final feasible | Final violations |
|---|---:|---:|
| Sequential wall then radial/chart clamp, 1 sweep | 68 | 112 |
| Sequential, 16 sweeps | 122 | 58 |
| Local linear tangent active set, 16 iterations | 159 | 21 |
| Numerical 1D chart oracle | 180 | 0 |

Of 180 oracle feasible candidates,171 reached bounded normalized squared
distance gap2e-7;9 had unresolved optimum with feasible returned point
(worst gap5.94e-7). Median37 interval nodes, max12000. Baseline violations
were outside2e-10 wall tolerance, no near-boundary cases; chart clamp
comparators depend on tested intervals all containing zero. Explicit joint
wall x>=.9 target(.9,1.2,0) oracle angle.451026678, actual boundary
acos(.9)=.451026812; sequential16 .456990012 violates, local.451026808
passes. y>=.75 over ±30 degrees ruled out by interval bound; exact tangent
y>=.5 and within1e-11 both unresolved. Intrinsic disk cap angle1 reached.
Float64 padding and disk1e-14 allowance, not formal directed-interval
certification, all production inputs not supported. No GPU/runtime claim,
no physical dynamics, no native changes.

Additional ordinary KKT diagnostic controls:
- test_contact_kkt_random.py 600 seeded known feasible/incompatible cases
  passed, maximum admitted residual3.35287e-14. Independent skeptic's
  separate9 controls +100 known feasible cases, max1.776e-14, confirm
  signs and discrepancy attribution to multipliers at the already recorded
  failed iterate only. Buffered versus physical gap distinguished.
- cylinder_contact_feature.py: numerical conservative unique-gradient
  classifier compared with actual finite-cylinder SDF on5000 deterministic
  random points: outside-rim1936, side2931, cap133, exact chosen gradient
  component agreement <1e-12, central difference max6.42346e-9. Six
  explicit controls confirm smooth side/cap at zero distance and refusal of
  exact axis, tie, rim cases. Random broad points did not encounter ambiguity;
  no general proof. Current reference LP run doesn't yet use this guard.
- Strict all-frame judge still requires finite outputs, uniform stationarity
  and uncertainty check including nominal SLSQP successes, unique active
  feature normal or explicit generalized reaction cone, actual physical
  volume/contact/settling and spatial/time convergence. No quiet threshold
  change and no promotion based on nominal optimizer success.
- support_footprint_trace.py prepared for actual Stage2A evidence, one
  compressed neutral synthetic trace control passed. Initial soft-layer
  disk is NOT physical support extent; crossing reports diagnostics only.
  Native Stage2A real build and geometry validation complete, actual motion
  cases still in progress at this evidence checkpoint.
