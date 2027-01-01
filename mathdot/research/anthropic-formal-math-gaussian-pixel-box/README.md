# Anthropic formal-math r9 — conditional Gaussian pixel coverage (HOLD)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b.12 new source bodies1132 lines,104/6480. Normal L50–74 convolution and covariance for ordinary EWA, Cdf and Posterior completing square standard exact Gaussian box integral. 4×1024 random projected splats σmajor log .6–2.4/.06–.45/.6–2.4/1–4 px, anisotropy1–2/1–2/3–12/16–48, random angle, amplitude.4–.9, center ±1.2min(major,1.5). seed0xa0b9c711 LCG1664525+1013904223, draws major,ratio,angle,amp,cx,cy. Cov Rdiag(major²,minor²)Rᵀ choose larger marginal σx, ρ=cxy/(σxσy), d=√det/(σxσy), A=max(−9,(−.5−cx)/σx), B=min(9,(.5−cx)/σx), l=(−.5−cy)/σy,h=(.5−cy)/σy. Alpha=amp*2π√det ∫A^B φ(t)[Φ((h−ρt)/d)−Φ((l−ρt)/d)]dt. Split at (e+k*d)/ρ for e∈{l,h},k∈{−4,0,4} plus −4,0,4. A&S erf coefficients .3275911,1.061405429,−1.453152027,1.421413741,−.284496736,.254829592; separate CDF approximation error6.969e−8 20,001 x∈[0,9], bound alpha<1.3e−5. Ref split64 vs32 quadrature max7.77e−16 only same CDF approximation. Ordinary matched EWA cov+I/12 with determinant amplitude,4/8² taps, ordinary conditional8 unsplit. Display 255*sRGB((.08+1.12alpha)/(1+.08+1.12alpha)). Calculated RMS codes EWA .278/5.808/2.438/2.613;4² .189/1.941/.866/2.637;8² .0469/.2074/.1611/.4807;conditional8 .0000000374/.2694/.000991/.02590;split4 .0000364/.007042/.000992/.000891 at mean6.20/12.67/8.52/7.96 nodes. EWA >1code21/931/527/443, split4 zero max .000625/.02060/.01208/.00960. 2 CDF+pdf/node vs EWA one exp; HOLD only explicitly authored Gaussian tiny/high anisotropy where box target intended; kernel differs, no runtime/GPU/visual claim or theorem verification.
Paths relative lattices/proof/QL/Gauss/Continuous:
Basic.lean 0725bc067e4900a11468c4da85e604be36e923d5 L32–39,78–86
Cdf.lean 8a9061a4f15442273b9fd0b58eb16f1aeca94429 L28–35,43–64
Coord.lean 1ac932d994c0a8939a77458bdeecf49801ccbd18 L24–28,60–77
Density.lean 71aa0fb37e8f92f1d309d3de025816b132c86b47 L29–43,71–84
Hermite.lean a039af2252252b6a816dde5738dfb4e4bff5f1af L40–49,69–87
Line.lean 64b40e3b584d81e284f1782ff407f671b1e2ba52 L22–54
Moments.lean ae38069738926a54731bbea7c6783ce3ddbedae5 L35–48
Norm.lean 203a50e4cae498f08e5f994d65bd37f3e7faf729 L29–45,63–83
Normal.lean 6fc463d8fe641a014a056703f29ac228aaf6ade0 L50–74
Perturb.lean 8d64ff350d2e2ea84a9893d76a08a8aebb1a738f L32–67
Posterior.lean f3b24f059f79ecaa74174bbd3dd56be779198bff L28–37,59–70
Tail.lean ceefe8f38505e72faad2e4a3592b2659950c1d18 L24–43
