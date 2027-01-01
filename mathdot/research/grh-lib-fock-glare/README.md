# GRH Lib Fock radial glare — source-only screen
Pin 72fead102f663d5c7a407964a13dc0cf9d977207; six unique new original Lib paths, proposed76/495 dedicated metadata, 1365 selected returned lines. No proof verification.
| Path under grh/src/Lib/ | Blob | Returned / selected |
|---|---|---|
| Weil/Fock/PolynomialVectors.lean |f9e3549bd687c5010525af5ee0031a2ff82e5afd|1–300 /156–198,200–220|
| Weil/Fock/OscillatorPair.lean|d53f5db7e3a2e3b2be2afcb537fd65a1d6af1dda|1–180 /71–101,116–147|
| DiscreteSeries/Holomorphic/ModelFunction.lean|890a28ac314236f7ee59815d88f36ae2b31680a8|1–300 /184–231,233–261|
| DiscreteSeries/Holomorphic/PeaksAwayFromCusp.lean|36ff48a8afb3a8bbfb0695a4175538148241e8b8|1–180 /59–164|
| General/LinearAlgebra/MatrixPolynomials.lean|2f0e209c8b98c04e29747646ab690aea146d99ca|1–225 /81–105,146–192|
| General/LinearAlgebra/TensorChains.lean|dc25395d60ce0e359e2c393d7ebd0044dca1052d|1–180 /39–55,105–151|

REJECT new native/default. Derived normalized squared monomial Gaussian modes q_m(r)=exp(-s)s^m/(πσ²m!), s=r²/σ², ∫q_m dA=1, E[r²]=(m+1)σ². m=1 peak σ, outer energy beyond2σ=5e^-4≈9.16% vs Gaussian e^-4≈1.83%. Nonnegative mixture preserves energy but lacks exact Airy zeros and algebraic tails, omits coherent interference. Ordinary measured radial PSF/LUT or authored Gaussian/ring mixture already stronger. Calculated only, no visual/hardware measurement.
