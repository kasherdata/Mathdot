# GRH Lib affine trilinear true distance interpolation guard
Pin 72fead102f663d5c7a407964a13dc0cf9d977207; +8 distinct paths proposed92/495 dedicated, 2040 selected lines, no proof verification.
| Path under grh/src/Lib/ | Blob | Returned / selected |
|---|---|---|
| General/LinearAlgebra/HermiteForm.lean|09c65aa376d6b70b0db2d1dbe8b63b81e0e32a78|1–180 /72–129,130–173|
| General/LinearAlgebra/IntegralLattices.lean|9584e67bb6de6b817c6024b80ad8745cff89186e|1–330 /69–97,194–253,254–288|
| General/NumberTheory/LatticeCovolumes.lean|950c0fe9b29c50afd98e5d8e6d362c73c6b6a7d9|1–180 /87–126,128–179|
| Adelic/Reduction/FirstMinimumShortBases.lean|2e37e2d331ba290c58e77edc98a10fe4e557d106|1–330 /74–118,119–192,193–229|
| General/Geometry/ProjectiveSpace.lean|e39baeea6fe42a579abccb28de302c61c1a0417f|1–180 /63–94,101–128,150–179|
| General/Geometry/EtaleCharts.lean|796059b2c0b343b3ec16c266c57e446adc066bba|1–330 /154–171,188–202,265–279|
| General/Geometry/SmoothnessCriterion.lean|fdf08fcd53c867131b82bfb437248d35b0489ea8|1–330 /72–110,211–245,246–289|
| General/Algebra/SharpMinors.lean|afe556fe010ee08780424d39ae85d64a13c61258|1–180 /39–74,75–103,136–176|

Source analog only. Exact 1-Lipschitz signed distance sampled at affine cell corners v=v0+B b, Bernoulli bits b_i with parameters a_i produce trilinear weights, x=v0+B a. Error ≤ E||v−x|| ≤ sqrt(Σ||B_i||² a_i(1−a_i)), even sheared affine cells because independent zero mean differences. Subtract bound AND known sample quantization/interpolation error for a conservative positive distance step. Nonpositive bound means exact geometry/finer field, not collision. 1mm cube center .866025mm, a=(.05,.05,.05) .377492mm (56.4% tighter global half diagonal), vertex0. Tiny0.1mm sphere centered: all corner samples .766025mm positive but actual center−.1mm; raw trilinear misses, bound catches uncertainty. Strong ordinary max_i(d_i−||v_i−x||) at least as tight as weighted lower bound, but requires eight corners; Jensen can use hardware trilinear and precomputed edge norms. Ordinary conservative SDF/BVH same Lipschitz principle. HOLD specialized only, reject approximate non-Lipschitz distance, nonaffine transforms, open topology, unbounded quantization/LOD. Cross-lane: potential inexpensive proposal/diagnostic for outfit fitting using genuinely certified field, but point sample clearance NOT whole triangle/pose; exact BVH mesh QA remains final. Calculated examples not game efficiency.
