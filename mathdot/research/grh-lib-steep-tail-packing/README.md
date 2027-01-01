# GRH Lib: steep-tail packing (round 34)
Source screened, not proof verified: lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/. 8 distinct, 1999 lines, cumulative286/495. L1–250 (first ends249); relevant anchors:
- General/Analysis/MeanValueAndTaylor.lean d3629191cce9949388df81112b0d49f439749a08 L42–70,103–174
- General/Analysis/FourierTransforms.lean 14c98f00adbf9a8e80bf32c6fea21272adbb613c L125–166
- General/Analysis/PackingAndSobolev.lean e1190c8584d5ac25aa3c525b4b13dfa9a66fd82d L38–107,119–151
- Cyclotomic/Voronoi.lean 14e47629ca83dd3f8c52eb559a7fb82424a97885 L44–99,209–236
- Analytic/QuadraticTwist.lean 6c26399571ac6b026c5bb144e65951bdaf20f796 L61–141
- CM/Sigma/Basic.lean 7ae949de53cd6ef2b9452e9cec982972f726df45 L77–141
- Cohomology/Hodge/DepthVanishing.lean 7f0e99b7892946b7b6884de9e950374a00ceedca L67–109
- Adelic/QuotientMeasure/IwasawaUnfolding.lean d44010b0e46411886d722ada5612f8e10e26c706 L50–108,127–170

Packing L60–67: positive authored inverse power r^-a, min separation m, distances≥R, a>3. Bound (1+2R/m)^3[a/(a−3)]R^-a. Calculated 65³ spacing1 grid nine cases a4/6/8,R4/8/16, no bound misses. a6,R8 actual .0082643293 vs count×R^-a 1.03958893, dyadic shell .06437835, packing .03748322 (4.54× actual). Wins 8/9 vs dyadic, loses a4,R16 2.19342 vs1.96206. Inverse-square a2 not admissible. Ordinary finite scene BVH/cluster bounds, finite cutoff, finer shells or lattice sums stronger. HOLD custom steep separated kernels only; no GPU/visible claim.
