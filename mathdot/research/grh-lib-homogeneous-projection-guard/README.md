# GRH Lib homogeneous projection guard (round38)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/. 8 distinct L1–250 except PeriodMap trimmed249,1999 lines, cumulative318/495.
- Cohomology/ProjectiveLine/ConstantLineFormula.lean eb6449d4bb813027323b53485a61690bd8802f72 L65–109,156–199
- Cohomology/ProjectiveLine/ChernClass.lean 1acea3b0022d92be772d9ec7bc2b4b269f7d0e1a L100–145,191–211
- Cohomology/ProjectiveLine/PerfectLine.lean a3cfcdbdb6fdf992eb2b857f74c11698ae841cd3 L69–93,142–172
- Cohomology/PointClass/ProjectiveSpace.lean e1363f70880d4dc8317b727b202387d526ba5803 L87–131
- PadicComparison/HodgeTate/PeriodMap.lean b41984d024c1a0d37ed344c48f00a6b6a1f40dce L75–102,136–171
- Shimura/Transfer/WeightOccurs.lean 6860e9e5aaf989274dc8209d2dd0a40cf54ffe86 L49–76,114–135
- GaloisRep/Pseudocharacter/Pseudorepresentations.lean 67049f0af44ef94c4f3c0f2c6494b690da1c033e L69–116,199–232
- GaloisRep/Pseudocharacter/SemisimpleRepresentations.lean 27494750d25b460d3ca4bdb69776a62c3d82e15f L72–141,208–239

For positive w,z, |a/w−b/z|≤e=1/1920 iff |az−bw|≤e wz. Ordinary direct divide vs raw cross and exact power-of-two pair scaling. 40000 calculated F32 separate rounds, half near threshold ±.02%, f64 reference actual f32 inputs, clip scales10^±{0,8,20,30}. ±30 ordinary298/10000 errors, raw840 (609 nonfinite), normalized318; ±8 ordinary346 vs normalized306. Tested guard 8u (u=2^-24, |NDC|≤1) ordinary; normalized8u(|p|+|q|+|rhs|), zero observed admitted mismatches, ordinary20011 refusals normalized18797, deliberately near threshold half. No formal rounding certificate; bounded positive NDC and normal arithmetic only, not clipping/depth/disocclusion. Ordinary high-precision projection fallback stronger. REJECT general; HOLD precision caution, no GPU/visible or proof verification.
