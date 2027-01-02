# Fixed-posture neutral soft body gravity diagnostic

Calculated force equilibrium, **measured CPU execution, not an actual engine
motion or collision acceptance**. The existing N4 fixed flat holder, same
65 mm pad, density 1000 kg/m³, mu700, bulk35000 and two already used anchor
settings (0.2/8) are retained. Gravity changes relative to standing by
Delta-g = (0, 9.81(1-cos(theta)), 9.81 sin(theta)) for fixed body angle theta.
Twenty fixed load increments, not a temporal test. Each converged increment
must pass unchanged strict residual, positive determinant, volume, full edge,
cap plane/slide and holder footprint checks; no projection or retuning.

The original diagnostic accidentally used world medial x=0 on a local mesh
whose center is x=0. Its source and all ten initial refusals are kept.
Corrected local plane x=1.08R represents the original left-pad translation.
No material, load, stretch, slide or numerical threshold was relaxed.

| Anchor | Angle | Equilibrium | COM y shift mm | Volume ratio | Max edge stretch |
|---:|---:|---|---:|---:|---:|
| .2 | 0 | pass | 0 | 1 | 1 |
| .2 | 75 | refused load5 | | | |
| .2 | 90 | refused load4 | | | |
| .2 | 180 | refused load2 | | | |
| .2 | -45 | refused load11 | | | |
| 8 | 0 | pass | 0 | 1 | 1 |
| 8 | 75 | pass | 11.287 | 1.0035983 | 1.297060 |
| 8 | 90 | pass | 15.213 | 1.0037678 | 1.389697 |
| 8 | 180 | refused load13 edge stretch | | | |
| 8 | -45 | pass | 4.530 | .9975505 | 1.070007 |

Weak cases refused strict residual merit search or contact-free feasibility.
Do not interpret refusal as physical impossibility; contact, dynamic pose
changes, simultaneous neighboring pads, heavy shape, distributed skin and
refined resolution are all unsolved. Static strong90 is close to the strict
all-edge bound. No claim that this is a physical reference convergence test.

Independent relative-edge deformation gradient, constitutive stress and
mass/force assembly recalculate all five accepted endpoints: worst projected
residual 7.187e-8 N versus unchanged 2.9575e-6 N gate, min Jacobian .9722176,
volume error <=.377%. Exact boundary audit all five accepted sampled
endpoints (7680 tetrahedra, 654,080 pair checks, 16,112 exact pairs), 14 negative/positive controls.
This is not a swept-interval result. Logs/JSON contain precise values.

## Reproduce from this branch, non-runtime
Run from the repository root; NumPy, C++17 and Node required. Paths use the
original pinned seed and unchanged earlier constitutive source.
```sh
BASE="$PWD/mathdot/checks/soft-flesh/reference/actual-moving-holder-four-rate"
MID="$BASE/midpoint-candidate"
S="$MID/native-seed"
P="$MID/native-standalone-preflight"
T="$MID/static-posture-diagnostic"
O="$(mktemp -d)"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -ffp-contract=off -I"$P" "$T/posture_static.cpp" -o "$O/static"
"$O/static" "$S/neutral-input-f64le.bin" "$S/holder-bounds-f64le.bin" "$O/q" > "$O/posture.log"
python "$T/audit_static.py" "$BASE" "$MID" "$S" "$O"
node "$BASE/audit_boundary.js" "$BASE/fixture-4.json" "$O/frames.json" \
 "$(sha256sum "$BASE/fixture-4.json" | cut -d' ' -f1)" \
 "$(sha256sum "$O/frames.json" | cut -d' ' -f1)" > "$O/exact-boundary.log"
```
Expected input/source hashes are the pinned prior linked workflow, and the
audit verifies input and fixture hashes. The output endpoint SHA256 values
and exact geometry report are recorded in the included JSON/log; small
platform numerical differences must meet the unchanged physical and true
residual gates, not be ignored.
