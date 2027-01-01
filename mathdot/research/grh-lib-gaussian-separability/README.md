# GRH Lib: separable Gaussian scattering bounds

Ten original Lib modules, +10 proposed118/495 dedicated after108; pinned 72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/ prefix. 2,123 selected source lines, no proof verification.

|Path|blob SHA1|selected lines|
|---|---|---|
|Weil/DualPair/Kronecker.lean|62b2f1633dcd56d9c0e32f3f792bfff1578670b0|24–53|
|Weil/DualPair/KernelLaws.lean|6084965a36df2991f836350aa1a89742150ffedf|202–269,271–329|
|Weil/DualPair/ThetaIntegrals.lean|7ff383de07b8e941f5f8a156833d3a2956a7345d|67–94,95–149|
|Weil/DualPair/Flip.lean|984085106e5c7539af1789e236150e9639f1aa6f|75–120,121–175|
|Weil/DualPair/TwoEdges.lean|903184a8cb8efb77238f0c852a11623fd0c55991|71–118,128–164|
|Weil/Construction/ProductsAndTransport.lean|e22509ab3a679872a8efc8c7501fb9a1b39a9f03|126–179,185–208,234–275,277–329|
|Weil/Construction/VacuumProjections.lean|78cc617480756cd23e03b110a7e87663cd2e243c|102–122,228–260,278–309|
|DiscreteSeries/Bruhat/BigCell.lean|7a5b25bef8e2c069c0e4fe2af02c453dd362a053|48–99,107–165|
|DiscreteSeries/Bruhat/FloorFibre.lean|8a55d045fabd17f0fae9d2b12147565a7fac44b1|56–82,98–139,140–180|
|DiscreteSeries/FlenstedJensen/Defs.lean|06079adda3122542487f75c50b256a3fb98b326c|70–96,100–138,175–180|

Direct sum factorization motivates conditional separability, not a scattering theorem. For normal footprint covariance diag variances σx²,σy² and off-diagonal ρσxσy, drop cross-covariance for a two-pass blur. For bounded linear irradiance g in [0,M], TV ≤ 1/2 sqrt(-ln(1-ρ²)) gives error bound M times that. At ρ=.5, bound .268M (too loose); to certify 1/255*M requires |ρ|≤sqrt(1-exp(-4/255²))≈.007843. For smooth whole-plane g with bounded mixed derivative, Gaussian integration by parts gives derivative of Ew.r.t.ρ=σxσy E[g_xy], hence error ≤|ρ|σxσy sup|g_xy|. Example calculated: σx1mm,σy2mm,ρ=.5, |g_xy|≤.002 linear/mm² yields ≤.002. Excludes clipping, discontinuities, depth/geometry boundaries, arbitrary masked/non-Gaussian kernels, and uncertified tails. Ordinary separable SSS Jimenez et al (2015) https://doi.org/10.1111/cgf.12529 and https://www.cg.tuwien.ac.at/research/publications/2015/Jimenez_SSS_2015/Jimenez_SSS_2015-paper.pdf already gives strong two-pass/low-rank approach. Standard eigendirection filtering with proper resampling stronger for general covariance. **HOLD**, calculated not measured, no GPU, real asset or engine test.
