# GRH Lib clustered light Taylor bound — conditional HOLD
Pin 72fead102f663d5c7a407964a13dc0cf9d977207; +8 exact original Lib paths disjoint from dedicated76, proposed84/495 metadata, 2040 selected returned lines, no proof verification.
| Path under grh/src/Lib/ | Blob | Returned / selected |
|---|---|---|
| Adelic/TraceFormula/KernelBound.lean|f3395a47feacc41264367f9804b0c6334b105938|1–330 /42–60,220–245,247–329|
| Adelic/TraceFormula/Convergence.lean|9b598b9b64b84a52cbc05617966097b0a554b06a|1–330 /183–211,214–254|
| DiscreteSeries/FlenstedJensen/FlagDensities.lean|4e4a4c1139fe98b2319c98b24ce1c2626b91303d|1–180 /61–104,106–175|
| DiscreteSeries/Holomorphic/MaximalCompactMinors.lean|0268f7829e22248397d8cc99f3ea725031bbc19b|1–180 /42–76,91–109,159–180|
| Weil/DualPair/ThetaLiftConvergence.lean|edcaf7b942e7eabcdd8102cb781dbdfa6f3bf02e|1–330 /63–74,181–216,217–286|
| Weil/MixedModel/Slices.lean|23984b00aef597168ed3acdcc22df10097056af9|1–180 /79–108,157–180|
| Weil/Periods/LatticeBounds.lean|2aba901d4063275c5424aac863257793f486f587|1–180 /74–111,115–180|
| Weil/DualPair/ShortIsotropicVectors.lean|39ccd1c9ae7e81878961dce8ca0de3afa611d6ba|1–330 /106–128,192–223,316–330|

Source majorant/tail motivates known Taylor/multipole technique, not renderer theorem. For isotropic positive same-chromaticity unshadowed point lights w, W=sum w, weighted centroid c, M2=Σw||p−c||², radius R, D=||c−x||>R, unit normal n with n·(c−x)>R, f(r)=n·r/||r||³. Approximate by W f(c−x). Linear term cancels. Scaled Hessian in radial basis [[6cosθ,−3sinθ,0],[−3sinθ,−3cosθ,0],[0,0,−3cosθ]], eigenvalues (3cosθ±sqrt(36+45cos²θ))/2 and −3cosθ, all abs≤6. Thus error≤3M2/(D−R)^4. Equal .5 lights at9.8/10.2m, normal toward cluster: exact .0100120080 vs approximation .01 (0.12008%); bound .000013009989 (0.1301%), crude endpoint bound4.123%. Calculated illustrative pair, no measured frame/render result. [Walter et al. Lightcuts 2005](https://doi.org/10.1145/1186822.1073318) stronger general geometry/material/visibility; no claim better than its bounds. Reject occlusion/spot/variable falloff/radius edge, specular, horizon, near field, uncertain numerics; different chromaticity demands separate treatment. Conditional offline cluster candidate only.
