# GRH Lib gamma extinction transmission
8 more dedicated paths proposed158/495,1804 selected lines at pin72fead102f663d5c7a407964a13dc0cf9d977207. Derived usual ensemble transmission for per-ray homogeneous X~Gamma(k,θ): T(d)=(1+θd)^-k. Calculated μ=1/m CV=1,d=2m,T=1/3 vs mean-density Beer .135335; equal mean and variance binary X=0 or2/m equally yields .509158, gamma miss .175825 (34.5%). Mean/variance not sufficient, path correlation/visibility/multiple scattering matter. Ordinary rendering prior art Bitterli et al. 2018, [author PDF](https://cs.dartmouth.edu/~wjarosz/publications/bitterli18framework-small.pdf) gamma model/equation36; sampled/prefiltered transmission LUT for arbitrary distributions. HOLD conditional authored statistical option, no performance/render claim.
Paths under grh/src/Lib/:
```
SiegelWeil/Tower/FunctionalEquation.lean|60382061fd97d024997d9ea6905e1ca89243ee8c|1–180,41–79,86–151
SiegelWeil/Tower/LargeSideConstantTerm.lean|87a45f99885fcdef1bfab2ef46fdb0166fe42d5f|1–330,74–91,140–180,214–273,274–318
SiegelWeil/Tower/LineTerms.lean|01a30f5a452499bc6a9becb9b86fd2ddce9fc53a|1–330,65–101,141–180,231–275,286–330
SiegelWeil/Tower/LineGaussSums.lean|71f04e5cddbb2b5ba82f17b83112dd9357b0146b|1–180,75–97,115–152,153–180
SiegelWeil/Tower/FiniteTateIntegral.lean|ca3239803336d75d3a686734df8a6fe12528ed5f|1–180,52–122,133–180
SiegelWeil/Tower/TestVector.lean|179cbf632efb40afc9d0a27c16a23dde1bc3575b|1–330,57–85,152–182,216–262
SiegelWeil/Tower/ConstantTerm.lean|e81e0c5d5a7ced273f18ea0ca697434ffab062be|1–180,72–137,138–180
SiegelWeil/Tower/PrincipalIdeles.lean|cc0472c1c0c78ae77eb9edaf4d6c7136b959fa2a|1–94,45–92
```
