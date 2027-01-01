# GRH round30 — polynomial Newton guard
8 distinct modules,2000 selected lines, proposed254/495. Source screen only, no theorem verification. FixedRatios L134–159 Bézout-based Newton polynomial has squared error ideal under separability hypotheses. Independent real analogy P(x)=a x²−1, a>0, g=x/2, gives ordinary reciprocal square-root Newton x_next=x(3−a x²)/2. Residual e=1−a x², e_next=e²(3+e)/4. For |e0|≤.2 calculated bounds .032, .000776192, 4.519724245e−7 through three updates. Finite precision may dominate; standard native rsqrt/Newton or normalization stronger, **HOLD known numerical QA**. No GPU/graphics test. Other selected algebraic witness arguments do not yield real floating/graphics acceleration.
lsernau/grh-lean pin72fead102f663d5c7a407964a13dc0cf9d977207, prefix grh/src/Lib/ each L1–250.
| Path | Blob | Key lines |
|---|---|---|
| Cohomology/Etale/FilteredLimits.lean | 709e368d07802b077994605a014ba2205f0b6a9a | 76–80,94–108 |
| Cohomology/Etale/BijectiveComparisons.lean | cc4e0869126d444919e503f3266069c3d998c0e1 | 82–111 |
| Cohomology/Hodge/DiagonalClass.lean | 1bae8513506d40f7208fd0db7cb47975aab12bf9 | 66–107 |
| Cohomology/PointClass/LinearIndependence.lean | 4e0084d9fea657c2e5c5cd8b1f2d1cd7ca56c06a | 141–170 |
| General/NumberTheory/GaussValuation.lean | ca747bd6dede19eb3a92d2df20acf60b34986a96 | 54–97 |
| PadicHodge/Crystalline/FixedRatios.lean | cb955b591c2c7de4b85120f0ebe3e4267277f464 | 134–159 |
| PadicHodge/Kisin/Bicommutant.lean | a1935050d4c10b2f1e9340cecda5fc89f04fb28f | 86–98 |
| Shimura/GoodReduction/MultiplicativeNorm.lean | e8a6dcab6d35e380baaff8a5d6c374720bf3ddb6 | 83–88,146–155 |
