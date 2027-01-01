# GRH r52 — affine periodic stripe box filter (HOLD)
Pin lsernau/grh-lean 72fead102f663d5c7a407964a13dc0cf9d977207. 8 distinct selected modules1929 lines,430/495. Stickelberger L45–73 floor/fract periodic cancellation motivates ordinary exact affine binary stripe integration over pixel rectangle. Duty d, phase c+A*u+B*v, u,v∈[-.5,.5], A≥B>0. Reference exact interval CDF per stripe. Mean d+4-corner second periodic primitive difference/(AB); H(f)=.5(1−d)f(f−d) for f≤d, else .5d(f−d)(1−f). FP32 naive loses narrow. Hybrid exact local CDF A+B≤1; certified mean if d(1−d)/A≤1/1024; 1D exact box if B/(4A)≤1/1024; else FP32 H. Seed4ab2c831 LCG1664525+1013904223,4096 random F32 c,d,A,B; d=.025+.95u, logA bands [−6,−3],[−3,0],[0,1.8],[1.8,3], B=A10^(−6+6u). Hybrid RMS1.05e−10/1.14e−8/2.96e−5/1.15e−4, max3.36e−9/9.85e−8/.0004801/.000715, no >1/255. Ordinary16×16 taps RMS .000257/.007748/.06671/.07363; ordinary fwidth-style 1D A+B .002834/.01406/.008971/.0003234. Naive F32 H .466/.188/.000254/.00000255. Adversarial12288 edge-focused seed065da343 c=fract((i even?d:0)+A*(u−.5)), logA [−8,−5],[−5,−3],[−3,0]: hybrid max9.64e−8/9.56e−8/4.02e−7. No observed approximation bound violations tol1e−6, not round-directed proof. Ordinary analytic reference exact, baked anisotropic stronger static; conditional smooth affine procedural only, no GPU/rendered result/novelty/proof verification.
Pinned paths grh/src/Lib:
PadicComparison/HodgeTate/GaloisWeight.lean f9db326b60e3192529c87693c88ffec38df7307b L56–99,134–175
PadicComparison/HodgeTate/ExtCocycles.lean 69f40b613669328cb757e1c883db0658e32330b2 L118–161,208–236
PadicHodge/Crystalline/HodgeTateJumps.lean 36c6b789f356ca4245eb58f1468e944b638ded12 L80–126,149–211
PadicHodge/Crystalline/HodgeTateForms.lean cf4e85d2e0619442c6fd2442270823c1d79430b5 L42–45,107–152,164–180
Cohomology/TorsionTheories.lean f6031c12db9a91dcafbf2be763a5f363e91e8b16 L89–133,215–250
PadicComparison/Descent/TestCategory.lean dc7579514b393a492316ae5bfdc00d679a70dded L58–75,125–188,207–231
Cohomology/WoodsHole.lean 18390b199ffe4fdef3d2a9ece643f63c0cf6f82d L85–102,140–214
Cyclotomic/Stickelberger.lean d3773cee2d019e12441300f41ab1330c2155fdcf L45–73
