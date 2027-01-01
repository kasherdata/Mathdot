# GRH Lib: translation history filtering loss (round44)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct1999 nontrailing L1–250 (Completion249), cumulative366/495.
- PadicComparison/ToricTower.lean 7f238ae9e7710590ebd55c3b4e4b89b2fc275d3a L196–229
- PadicComparison/Completion.lean 39d3bed9bb65b2ee6ca08a9338991e7e9a774af8 L72–125,220–245
- PadicComparison/CrystallineFrobenius.lean 88e9b5a1dbeb92a58d3144648b52cf6e118b48b6 L97–138,177–212
- PadicComparison/Crystalline/ComparisonMap.lean a49d2b7fef2bee270dd204c5f60917859dbbaa38 L110–130,193–232
- PadicHodge/TateSen.lean 5dffefac09f99b2c2a366f27aa16e9e26fe4ace0 L79–108
- PadicHodge/Characters.lean 0d4cdd68558a2c249538afc97af87947ebf700fa L134–160,205–239
- PadicHodge/ArtinSchreierSequence.lean c3c0789f40f18bb08f7464fc70757180a9197f5d L64–95,151–217
- PadicHodge/BlochKato.lean eb1273af819c22f0e3673aca0eb0c02ad849e6f5 L81–116,168–245

ToricTower exact powers shift vs ordinary repeated bilinear not group action. Periodic256 samples modes4/32/64 and mix .5sin4+.3sin32+.2sin96, per-frame .1/.25/.5 texels600 frames×12=1,843,200 calculated resampled values, analytic Fourier reference. Mode32 .25 shift frame120 repeated retained .000929 RMS amplitude, error .70672; direct original integral 30texels ~3e−15. frame121 repeated .706747 vs direct ordinary bilinear .040326; mixed frame121 .25748 vs direct .065954; mode4 .25 frame120 10.3% contrast loss amplitude.89723. Multiplier H=(1−v)+v exp(−iω) |H|<1 nonzero mode and subtexel v. Ordinary UV scroll/source sample avoids repeated filter; analytic FFT exact for bandlimited authored fields, mip/EWA for footprint. REJECT new general, HOLD authors uniform shift only (not evolving fluids: ordinary BFECC/MacCormack/conservative advection comparator). No GPU/visible/proof claim.
