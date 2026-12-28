# Analytic local phase footprint for authored periodic materials

Run `node benchmark.js`; independent high-order numerical reference and output in results.json. Research only, no renderer integration.

For an authored sinusoidal pattern with phase P(u,v)=c+xu+yv+(au²+2buv+dv²)/2 on the normalized screen-space pixel square, integrate each subcell's affine phase exactly: cos(P(center))*sinc(gx/(2n))*sinc(gy/(2n)) on an n×n subdivision. For affine P this is exactly the box-filtered value using a single phase and analytic gradient. For quadratic P, the cosine Lipschitz inequality gives an error bound in ideal arithmetic: (|a|+|d|)/(24 n²)+|b|/(16 n²). It uses the mean squared local offset and mean absolute mixed product, not a fitted acceptance rule. The same argument applies with certified absolute Hessian component bounds over each cell, not just sampled curvature. There is no claim of new Fourier theory.

Two disjoint seeds, 1,200 queries each (25 groups, 48 per group), random phase rotations and frequencies from roughly 1.4–117 radians across a pixel. Independent 64×64 versus 96×96 Gauss-Legendre reference maximum difference <7e-15 in these fixtures. 7,200 bound checks across n=1,2,4: no violation to 2e-12 comparison tolerance. The affine one-cell maximum error <6e-15. Held-out cosine RMS in curvature groups 0/.8/4/16/48:
- 16 ordinary midpoint samples: .15565/.14424/.18903/.14249/.14568.
- 16 Gaussian point samples: .12595/.15700/.16040/.16745/.18068.
- 16 local analytic subcells: 7.60e-16/.000412/.002500/.005842/.011420.
- 4 local analytic subcells: 7.45e-16/.001731/.010111/.024319/.056086.
- 1 local analytic subcell: 7.61e-16/.006500/.040029/.117996/.206516.

The one-cell method can be much worse with strong phase curvature; select only with an authored affine phase or an independently known second derivative bound, not by fitting scores. Analytic subcells cost extra sinc/gradient calculations, hence equal center evaluations are NOT equal time. No measured shader performance, arbitrary ramps/noise, discontinuities, nonlinear texture mappings, GPU, or temporal acceptance. Explicitly scoped to authored periodic patterns (fabric ribs, ornament, fine stone carving, etc.). Source inspiration for texture footprints: Paul Heckbert, Fundamentals of Texture Mapping and Image Warping, UC Berkeley 1989, https://www2.eecs.berkeley.edu/Pubs/TechRpts/1989/5504.html . Independent elementary Fourier/phase calculation; not a claim of novelty.

A separate warmed Node timing harness (`node timing.js`, 25,000 mixed cases, discard first two of nine runs, median of seven) measured 29.10ms midpoint16, 41.95ms Gaussian16, 43.72ms analytic16, 11.89ms analytic4 and 3.45ms analytic1 in one CPU run with concurrent work. The four-cell method preserves substantial accuracy gains while being faster in this small benchmark; timing is not controlled GPU or engine performance, and implementations have different JS loop/iterator overhead.

Independent moving-footprint follow-up (`node motion.js`): 200 paths, 32 frames each, 6,400 frames and 6,200 temporal differences. 64²/96² reference discrepancy at most 6.13e-12. Adjacent-frame residual RMS of four analytic cells vs 16 midpoint samples in curvature groups 0/.8/4/16/48: 6.75e-16/.000553/.002125/.008050/.013064 vs .081599/.104466/.218112/.161990/.217246. This measures numerical temporal error for translated quadratic phase fields, not actual output image shimmer, real scene motion, or GPU behavior.
