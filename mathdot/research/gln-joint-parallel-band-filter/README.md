# GLn: joint filtering animated parallel procedural bands (round46)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1230 lines, canonical4252 unchanged; previous receipts excluded.
- HodgeSign/LimitSign.lean a202f58a0ffe0fa653ba1b93fe569bef5303f661 L1–120
- HodgeSign/Real.lean 8c02710cc9915f4336c156cda78a9cb3d05ac522 L1–42
- HodgeSign/Toric.lean bc896e87ec21430634dac7701d745aed0cc30030 L1–120
- IntersectionNumbers/Corrections.lean 121dc0a166437517662729892679d591f4d98668 L1–66
- IntersectionNumbers/CuspidalTests.lean 8dd89e521b2258e23d00956b6978941a04100ef1 L1–120
- IntersectionNumbers/CycleProducts.lean 8c3246748f5c829cb9d71b728c5cca7ab9f78140 L1–120
- IntersectionNumbers/OnePosition.lean 7805bba263bf94b02912f17837d37f584416ab88 L1–120
- IntersectionNumbers/Sums.lean a9f4c3120b8db40221b4060ab9caa6d17ba99088 L1–120
- LocalCalculus/Presentations.lean c86f11fe22d19b2be1fffc55ab960c29bfb51c78 L1–64
- Polarisation/DeepRelation.lean e8bac1d3999e6462bdf0f9d30a37239870e6f7bb L1–120
- Polarisation/FixedData.lean 133e8a725eee4cd8b89bba4cd58d9ba2d48a2da2 L1–98
- Polarisation/PolarisationRelation.lean e93c92f799c9e9ab9d43a6e3cf10bb256578db9d L1–120

CycleProducts L17–27, Sums L9–29 inspire joint mean E[T1T2], T=max(1−|n·p−c|/w,0) vs wrong separate E[T1]E[T2]. Parallel square projection PDF piecewise affine, tents product piecewise quadratic; two-point Gauss exact per common interval. Near-parallel approximate second n→first with bound E[T1]||n2−n1||/(√2 w2), accept≤1/255 else exact 2D polygon degree2 quadrature. 10240 seeded cases2048 each angular ranges±0,.005,.02,.1,.3 rad, center±.8,width.025–.5px, independent exact polygon reference. Parallel RMS1.57e−17 vs separate .033873 (470 false overlaps>1/255,523/2048 errors>8/255),4² .007091,8² .001525. Mean2.51 quadrature eval vs6.47 exact polygon+clip (not timing). Guard admits2048/1816/1173/553/289, truly nonzero overlap admitted1095/930/555/206/91, zero observed bound misses. Hybrid max-group RMS5.8e−5,max accepted .001312. HOLD animated parallel authored masks only when baking combined impossible; ordinary combined mip/exact 2D clip stronger general. No native/GPU/visible/proof claim.
