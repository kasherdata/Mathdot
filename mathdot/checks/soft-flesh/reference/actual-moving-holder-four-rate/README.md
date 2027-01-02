# Moving-holder neutral mechanical diagnostic — sampled geometry PASS; dynamics HOLD

Test-only ordinary backward Euler, independently verified fixed-input source and material assembly; not a native-engine, actual render, continuous collision, or physical calibration claim. This is a dedicated validation receipt for the requested engine soft-body work, separate from the historical front gate.

## Reproduce
Pinned standalone sources included here, byte-for-byte: free_holder.py 55867ad03be5509ee5f1883722593c2e93c1e4d0, side.py ee9a8dee7b104f1fc0e350c7e58e3c6e71552435, reference.py 4d5fc5c7596c2f3d64361ef677c7bebb91ec2b3e, fixture-4.json 04e5058c484854da5000af149552f3280d15f5e3, audit_boundary.js 1fe22c3f2a0e3a0fdb0ac9e3f82a04c6e2e307a2, export.py 656b463ad527f798445def06b8c7214f5b215211. Python NumPy 2.3.5/SciPy 1.17.0. Static zero control passed all four rates. Then ran pilot first and full only after independent sampled checks. Commands:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python free_holder.py side.py reference.py fixture-4.json run --mode full
python export.py fixture-4.json run exported --summary-sha256 "$(sha256sum run/summary.json | cut -d' ' -f1)" --wrapper-sha256 "$(sha256sum free_holder.py | cut -d' ' -f1)"
# Execute each printed node audit command using audit_boundary.js, on every chunk.
node audit_boundary.js --controls
```
No gate was tuned, no retry or fallback. 1 second raised-cosine 6.5mm drive then 12s fixed tail. Material params 700 Pa shear, 35,000 Pa bulk, rho1000 kg/m3, 8.4 Pa.s, anchor .2 and interface tau .012 s; no gravity/other active contact beyond constrained holder.

## Actual measured standalone results
All 2,990 steps at 20/30/60/120 Hz finished numeric gates (260/390/780/1560). Independent exact raw cap normal/finite holder/slide/support schedule and velocity checks cover 2,994 committed sampled states including four rests; separate exact dyadic boundary audit passed all 2,994, 4,598,784 positive tetrahedra, 391,663,104 triangle pairs incl 9,511,539 exact. Every sampled boundary embedded/closed and global PL injectivity criterion met. 60Hz repeated NPZ byte-identical pilot, including all velocity and position values.

| Hz | settling after release (s) | max KKT N | min J | max volume error | skin max drift vs 120Hz at common 10Hz (mm) |
|---:|---:|---:|---:|---:|---:|
|20|2.5000|2.939172e-6|.9992001|1.72244e-7|3.8216|
|30|3.3667|2.763063e-6|.9990695|1.81334e-7|2.8264|
|60|5.5667|2.941292e-6|.9988308|2.16096e-7|1.2464|
|120|8.2500|1.474860e-6|.9986814|1.19096e-7|comparison only|

**HOLD for rate dependence.** The same prescribed movement gives qualitatively different settling durations. Nominal physical interface+material work 0.14357/0.22333/0.40466/0.61203 mJ; BE endpoint inertia+cap+signed NH remainders approx .63741/.64657/.57457/.43101 mJ. Different trajectories and actuator input, so not an exact fixed-energy decomposition; do not tune damping to make a particular frame rate look right. Next ordinary same-state fixed-holder release from the exact archived 120Hz release state q/v (frame120; a=0), identical parameters/timesteps, unchanged BE vs implicit midpoint, separate energy/KKT/geometry checks, no acceptance or visual claim before independent convergence and native comparison.

Raw outputs are preserved separately. Reproduced data receipts: full summary `3211790a1600c1226ae51e4d709c38c51ea8332a3c86d27320bd19586b930c7b`; raw NPZ 20Hz cb1e606be438f2da07003de1040f514a5a1ca5d5ff65e344e62aa2daebdc0c3d, 30Hz a529768da9f91a6c9f4daee7d171d4e61b3fd4a908282dae5151ea5271370b2f, 60Hz 0474cba72d78a1e3c63926b46418c5f75551c0ba2dcc15313cd18b042701649b, 120Hz 7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1. Summary contains timings (not native performance evidence) and all per-rate report hashes. Exact export manifest SHA a0e1b4729dc1785146b4c40126f746ae5d4b93dea7bff335857008bb0aa066b6; result aggregate SHA63d457eb9452bdcb8f786afd577e7618aba0f3e8d7aba6fc3f4d0a928a7501c6. Compressed independent per-frame exact-audit receipts archive SHA6db6dd0963c234c0b5ec1e84da6fffa06137e0a1c923a57c036ff0f027e1e081. Actual raw traces not committed as large binary images/NPZ; deterministic source, raw hashes, and complete audit receipts included.
