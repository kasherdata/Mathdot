# GRH round32 — gamma temporal filter
8 distinct 1956 selected lines proposed270/495. Tauberian L79–94 gamma moments mean u=n/H, variance u²/n; L240–248 Lipschitz bound. Calculated normalized causal convolution for Lipschitz history f, L E|v−u|≤L u/√n relative f(t−u), not current t. Mean lag .1s remains. n4 bound .05L vs EMA n1 .1L. Established cascaded lowpass |H(ω)|=(1+(ωu/n)²)^(-n/2). At2Hz EMA .622677/gamma4 .828409,5Hz .303314/.382525 (worse attenuation),12Hz .131478/.048238 (better), ordinary matched delay .2s box .756827/0/.126138. No blanket advantage; history jumps invalidate smooth bound, conventional lowpass and rejection stronger. HOLD source screening/calculation, no native/visual/proof claim.
lsernau/grh-lean pin72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/.
| Source | Blob | Returned | Key lines |
|---|---|---|---|
| Adelic/Adeles/SemilocalProducts.lean | 95563e6303e5da6a47a18745f008c25c43c2c6b9 | 1–250 | 97–144 |
| Adelic/Adeles/StrongApproximation.lean | 1d072d2a5502e56f589f128bab9765367215fd7c | 1–250 | 144–177,218–220 |
| Adelic/AutomorphicForms/BlockPeriods.lean | 6f3a29be9e12c8cf2f8042781e36d1041620e1f2 | 1–206 | 68–69,103–107 |
| Analytic/PrimeNumberTheorem/Tauberian.lean | 6548e074589ed4026af9465861d53ce2f28d6e82 | 1–250 | 79–94,217–248 |
| Analytic/Primes.lean | 5e3ea4b28b99d6a12754827f7686bd592de3f0bf | 1–250 | 174–176 |
| CM/FormalGroup/FormalParameter.lean | 24eb9778818f2e2c21722fb92110aa7029b86dfc | 1–250 | 96–137 |
| General/Geometry/GaloisCovers.lean | b38d3763232bf5af468c478da9935749b87690ab | 1–250 | 143–144,235–237 |
| Shimura/Uniformisation/AppellHumbert.lean | c10fafc2ed4f9a99876c18912d9ad631b593f46e | 1–250 | 52–54,88–111 |
