# Stage 1: actual native baseline and force measurement

Exact measured engine/fixture commit `e78e2b7f70c093067fd91fc9fb447cb5e4ab78a2`,
GitHub Actions [run 53140205993](https://github.com/kasherdata/Mathdot/actions/runs/53140205993),
job 164556015616 success. Artifact 18403367790, SHA-256
f31a80c38b0465876312acca549fe24d1d277bf56aeaab973f3458eed30c07cd
(111,856,538 bytes), downloaded and verified. 25 native neutral cases,
five legacy numeric cases, 16 geometry validations, 10 coherent force reports,
75 PNGs, 12 motion videos. **Baseline execution succeeded, improvement
acceptance failed/not tested.** No changed solver behavior.

![Actual hosted neutral baseline, downsampled comparison sheet](stage1-evidence/soft-body-baseline-neutral-six.png)

## Falsifiable native attribution

At t=2.6s equilibrium, each selected pad ROI force decomposition satisfied
the diagnostic gate (speed<1mm/s, no contact, nonzero load, recorded versus
reconstructed final-frame force residual <5%; actual maxima <1.2e-5 relative
on valid gravity cases). On weak 75° lean, point hold balances 98.318% and
98.315% of net load, skin-taut about.082%, bending .023%; deviatoric assists
~4.5%, volume opposes ~6.1%. In inversion point hold ~100.11% (other terms
can assist/oppose), skin taut ~3.54%. Larger facing-down case point hold
76.61/76.73%, skin taut21.26/21.50%, volume1.71/1.85%. Strong lean hold
~97.01%. Standing no net gravity load and attribution gate correctly false.
Step scales1/2/4/8 held centroids ~8.40/8.40/8.05/8.40mm, not a material
increase. The main resistance in these selected neutral ROI measurements
is the held core spring, not too few implicit steps or bending. This
supports prioritizing bounded tangential glide, not weakening all anchors
or changing gravity blindly. It is still a measured baseline correlation,
not proof a particular ablation is safe.

## Native visible and numeric failures

Loaded 2.8s first-pad probe readback (asynchronous display displacement;
closed geometric proxy, not an exact rendered-surface reconstruction):

|Scene|COM shift mm|Volume ratio|Mean top5 edge stretch|Hang ratio / contact issue|
|---|---:|---:|---:|---|
|Standing|0.000|1.00000|1.000|1.000, exact rest|
|Lean75|8.402|1.02195|1.218|1.031|
|Inverted|20.307|1.01006|1.410|1.304|
|Facing-down 100mm|15.982|1.04431|1.282|1.126, not target~2|
|Front ordinary|5.881|.91192|1.104|front penetration 3.40mm|
|Front fine|5.783|.98558|1.177|front penetration .595mm|
|Side ordinary|31.126|.92366|1.611|43.53mm front penetration proxy|
|Side thin|7.465|.97786|1.254|175 vertices beyond back at loaded, peak189|
|Side fine|27.310|.98796|2.735|fine-cell stretching much worse|
|Slanted supports|11.122|.95135|1.388|25.50mm capsule penetration proxy|

Native stop maximum volume variation across rated trajectories: at20/30/60/120
Hz first-pad +1.48/+3.45/+4.15/+5.61%, post-teleport probe remained exact
rest in the standing teleport test. Legacy original numerical cases: ball
3974 points/298 frames; lean-fast-gesture, shake, stomp 8229/178 each;
squeezed forearm 138861/178. Summary preserves recorded checksums, not a
post-repair regression comparison (none yet). Fine side compression retains
volume but is worse on edge stretch and visible creasing; isolate flat-press
term later instead of assuming culprit. The displayed cylinder and native
capsule are geometrically different; separate the comparisons.

Reference files in this folder are ordinary independent neutral mechanical
FEM experiments, **not yet a complete physical judge**. The symmetric
long-travel static model meets weak compression volume/stretch while the
strong hold fails. Contact/dynamic/pair/mesh limitations are recorded in
`reference/neutral_reference_README.md`, `reference/STAGE1_TRANSIENT.md`
and `stage1-reference-summary.json`. Exact source and numeric reference
results were tested on cloud CPU, not a graphic-card benchmark. No tune
to a desired screenshot. All remaining dynamic/spatial/reference gates
remain open. No claim Stage1 is fully done. Full source traces and motion
from the native run remain in its exact artifact.

This is an evidence-only update after the completed workflow; no native
code or fixture changes. CI is restricted to actual native/fixture inputs
to avoid rebuilding unchanged engine for appended evidence/reference notes.
