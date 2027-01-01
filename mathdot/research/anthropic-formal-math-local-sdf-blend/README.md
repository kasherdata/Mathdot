# Anthropic formal-math round2: local implicit-surface blending
Same official pin anthropics/formal-math 6bb031d7ecd6f25331359cd20e5d4333f389da9b (actual repository [anthropics/formal-math](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b)). 12 nonoverlapping exact paths,1080 returned selected lines; cumulative20/6480 targeted across these two rounds only. No proof validation. Exact path prefixes:
- 3sum-apsp/ThreeSumApsp/Sec1/MonoConvolution.lean 5318943cfc03eca047557cbaf3d525ff6db8e2cd L22–34
- 3sum-apsp/ThreeSumApsp/Sec2/Tiling/Definitions.lean e21586ab1c691aab7dd4a2d8ab1402889349b554 L26–106
- 3sum-apsp/ThreeSumApsp/Sec2/Tiling.lean 31d602d40389ba56fcaf609fbef5adceb089e2a1 L14–28,39–103
- 3sum-apsp/ThreeSumApsp/Sec2/Orders.lean 6969770c7681b1ae81e32dfe52a397cd65edb058 L18–34,45–108
- 3sum-apsp/ThreeSumApsp/Sec2/Levels.lean 5f406ab9de534b6019ddaf231b0535462ea71a9a L13–29,43–105
- 3sum-apsp/ThreeSumApsp/Sec2/Lemma9.lean 94dc7514c09ed6dbfa55078ebf077132c6e61729 L12–31,42–71,91–107
- lattices/proof/QL/Analysis/Calculus/LogSumExp.lean 418dc4302e5e8b61f50c1321b2ce17b684651c4a L22–35,49–81,101–110
- lattices/proof/QL/Analysis/Distort/Ratio.lean 8f509c72834c134bb7e9e28f83a150cb25af4b12 L21–57
- lattices/proof/QL/Analysis/Operator/Compress.lean e806477c1afcf50d5f108a7ed07d2d9272c2e6e9 L24–53
- lattices/proof/QL/Analysis/Polygon/Majorant.lean d36c48b12526cdad213ceac2c227307486ab07f4 L30–72
- lattices/proof/QL/Analysis/Metric/Packing.lean 3defcb32b44eb38c0d0db3709ad9d10c410cb51f L21–45
- lattices/proof/QL/LinAlg/Euclid/Stretch.lean 9dfe3c86f6cede7f175dce8242a9a9a62e7ae648 L26–57,65–96

Ordinary compact polynomial smin [Graphics Codex](https://graphicscodex.com/app/_rn_rayMrch.xml.html) vs established log-sum-exp smooth minimum [Madan/Levin](https://www.dgp.toronto.edu/projects/smooth-distances/). Unit circles centers ±s/2 s1.2,1.95,2.3,3.0,512² centers on[-3,3]² dx .01171875R,1,048,576 total calculated. Hard min m, compact m−k[max(k−|a−b|,0)/k]²/4 k=.25R, LSE m−τlog1p(exp(−|a−b|/τ)),τ=k/(4ln2)=.09016844R, matched equal-distance depression. Hard counts39224/45628/45732/45744, compact39384/45856/45732/45744, LSE39424/45916/45752/45744. LSE vs compact differs40/60/20/0 pixels, adds outside intended band12/20/20/0 vs compact0. Off-band max ≤.00546643R (.467px), observed.00546618R. LSE area increase vs hard .510%/.631%/.0437%/0; compact .408%/.500%/0/0. Duplicate primitives2,4,8,16 radial inflation .0625,.125,.1875,.25R and area +12.89%,26.56%,41.02%,56.25%; naive repeated compact also not idempotent so dedup. REJECT general local blend replacement; ordinary compact or established authored many-way LSE preferable, no collision/visual/native/GPU proof.
