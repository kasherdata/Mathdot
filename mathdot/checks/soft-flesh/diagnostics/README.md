# Soft body fixes: source-matched Stage 1 baseline force diagnostics

Base engine commit e393d267b6b64d436f2908364f006dbb02f062c5. This package is
**diagnostic only**. No solver changes and no native results are claimed yet.
The test patch is for a disposable hosted build, not a permanent engine change.
It does not modify the shader, its Push layout, existing parameters, default
buffer data, animation, integration, collisions or dispatch counts. Without an
explicit diagnostic request it performs no readback and does not change the
solver's inputs. The default argument also preserves existing call sites.

## Native execution

From a clean disposable exact baseline checkout, apply
`git apply mathdot/checks/soft-flesh/diagnostics/readback.patch` (or apply this
patch from outside the tree). Build Forward+ normally. The patch adds two
explicitly called node methods: `request_diagnostic_snapshot()` and
`get_diagnostic_snapshot()`. The native fixture should copy snapshot_export.gd
into its test project, request **once** at 2.6 s in each standing, 75-degree
lean and 180-degree inverted static hold, poll after render each frame,
and write a file via the helper. For each capture preserve:

```
{"fixture":{"radius":0.065,"centers_x":[-0.0702,0.0702],
"orientation_deg":75,"frame_requested":156,"time_requested":2.6,
"frame_received":157,"time_received":2.617},"snapshot": ...}
```

Use the actual fixture's radius, centers and frame times, not these example
values. Fixture local axes x lateral, y up, z pad outward; front basis is
exported as rows for conversion. All bones have identical pose transforms.
Record weak/strong weight setting, actual body_fat, softness, cell sizes and
steps_scale in fixture metadata. Use both pads or center x=0 for one. Test
radius 65 mm and 100 mm; 20/30/60/120 FPS; steps_scale 1,2,4,8 for a fixed
baseline cage and physically identical scene. Do not use screenshot timing
from diagnostic runs. Use the pre-existing single front plate and the new
paired holder scene; optional fine cells use .0084 m. Preserve the actual
fixture camera and run its separate surface metrics; cage determinant and
mass-weighted interior centroid here do not replace those metrics.

Readback is synchronized after the compute dispatches and **stalls every
buffer copy** (RenderingDevice::buffer_get_data, pinned rendering_device.cpp
1356–1400); this is deliberately one-shot, not real-time. Request only once
until the previous capture is consumed. The previous display readback is
async with no frame tag; visual capture and dynamic trajectory metrics need
their own timestamp alignment. The snapshot has precise frame Push/steps
and native final motions. The current render state preserves snapshot bytes
while a later frame runs. No user game models or user PC.

## Analysis

```sh
python mathdot/checks/soft-flesh/diagnostics/analyze_snapshot.py --self-test
python mathdot/checks/soft-flesh/diagnostics/analyze_snapshot.py captured.json > force-report.json
```

The analyzer preserves actual shader packing (Point48 bytes, Motion32, Push112
twice), cell corner order and units. Captured forces are from the cell dispatch
**before the last point update**; reconstructed components use final state
positions and the recorded updated pressure memory. This is a controlled
near-equilibrium approximation. The report logs recorded vs reconstructed
force discrepancy. It refuses a static attribution claim when any selected
point speed≥1 mm/s, contact is active, load is zero, or summed absolute
force discrepancy is ≥5% of summed load norms. For touching fine cells, BLOCKS
and COUNTS supply actual dispatch IDs: GATHER has already cleared AWAKE flags.
Asleep fine points follow guide and their pull xyz is a goal, not acceleration;
exclude them. Wall memory for non-touch points is stale and isn't counted.
Force contributions sum in Newtons, each projected onto average actual load
direction. Signed resisting fractions may be negative for assisting terms.
No contact impulses inferred from a residual.

For a moving or heavily unresolved scene, report force magnitudes only;
don't name a cause from pre/post mismatch. Compare equilibrium plateaus and
repeat with existing steps_scale, controlling settings. To test causal effects
after baseline attribution, consider a **separate disposable shader diagnostic
build** with one factor at a time (preserve firm anchors), not included here:
point_hold scale, taut_scale, bend scale, volume constraint, fine flat_press 0
vs 4. No changes to engine release until independently measured. Static force
dominance alone does not prove ablation safety.

## Exact source anchors and calculated expectations

- mathdot_flesh_body.cpp L636–697 chooses firm core from geometry/part;
  L727–743 accumulates occupancy, stiffness and held core contributions;
  L772–773 point mass/hold; L1045–1077 moving vs firm sorting.
- mathdot_flesh_3d.cpp L54–78 constants; L393–438 packs held point mass and
  lean/fat reach; L1006–1036 cell stiffness and stable step length; L1235–1268
  per-frame Push and ordinary/fine differences.
- mathdot_flesh.glsl L284–300 blended rest→world local turn; L321–340
  differential gravity/inertial pull, optional muscles; L448–464 flat/contact
  correction and packed hold/reach. Gravity **already subtracts standing rest**
  at L329; C++ assigns equal world/rest gravity at L1248–49.
- GLSL L526–561 cell deformation gradient, cofactor/determinant, pressure
  history, shear/volumetric/damping and hourglass-bending; L573–612 nonlinear
  taut shear/skin plus implicit point holding; L613–636 contact projection,
  friction, limit. Fine flat_press explicitly 0 (C++1264), body 4 (1252).
  Fine pressure memory and bending also differ; do not attribute by comparing
  coarse and fine alone.
- GLSL L462 stores integer hold plus reach code /32. L601 decodes
  reach × .128, so actual reach has 4 mm granularity; capture exact packed values.
- body.cpp L772–773 implies hold/mass for uniform density core cell:
  60 E/(1000 h²) times occupied held fraction (metre scale); E=4000 Pa,
  h=.0252 m gives ~377929 s⁻², .0084 m gives ~3.4e6 s⁻² before clamp.
  Mixed weights are not directly a calibrated spring because core classification
  and cell occupancy also determine hold. Actual witness from raw state needed.

For static pure rigid tilt, calculated differential gravity magnitude
2g sin(angle/2) = 11.943899 m/s² at 75°, 19.62 at 180°. If only quartic
skin/sheath spring acts, u=(load * reach^4/10000)^(1/5) before cap:

| reach | 75° | inverted |
|---|---:|---:|
| 120mm | 47.728mm | 52.709mm |
| 56mm | 25.941mm | 28.648mm |
| 12mm | 7.564mm | 8.354mm |

Firm hold 4e5 s⁻² alone: .02986/.04905mm. These are isolated analytical
single-point illustrations, **not actual pad displacement or measured
force ratios**. Cell coupling and packed hold may make them much smaller.
For steps, compare actual steps×dt vs recorded input frame time and convergence,
not just frame or step count. A higher step count on the same static scene
should converge to the same equilibrium if numerical time error is not the
limiter. An actual baseline capture must precede changing solver terms.

Source copy blobs verified via git hash-object:
- mathdot_flesh_3d.cpp 4dc6a013de9b3cd10bbab3d90fcfe05f3499273c
- mathdot_flesh_3d.h 6bb8c25a274173c3e47432c00d01a3133a250a85
- mathdot_flesh.glsl e059103144e400cb7882819c5ae1884e31109eae
- mathdot_flesh_body.cpp 080244b24ede24568351d0236a05678242a9225f

Local validation so far: NumPy selftest zero force at undeformed cell and
a uniform translation; affine compression determinant .9 and independent
expected volume force agree. Internal force sums zero. Serializer roundtrip
passed stock Godot 4.8 headless (NOT instrumented Mathdot). Native GPU readback,
actual force ratios and render pictures remain pending hosted fixture. No solver
improvement or numerical acceptance gate has been claimed.
