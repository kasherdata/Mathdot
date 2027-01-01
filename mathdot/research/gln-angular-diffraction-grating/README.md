# GLn r50 — angularly filtered diffraction (HOLD)
Pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 distinct selected modules1354 lines, canonical4252 unchanged. FejerKernels L37–48,60–64 Dirichlet squared magnitude, known coherent emitter physics. Normalized I_N=1/N+2/N² Σ_{m=1}^{N−1}(N−m) cos(2πmx). Independent uniform angular phase widths a,b multiply each term sinc(ma)sinc(mb). Tail bounded by sum 2(N−m)/N² min(1,1/(πma))min(1,1/(πmb)); adaptive K until ≤1/1024. 12288 cases N8/16/32/64, width log bands .0005–.01/.01–.05/.05–.3 uniform phase. Independent ordinary64-node per3 PDF segments Gauss agrees max6e−15. Broad N64 candidate avg32.28 harmonics,max47,RMS7.99e−5, no observed bound violations; ordinary Dirichlet point Gauss4/8/16 per segment RMS .01979/.00924/.002079 max .1601/.06656/.02631 (12/24/48 points). Narrow N64 candidate~62 terms, Gauss4 much better. Ordinary fixed source R16 LUT phase256×32 log widths16KiB at b=.1 N64 RMS.0002366,max.00220; at b=.01 max .03413,512×32 still .01519. Dynamic specialist holographic grating HOLD; spectral integration/slit envelope/angular nonlinearities/energy needed. Known physics, no GPU/visual claim or proof verification.
Paths relative GaussianModel/FiniteCovers:
Algebraicity/Noise/BoxesClassicalNoises.lean afc011e26cdad93ec9904a9e5e689c782971a599 1–120
Algebraicity/Noise/CellsProgressions.lean 3aef6360042eb77b1dc745e6972250a7917d7263 1–120
Algebraicity/Noise/ClassicalMarks.lean 58fc226e2e797c99c5ea86ba8cb93f6d85f6cb6c 1–104
Algebraicity/Noise/FiniteCarriers.lean 411a3a6a0a7aa40a1a7e522f7fbf6698440dab71 1–120
Algebraicity/Noise/FiniteModel.lean f8b77b8fdb248f5bc2e47ede7ab28f13313db956 1–120
Algebraicity/Noise/FiniteModelSums.lean 93414871dff2cf68d2a416445e7760e69cf1c868 1–114
Algebraicity/Noise/FiniteQuotients.lean c76e701b0980ae15c41bbf7cc84d45e8569fd5a9 1–120
Algebraicity/Noise/Shear.lean fa1cfeed732e917994ae77c9dbebabfb5148e6d8 1–120
Algebraicity/Noise/SylvesterRank.lean 7c713c4195760f8bbee0e3979d89b2b24d709b9a 1–120
Algebraicity/Noise/TwistsTranslates.lean bd0af8c3fff28e40257073e61b5470cbc7ef0f94 1–120
Algebraicity/NoiseCalculus/BoxLinearAlgebra.lean 4477b0938ec170200a53441f8c28a7f705949d88 1–83
IsolatedValues/Poles/Words/FejerKernels.lean 5b4fe343b5477503788b6d01c745afbb46dc6d49 1–93
