# Neutral Stage2A repeat: observed variation exists in both executables

The unintentionally triggered second build was allowed to finish rather than creating another run. [Run53156024485](https://github.com/kasherdata/Mathdot/actions/runs/53156024485) job164605697992, exact head5a64d4ada90f81139a1f6424a5fe03f81d45a186, same three candidate solver blobs as first run9a5bc142. Exact legacy solver three files restored from74044731154752b9cc6398ccb217f29f31a4e033. Both linked builds and numerical executions succeeded. Report failed again because fine front/side positive preflight refused. Artifact18409414051 71897761 bytes SHA256 f6b579aba4c5a029e74dde701ac29dde8b4cf2900d745f1c0d47f36082f1a2da downloaded and verified; first artifact18407089307 SHA25679f48b95855d53ac0cd734e0afce6b4e7a80c11358472bcd5cb90011f913a243 likewise preserved. No hardware timing.

`cross_run_observed.py` compares exact archive hashes, manifest completion, rest point array equality and raw observed float arrays. Every neutral zero comparison below uses all301 observed frames and633 points. Numbers are maximum component absolute difference in mm, zero means entire capture byte-exact (finite data).
 
| Neutral zero case | First candidate vs legacy | Second candidate vs legacy | Candidate run1 vs2 | Legacy run1 vs2 |
|---|---:|---:|---:|---:|
| Standing |0|0|0|0|
| Lean75 |15.12575|0|0|15.12575|
| Inverted |0|0|35.31960|35.31960|
| Front |0|2.13862|0|2.13862|
| Side |0|0|0|0|
| Stop |4.66658|0|4.66658|0|

Second within-run candidate repeat lean is exact, while first repeat lean differs .0473mm. Second matched zero 5/6 complete traces exact, first 4/6; older numeric trace exact3/5 second vs2/5 first. Old source shader binaries9/9 exact both runs. Inverted is especially instructive: candidate and legacy match **within** each run, but both differ by35.32mm **across** runs. The first lean mismatch reproduces in old-only cross-run trace, and first stop mismatch reproduces candidate-only. This demonstrates observed variability is not uniquely tied to the new solver. It does not certify legacy zero-input parity because exact submitted inputs and copy origin remain unknown. Do not infer a bug in either shader or claim simple observation lag is the whole explanation. Opt-in observations also vary across builds of same source in several scenes (raw JSON).

The fine-grid candidate remained refused. Next use the already-documented origin-tagged existing readback and explicit grid admissions diagnostics. Do not launch another uninstrumented repeat. No physical solver changes or gate relaxation.
