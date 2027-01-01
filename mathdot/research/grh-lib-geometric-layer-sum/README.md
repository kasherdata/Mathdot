# GRH round31 — geometric layer sum
8 distinct modules,2000 lines, proposed262/495. Source screening not proof verification. PeriodMatrixBasis L67–76 geom sum congruence and L84–103 factor; real analogy homogeneous repeated transmission x and identical emission, S_n=1+...+x^(n−1), paired composition (p,s)*(q,t)=(pq,s+pt), exponentiation by squaring. Calculated separate rounding binary32 via JS Math.fround and pow rounded from double; x=1−2^-24,n1024, reference1023.96878115149 using double log1p/expm1. Naive quotient1024 relative3.04881e−5, pair doubling1023.96881103516 relative2.91842e−8. At x=.999 pair loses (3.53214e−6 vs quotient8.59847e−8). Robust ordinary expm1/log1p or standard scan/sequential compositing stronger. Identical homogeneous layers only, no arbitrary scene benefit, no visual/GPU. **HOLD**.
lsernau/grh-lean pin72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/ each L1–250.
| Source | Blob | Key lines |
|---|---|---|
| General/Groups/CharacterTheory.lean | 36bd05114dc7615df6bbcdd988e9cca2142e98f6 | 50–77,142–149 |
| ClassField/GreenbergWiles/CocycleCounts.lean | 151216528b041cfcae1e1cabd3b84ce3b84cf95e | 105–122 |
| Cohomology/Hodge/CupProduct.lean | bec0d99c77656cc3fd08cf836e3f7b2f253c9312 | 54–77,124–147,184 |
| Cohomology/PointClass/NoetherNormalization.lean | c736862665beeca6610f6e847c9dd2221525928f | 72–74,143–146 |
| Cohomology/ProjectiveLine/TiltedLineFormula.lean | 43defa6f5cde93a7c023981058a7168fe835b52c | 74–95,113–122 |
| PadicHodge/Kisin/PeriodMatrixBasis.lean | 8eef53f937994711def892c7546ef9b3b033cea3 | 67–103 |
| Shimura/Eigenspace.lean | 7c31cd3821af5de44f80f627c6c7d91147e32738 | 128–152 |
| GaloisRep/KillingPolynomials.lean | 45bcbe23261da8db4485d17c13fe92f55d23278e | 58–104 |
