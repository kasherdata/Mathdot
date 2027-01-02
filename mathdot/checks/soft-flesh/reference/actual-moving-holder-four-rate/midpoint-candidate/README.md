# Same-state fixed-holder implicit midpoint diagnostic (60 Hz only)

**Numerical and sampled geometry PASS; rate convergence, native engine and visual acceptance HOLD.** This is a test-only implementation, not production integration.

## Predeclared setup and evidence
Same exact stored 120Hz t=1s release from prior four-rate validation, q SHA131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5; v SHA06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c; raw predecessor NPZ7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1, expected parent/four-rates/120hz.npz. Same original mass, material, cap, weak anchor, holder fixed zero, no gravity or active contact, no new calibration. Prior exact trace archived separately; reproduce predecessor pinned run using the parent README and exact numerical environment. Refuse different source bytes (including different runtime/roundoff); do not substitute a regenerated initial state. Python NumPy2.3.5/SciPy1.17.0, single BLAS thread. Backward Euler Holder.step literally unchanged; candidate is separate subclass.

For midpoint, `dq=q1-q0, qm=q0+.5*dq, v1=2*dq/h-v0`, Fm at qm, ΔB=dev(F1ᵀF1−F0ᵀF0). Residual uses exact midpoint inertia, NH gradient, quadratic cap and interface dashpot plus η/h FmΔB. Full material tangent generally nonsymmetric, exact sparse LU and residual-merit Armijo with existing tolerances; no fallback or hidden tuning. Material work is η/(2h)∑V||ΔB||² ≥0, since ΔB=dev(FmᵀΔF+ΔFᵀFm). Inertia and cap work equal their stored-energy changes, NH approximation remains separately signed. Old endpoint labels kept in JSON for comparison; midpoint NH term is a midpoint quadrature remainder, not physical damping.

## Actual preflight
All four zero controls at 20/30/60/120Hz exact rest q/v, all work zero. 64 centered directional checks of full residual tangent at rest and actual deformed release, max relative1.719e−9 (<1e−6). Deformed skew .0106776N/m, so do not symmetrize. Independent direct tetra assembly residual max7.49e−15N, work closure max5.43e−20J. One 60Hz tail per method from identical state (720 steps each); no retries, settled with prior definition (12s tail, last0.5s excluded).

| Quantity | Backward Euler | Implicit midpoint |
|---|---:|---:|
| Numerical steps |720/720|720/720|
| Settling after release (s) |5.9667|censored >12|
| Max residual N |2.82908e−6|1.31607e−6|
| Min J |.9987232|.9986389|
| Max volume error |2.30342e−7|2.40847e−7|
| Max skin edge ratio |1.0090664|1.0097169|
| Stored energy loss mJ |.760389|.759556|
| Nominal physical interface/material work mJ |.305549|.759556|
| Endpoint inertia+cap arithmetic remainder mJ |.443006|0|
| Signed NH quadrature remainder mJ |.0118336|−5.74314e−10|
| Remaining material signed remainder mJ |2.10e−9|0|
| Max identity closure J |1.207e−19|5.522e−20|

Physical-work share of measured stored-energy decrease .401832 vs .999999901. Not a calibrated model of real tissue; these are modeled material losses vs arithmetic remainders. Candidate had longer motion, terminal displacement ~.249mm and max terminal speed .661mm/s; exact same-state trajectories differ by up to2.525mm at sampled nodes. This is not convergence or an automatic visual improvement. Need same-state multi-rate and independent finer reference, no parameter tuning. Midpoint is not L-stable and may ring. No production default change.

Independent raw exporter validated exact committed endpoints, holder/cap/slide/no-contact and method-specific velocity identities; recorded true midpoint samples (represented x+.5dq). Independent dyadic boundary audit all2,162 sampled states (BE721 end, midpoint721 end+720 true mid), 3,320,832 positive tets; 282,824,192 boundary pairs, 6,867,344 exact. All sampled embedded and closed/global PL injective. No continuous swept collision, physics-calibration or native acceptance.

## Reproduce
In parent directory with pinned prior four-rates/120hz.npz, run:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python midpoint-candidate/controls.py > midpoint-candidate/controls.log
# Controls receipt may be environment sensitive; the driver intentionally pins the actual validated receipt.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python midpoint-candidate/release_driver.py midpoint-candidate/run60 --rate 60
python midpoint-candidate/release_export.py midpoint-candidate/run60 midpoint-candidate/export --summary-sha256 "$(sha256sum midpoint-candidate/run60/summary.json | cut -d' ' -f1)"
# Execute the exact parent audit_boundary.js against every exported frame JSON using fixture+frame SHA from manifest.
```
Actual controls SHA59839d2347d1282f7a17dde872904921a2b3ab505e7b98eb8983318efb189726; summary5d01f33fec9fdc65d835123bdd38dae9df32198009f9550d5cfa22539596ace8. BE raw NPZ4018bf74d9c2b5903aa3f130d28691a4104007f82a3b9a47f47a53a17ee4cecc; midpoint raw NPZ084bff9da09f482b333ba82dcddbfb9b50b269043add0d749aa5bb5afd74b2ed; complete exporter manifest a4e32fcdafad61660fc37a6454bef86f42a037385dbe5e44eb80275b53808535; exact audit aggregate31fafdd29fd8edce8cfda2e45b20a7aa4e9cf57edb8cbb40fcb26644031c7288. Full raw files preserved separately; reproducible source and compact complete independent sampled receipts stored here. No real GPU, native or visual claim.
