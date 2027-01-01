# GRH Lib aperture radial measure — source-only screen

Pin 72fead102f663d5c7a407964a13dc0cf9d977207, 6 additional exact original Lib paths disjoint from dedicated64, proposed70/495 metadata; 1,030 selected lines returned, no proof verification.

| Path in grh/src/Lib/ | Blob | Returned / selected lines |
|---|---|---|
| DiscreteSeries/Haar/GramPolar.lean | bc00b082dac2e2ed2eadd0bc668b00380bfff209 |1–180 /78–150 |
| DiscreteSeries/Haar/GramCoordinates.lean |1835f06b7835f01299668138fa4ed445b683a555|1–180 /38–69,171–180 |
| DiscreteSeries/Bruhat/SphereFibres.lean |b3b8ea48527625d9ef8ff1750822089e007884fe|1–130 /46–82,94–128|
| DiscreteSeries/Theta/FockJointHarmonics.lean|1283430fd3e30f64ba18c67be6c67dbda00f0fbf|1–180 /104–140,142–169|
| SiegelWeil/Tower/RealConeIntegral.lean|7f5d49d7a480df6b880bee973dd1af77b8fa4993|1–180 /75–102,105–128,129–170|
| Adelic/TraceFormula/FibreIntegral.lean|473dd471f616987ac555c0d9b56a6024000a04cf|1–180 /81–105,125–179|

REJECT new engine method: ordinary circular lens importance sampling. Actual real 2D disk area ds dθ/2 where s=r²; do not reuse complex sphere density for a real 3D sphere. For radial transmission T(s), CDF ∫₀ˢT/∫₀¹T. Example T=1−s: CDF 2s−s²; inverse s=u/(1+sqrt(1−u)). Ordinary uniform disk weighted by T is unbiased, constant integrand has relative variance1/3 per independent sample; importance sampler removes that component exactly, not scene/occlusion/highlight variance. Existing inverse CDF and stratified disk sampling equal. Calculated example, no DoF visible or hardware claim; prior DoF ordinary far-only remains strongest.
