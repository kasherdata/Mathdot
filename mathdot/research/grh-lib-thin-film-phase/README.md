# GRH source screen: thin-film thickness phase averaging

Eight distinct dedicated source paths, proposed 182/495, 1728 selected returned lines. Source screen, not proof verification. Arithmetic phase averaging motivates an independent first-harmonic optical illustration: for fixed wavelength/incidence R=A+B cos(k*t+phase), k=4*pi*n*cos(theta_t)/lambda; averaging requires the thickness fluctuation characteristic function, not the cosine at mean thickness. For lambda=550nm, n=1.5, normal incidence and sigma=50nm, k=.03427192rad/nm, k*sigma=1.713596. Gaussian multiplier exp(-k²*sigma²/2)=.230338, uniform halfwidth sqrt(3)*sigma gives sinc(k*a)=.0581824, symmetric binary gives cos(k*sigma)=-.142315. Same mean/variance but different color/phase; Gaussian negative thickness tail requires adequate positivity or truncation/refitting. Ordinary established thin-film BRDF and spectral preintegration are stronger: Belcour & Barla 2017, https://doi.org/10.1145/3072959.3073620, https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html. Specialist authored oil/oxidized metal/decorative coating candidate only. Reject mixed angles or multilayers, higher harmonics/polarization or unmodeled clipping; ordinary prefiltered reflectance first. Calculated values, no shader/visual/hardware test. HOLD known method.

Exact public pin 72fead102f663d5c7a407964a13dc0cf9d977207; prefix grh/src/Lib/.
```
SiegelWeil/OneVector/ClassGaussSums.lean a03eff803cc20ec523e109321cb053a79c74e2fd L1–256,122–180,201–232
SiegelWeil/OneVector/FinitePlaceDensity.lean 043d73c31cac68442f457baacde76084d9955b6a L1–180,97–153,154–180
SiegelWeil/OneVector/ResidueClasses.lean 7a72cd7414bf36a278bf1651bd64352544249a99 L1–92,27–62,65–90
SiegelWeil/OneVector/SiegelClassSum.lean 34bf8d4e382d5a35ff24bd7f86c498137a6ffb36 L1–330,70–168,169–208,214–261,274–330
SiegelWeil/NeighbourLattices.lean 003e7e30b878a8b82e9c80e2c2c298e857799598 L1–180,92–145,146–180
SiegelWeil/Mass.lean 86fd5352a6325c4369ec72f6275674950a0a9865 L1–330,59–106,181–228,229–265,301–330
SiegelWeil/Reproduction.lean e59db031ab190fc0cd97d42bc971e6e8eaae02ea L1–180,64–114,115–169
SiegelWeil/Formula/WeilRange.lean 6fdb58c8aff32f5fc65eff4b7ed60908da67d902 L1–180,71–126,127–180
```
