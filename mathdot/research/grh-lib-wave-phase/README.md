# GRH Lib wave propagation composition optics screen
Pin72fead102f663d5c7a407964a13dc0cf9d977207, +8 proposed100/495 dedicated, 2040 selected lines. No proof verification.
| Path under grh/src/Lib/ | Blob | Returned / selected |
|---|---|---|
| Weil/Construction/FiniteMultiplier.lean|be310c131ec94bbd575b09d709de2c2c05e33c9f|1–180 /58–137,143–180|
| Weil/Construction/FiniteCocycle.lean|95a1a7150947cec925f4f3f3b75eeae0bc1fd588|1–180 /63–89,91–139,141–167|
| Weil/Construction/HeisenbergModel.lean|fa66cf13a2150780b56f1514746bcee4d00d10c3|1–330 /49–103,144–169,181–221,266–298|
| Weil/Construction/WeilOperators.lean|88835dd0837843104a543b618174e66841a5c34c|1–330 /81–135,196–225,246–287|
| DiscreteSeries/FlenstedJensen/CasimirEigenfunction.lean|a4212a5115e5740a66eac382532725d095488ff1|1–330 /82–127,128–167,223–235,255–321|
| DiscreteSeries/FlenstedJensen/PsiKTypes.lean|410c54e38d20e4c29f56b4a2aab4f9d750f95975|1–330 /59–158,196–221,222–310|
| DiscreteSeries/Theta/CasimirComparison.lean|0fc14857f6fc71c98197388c25aa05ce64851942|1–180 /47–104,119–145,155–180|
| DiscreteSeries/Theta/BlockRule.lean|7d489021994f023bfb0e81e3ff19f4b42a5d37db|1–180 /40–110,124–180|

Derived standard homogeneous no-mask wave transfer H_z(f)=exp(i z sqrt(k²−(2πf)²)), H_z1 H_z2=H_z1+z2 on propagating modes, one FFT pair. Ordinary angular-spectrum exact on sampled periodic spectral grid, not automatic finite-space or aperture validity. Fresnel chirp exp(iπx²/(λz)) local Nyquist Δx≤λz/(2 xmax): λ550nm, z=.1m,xmax5mm gives5.5µm;1024 across10mm9.77µm fail,2048 4.88µm pass guard only. Norm preservation doesn't imply coherent optical intensity; equal opposite phase cancels. [Matsushima & Shimobaba 2009](https://doi.org/10.1364/OE.17.019662) established band-limited angular spectrum. REJECT novel runtime, specialist offline coherent optics only. Calculated, no graphics hardware claim.
