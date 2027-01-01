# Supplemental numerical contact residual diagnostic

No engine or fixture changes; no modification to the earlier candidate judge.
The n3 true-cylinder transient at 60Hz, margin1e-7R, previously stopped after
54/300 at t=.9166667s due to SLSQP stationarity residual1.502e-6 >1e-6.
Reproduced exact stopping state using the same model for one second:
54/60 executed, min J .985048 across accepted prior states, maximum volume
error .0342083%, 0 violating/uncertain tetrahedra there. At failure min sample
gap +6.455724nm, zero violating tets. Same inherited stop criteria.

Independent fixed-state LP minimizes infinity norm of the KKT residual,
using nonnegative duals only for near-active contact rows and active bounds.
Inactive rows cannot contribute. Per-row complementarity cap and original
physical primal tolerance are retained; fixed coordinates eliminated.
The actual re-evaluated stationarity residual at the unchanged failed
candidate was **4.153164e-9**, actual LP t3.231334e-9, three near-active
contact multipliers, no active box bounds, complementarity2.052553e-11;
original actual returned multiplier residual1.502000088e-6, comp2.052446e-11.
Five ordinary analytic sign/inactive/bound/infeasible controls passed.
This diagnoses stale or inaccurate multipliers at this candidate, not
discrete position accuracy, general equilibrium, or physical validation.
No acceptance change in the diagnostic run.

Source contact_kkt_refit.py has subsequently been hardened to include box
bound complementarity explicitly (none were active in that actual failed
state). Variant neutral_dynamic_support_reference_lp.py uses the independent
fixed-state dual only on an existing non-success branch and only if the
same prior stationarity <=1e-6, physical primal >=-1e-8, minimum multiplier
>=-1e-9 and complementarity <=1e-8 tests hold; geometric checks identical.
Records independent residual of inaccurate nominal-success frames. New 5s
n3 test underway at this checkpoint; it is not yet a result. Capture
full trajectory, solver failures, volume, gap, and residuals before using
as a judge. Actual pair dynamics, n3/n4/time refinement and visible motion
remain open. No thresholds relaxed, no native code or PC changes.
