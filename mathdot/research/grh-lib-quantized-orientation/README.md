# GRH Lib: quantized orientation exactness (round 24)
+8 distinct modules, proposed206/495, 2040 selected lines. Source screening, not proof verification. Exact pin72fead102f663d5c7a407964a13dc0cf9d977207; path prefix grh/src/Lib/General/Algebra/.
```
BlockFittingBound.lean 611a2ac71b6ea9598489cbd06d0046d3f3630dc5 L1–180,36–89,105–156,157–180
FittingIdealsAndLengths.lean ba48fcca3e32d28e599b80b3ecd154c71589a634 L1–330,79–120,140–169,241–277,298–330
CartanMap.lean 1c51beeea8ce649f8119ca50933ff9a8f411c810 L1–180,54–89,90–163,164–180
PerfectAlgebras.lean 8e22c18d0dd95a2b42d6698142fd9ee9dc8db958 L1–330,48–91,136–179,244–289,299–330
AdicCompletion.lean 6e4f2377ceab92d13bfc829a509b3ce9c51c7459 L1–330,89–167,174–214,215–279
LevelModulus.lean 6a62477b0c87a7f5ae024649ba732952d9dede0a L1–180,59–125,126–162,163–180
LongExactSequences.lean 7e9ad5a1bedc2efbeca417dc06f57829c8a13565 L1–330,50–101,140–178,182–207,234–330
CohomologyBaseChange.lean 1e790537bbf050c64f5572311bff7dd9688b6352 L1–180,62–108,119–159,160–180
```
Exact integer vs floating distinction, determinant sign on quantized mesh. For 3x3 differences bounded M, B=6M³. Chinese remainder product P>2B recovers signed determinant uniquely. Nonzero residue implies nonzero but not sign; zero residue alone not degeneracy. Calculated 16-bit B=1688772552032250, direct signed int64 sufficient; 21-bit B=55340153056329203706, 24-bit B=28334193830668592480250, 66/75 magnitude bits. Three coprime ~31-bit primes suffice but ordinary int128 or adaptive robust orientation stronger CPU baseline, GPU multiplication cost unmeasured. Does not certify original unsnapped geometry or conditioning. REJECT novel engine optimization; retain offline numerical QA knowledge. No native/visual test.
