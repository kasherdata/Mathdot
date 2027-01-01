# GRH Lib: box density stamping prefix sums (round40)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct 1818 nontrailing lines, six L1–250, CoefficientInclusion104, CoefficientRings214. Cumulative334/495.
- General/Groups/ProfiniteCharacters.lean 8af1407dfd447ff69624e6be163d1742070c959e L61–94,120–167
- General/Groups/CongruenceSubgroups.lean c309bcaa89bd4e0dfcfc64270f33a3350077d56f L40–58,155–175
- General/NumberTheory/CoefficientInclusion.lean 6122b0af21f3519b42547c3d1a64b5dd76d293fa L46–87
- General/NumberTheory/CoefficientRings.lean 1d4390605bbf0673d8a0e2e3223e6192770f028d L42–105,133–165
- Weil/DualPair/GaloisLaw.lean 699b96aabaf3b7c688545f6a6a636e132dd0220b L57–105,171–179
- Shimura/TraceFormula/MarkedDefiniteSums.lean b84878841f267d512a4675980ab591eb16a209b6 L57–96,195–245
- LocalGL/Green/CuspidalFunctions.lean 33e3b10ed6f568614c5d1304384951014df74581 L62–107,144–198
- LocalGL/Green/LabelCharacters.lean 17ed279dc4112ab3bebfe93bb575e7af7d9af565 L49–58,116–158

Conventional 3D difference grid (8 signed corners plus 3 prefix scans), analogous abstract Möbius inversion, ordinary direct axis-aligned voxel scatter. Calculated64³ grid500 seeded integer-aligned boxes, size ranges1–4/8–16/16–24/24–48. Theoretical direct adds7700/886891/4039282/22374025 vs778144 fixed scans+corners (excludes clears/atomics/dispatch/memory). F64 max9.31e−9 in largest. Stress .001–.01 density mixed with1e5 F32 negative7006 spurious zero leakage2544, RMS.30737 max1.571, sparse smallest leaks125997. Bounded .01–1 largest F32 RMS9.08e−6 max7.52e−5. Fixed-point×1000 int32 exact chosen decimal weights max500k counts, zero discrepancies on3×64³ direct integer comparisons. HOLD dense large authored AABB constant regions and validated quantization/fallback for sparse stamps, ordinary known algorithm. No smooth arbitrary volumes, scattering, native/GPU/visual or proof claim.
