# GRH Lib coupled two-rate transport stability
Pin72fead102f663d5c7a407964a13dc0cf9d977207; +8 exact original Lib proposed108/495 dedicated,1373 selected lines. Source-only selected not proof verification.
| Path under grh/src/Lib/|Blob|Returned/key selected|
|---|---|---|
| General/Algebra/MultivariatePolynomials.lean|7dfc2cb1fbc0d82c3fa2aecdac655097e28fb93b|1–180 /44–61,84–126|
| General/Combinatorics.lean|e1ec4d64ca0f662d0bc8b4782c2f4580a10b1191|1–180 /57–159,161–175|
| General/Algebra/IntegralPowerSeries.lean|eb73bc9e4cbf94ab370a832796ea6cc4fdfdb850|1–180 /66–76,114–163|
| General/Algebra/ResidueSums.lean|f9659dbeb2faeedc1902b57146963931680a0f40|1–113 /35–69,81–105|
| General/LinearAlgebra/PartnerAlgebra.lean|4dc59e79fc7d09dda46438d35f2c31e732ec4e3c|1–180 /94–151,155–174|
| General/LinearAlgebra/IdempotentRadical.lean|494146c7fc66bd84c339f1bab1c5cb6990ec461b|1–180 /35–44,63–92|
| General/Geometry/LineBundles.lean|11bca2d3f5aade546b917e68d193922adb57af59|1–180 /99–119,142–179|
| Analytic/PrimeNumberTheorem/ZeroFreeRegion.lean|df5c18a5ea002ee3f4b66f312e82db452b5dd3aa|1–180 /31–37,39–81,83–110,111–162|

Source simple-pole cancellation/square-zero motivation, independent homogeneous two-rate triangular transport I'=-aI,J'=sI-bJ (nonnegative rates/fixed slab d≥0, one-way). J=J0 exp(-bd)+sI0 d exp(-min(a,b)d)φ(x), x=|a-b|d, φ=−expm1(−x)/x, φ(0)=1. Equal-rate nilpotent exp(-ad)(Id+Nd). x≤.01 approximate1−x/2+x²/6 absolute remainder≤x³/24≤4.167e−8. Calculated scalar FP32 emulation (each op/exp rounded) a=1,b=1+2^-23,d=I0=1,s=.5,J0=0, naive .25 vs FP64 .18393970962205988 35.9141% relative; stable .18393971025943756 relative3.47e−9. Gaps2^-20 naive1.9356% vs stable1.56e−8;2^-16 .3436% vs3.92e−8;2^-12 .0232% vs1.51e−9. Existing ordinary expm1/divided differences and 2x2 exponential equally solve; HOLD actual matching solver only if cancellation found. No renderer defect, timing, GPU intrinsic or arbitrary scattering claim. 
