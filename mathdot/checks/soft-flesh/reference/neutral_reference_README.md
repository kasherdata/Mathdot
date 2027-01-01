# Neutral static mechanical reference — provisional

This is a closed single elastomer specimen on a flat holder, not an anatomical model.
Ordinary compressible neo-Hookean tetrahedral FEM independent of the native cage.
Parameters before any native comparison: G=700 Pa, K=50G, density 1,000 kg/m³,
tangential base spring coefficient 0.2G/R, fixed normal support z=0, maximum
per-axis displacement 0.5R. Differential gravity relative to standing,
static load continuation 8 increments, not elapsed time. Broad plane simple
single frictionless nodal bound, footprint containment recorded. No two-body
contact/dynamics/cylinder support yet; sampled contact span is not clipped
surface area. Reference judge acceptance **not established**.

Local CPU runs with Python, NumPy 2.3.5, SciPy 1.17.0, single BLAS thread.
Controls log verifies directional derivative discrepancy 5.54e−11 at h=1e−6,
positive oriented tetrahedral mesh, closed boundary volume and rigid
90-degree rotation/translation invariance. Frozen n=2/3/4 meshes contain
75/196/405 vertices and 192/648/1536 tetrahedra. 15 ordinary static solves and
4 separate refinement/large-specimen cases completed. Per-pad discrete
rest volume used, not analytical ideal; all accepted determinants positive.

|65mm load|n3 COM shift mm|n4 COM shift mm|n3 hanging mm|n4 hanging mm|n4 volume ratio|
|---|---:|---:|---:|---:|---:|
|Standing|0|0|65|65|1.000000|
|75° lean|40.059|40.298|59.221|59.261|1.003069|
|Inverted, strictly refined|52.413|53.055|115.365|116.017|1.000029|
|Face down|42.644|42.962|72.490|72.701|1.003179|
|Front press|6.766|6.768|78.316|78.334|0.992929|

Ordinary inversion n3/n4 projected gradient residual exceeded 1e-4,
so strict numerical tolerance only was refined without physical retuning:
residuals 1.19e-6 and 6.80e-7. All above finest two changes in COM/hanging
under 0.66 mm, physical assumption/resolution limitations remain.
Large 100mm down-facing specimen n3/n4 COM 73.974/74.717mm, hanging
ratios 1.189996/1.194832, volume ratios 1.004974/1.004971, positive minimum
determinants .954764/.945940. This **does not reproduce the requested
approximately doubled hanging length**; the material and holder constraints
cannot be considered film-calibrated. Do not retune to a desired screenshot,
claim correspondence to native weak/strong weights, or use this as a
dynamic/two-pad acceptance judge. The existing native baseline remains
separate and has not been used to fit the reference.

Independent reviewer found that the first version lacked a lower unilateral
holder bound on non-base nodes. The first collection is preserved under
`results/` and reproduced using `--unbounded-holder`. The corrected
default enforces z>=0 on every node; all 12 corrected-holder static cases
ran successfully with maximum volume error 0.7234%, minimum element
determinant 0.92644, minimum free-node z=7.289mm, maximum projected
gradient below 1e-4. The 100mm down-facing n3/n4 hanging ratios remain
1.189996/1.194832. Material/anchor parameters unchanged.

Independent contact clipping/union raster at .25/.125mm found equivalent
diameter72.418/72.402mm (n2) vs84.458/84.452mm (n3), changing16.6%
with mesh resolution while raster error <.016mm. Native-facing sampled
span itself n3/n4 changes 70.239→78.313mm (11.5%).
The original n3/n4 sampled patch was **not converged**; a further independent
clipped polygon union was implemented and run at n3/4/5/6 with both .25mm
and .125mm raster cells. At a 1mm slab, equivalent diameters
84.452, 89.028, 91.047, 92.410mm, final n5→n6 +1.498%. At .5mm and
2mm slabs the final change is +2.742% and +1.356%; n6 raster refinement
changes diameter by at most .017mm. These support **limited static contact
spatial convergence at the tested finest resolutions**. The 1mm value is
71.1% of the 130mm rest base diameter, not the desired nearly-full width.
No dynamic or paired-contact judge acceptance follows. Positive determinants and closed boundary
volume do not independently certify global injectivity: add surface
self-intersection tests. Per-axis sliding limit is square, not radial
(diagonal may exceed 0.5R by sqrt2). Add mass/area-normalized equilibrium
residual before final mesh-resolution claims.

A numerical, conservatively near-touch-counting SAT diagnostic now screens
nonadjacent boundary faces (pairs sharing any vertex excluded). Actual
4-resolution facing-down/inversion and 6-resolution front press give
370/411/813 AABB-overlapping nonadjacent candidates and **zero possible
contacts**. This is not exact injectivity certification and does not
test pairs sharing vertices. Independent overlapping, separated and
intersecting triangle controls pass. Mass-normalized projected residual,
dimensionless max/RMS, is .11408/.002596 for ordinary n4 facing-down,
.003387/.0000689 for strict n4 inversion, and 1.21114/.008202 for ordinary
n6 front. The latter's high local residual despite low global RMS is
reason for numerical refinement, not a final equilibrium guarantee.

Strict n6 front refinement (1744 last solve iterations) preserves volume
ratio .99318243, minimum J .922578, zero possible nonadjacent contacts,
reduces projected gradient inf to 4.90e-6 and per-mass max/RMS to
.104864/.000812. The 1mm clipped union diameter92.407mm differs from
ordinary n6 by 0.0028mm; the static measured patch is insensitive to
this tolerance refinement. It still does not meet the broad-film target.

Reproduce:
```sh
OPENBLAS_NUM_THREADS=1 python reference_controls.py
for n in 2 3 4; do
  for scene in standing lean75 inverted facing_down front_press; do
    OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n "$n" --scene "$scene" --unbounded-holder
  done
done
for n in 3 4; do
  OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n "$n" --scene inverted --strict --unbounded-holder
  OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n "$n" --scene facing_down --radius .10 --unbounded-holder
done
# Corrected unilateral-holder collection: same radii and parameters,
# n3/n4 with --strict for inversion but omit --unbounded-holder.
for n in 3 4 5 6; do
  OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n "$n" --scene front_press
done
OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n 4 --scene inverted --strict --check-boundary
OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n 4 --scene facing_down --check-boundary
OPENBLAS_NUM_THREADS=1 python neutral_static_reference.py --n 6 --scene front_press --check-boundary
```

Next independent reference requirements: converged nonlinear dynamic contact
and damping, exact shared finite holder/paired geometry and contact constraints,
no interpenetration, per-pad volume, load path and time-to-rest. More refined
meshes, alternative tetra orientation and temporal convergence required
before the full Stage1 reference can judge changes.
