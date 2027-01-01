# GRH Lib: analytic periodic narrow-line filter (round36)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/. 8 distinct1999 selected lines per L1–250 (Chowla ends249), cumulative302/495.
- CM/KroneckerLimit.lean 6dd7895fe978d577e95fca1a29569306680cd1e5 L123–161,174–224,235–249
- CM/ChowlaSelberg.lean 43e85e95a45b8761b5d3fa6948f57e5952e3eca2 L86–104,162–193
- General/Geometry/GeometricPoints.lean 79a557210d20b2ef7387f6cd121b8bafba1ddc4b L57–92,142–164
- General/Geometry/PointsOfProperSchemes.lean b551569a218bc787a31e5dd68cbafe34fdfe1b15 L66–110,153–206
- General/Geometry/SerreTheorem.lean 56884498a8f65c9405a9cbeb4bac47a34037cb39 L52–108,137–193
- PadicHodge/Kisin/PeriodMatrixFrame.lean b1bc160777511a2c869689bb4b07db325c4fa608 L51–108,146–171
- LocalGL/Shintani/CosetRootChoice.lean fae8e643457c3414e99ad365b1227add12d5ffaf L57–110,174–243
- Weil/CompactLift/DefiniteThetaLift.lean c47e5be1dac8e41f72ec691aaef94c34c7b9a6b1 L71–193

Kronecker row inverse-square sum, periodic peak-normalized positive Lorentzian: q=e^-2πa,m=1−q,K=m²/(m²+4q sin²πx). b=m/(1+q), n=floor(x+.5), u=x−n; unwrapped C=b[n+atan(tan(πu)/b)/π]; [C(x+w/2)−C(x−w/2)]/w. Calculated independent midpoint16384 on960 max disagreement6.40e−10. 61440 footprints a=.001/.003/.01/.03/.1 × width1/16,1/64,1/256 ×4096 phases. a=.003 width1/64 RMS center.031864, matching exact prefiltered linear mip .023473,8 taps .00024727,1024 cumulative linear table two reads .000129387. a=.001 width1/256 mip .0128193,8 taps .00010753,cumulative .000940969. Analytic cost two atan/tan+branch; no GPU timing. Broad a=.1 ordinary already tiny. HOLD known periodic Cauchy formula authored repeated positive line only, ordinary preintegrated/baked/coverage strong; not arbitrary textures, geometry, HDR bloom or scattering. No proof check or visible claim.
