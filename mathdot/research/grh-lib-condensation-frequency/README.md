# GRH Lib: static condensation frequency certificate

8 additional original Lib modules, proposed126/495, 2,040 selected lines; pin72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/GLn/SchurModule/ prefix.

|Path|blob SHA1|selected lines|
|---|---|---|
|SchurOrthogonality.lean|189d6ec0745b4a5394d7129b4443baa8b9de2676|103–107,204–225,278–317|
|GramMatrix.lean|d9dc971d77fd7816278336c670a6de497d26ad82|63–100,101–166,224–265,274–330|
|Polarisation.lean|3b153c5ba2798c0523f92aaaf0f9f58bd964c53c|61–109,122–180|
|Basic.lean|f37a2980a73e5d457ae0089e7adf12c72f0bade3|63–106,113–176|
|LeadingRows.lean|889851d20114d3a740680d1a0e75c1932be52e79|106–162,203–235,236–277,288–330|
|MinorBasis.lean|21d6e63336d2f361619cf4148630cd7fa0b74b0c|69–143,149–179|
|TensorModel.lean|0862c005f3998836401fe7b52e26f32c9af4eb04|57–95,113–173|
|SchurMatrix.lean|2d3057e3ad9b30aa73a6567ef49e6dcd39ecde4b|79–179,215–265,273–330|

Schur complement source is an analogy; ordinary Guyan static condensation 1965 https://doi.org/10.2514/3.2874 already uses it. For symmetric linear elastic interior stiffness Kii SPD, block-diagonal mass Mii PSD, unforced interiors, harmonic boundary stiffness Sω=Kbb−ω²Mbb−Kbi(Kii−ω²Mii)^−1Kib. If η=ω²||Kii^-1/2 Mii Kii^-1/2||₂=ω²/ωmin²<1, ||Sω−(S0−ω²Mbb)||₂≤η/(1−η)||KbiKii^-1Kib||₂ (absolute, not relative to S0). Two springs k and central m, fixed one end, static k/2; exact dynamic k−k²/(2k−mω²), relative static error1.0101%,33.3333%,177.7778% at ω/ωmin .1,.5,.8. Calculated, not tested. Small-strain slow authored props only; no nonlinear motion/contact or changing K. Ordinary Craig–Bampton/modal reduction/factorized solve stronger. HOLD specialist.
