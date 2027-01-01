# GRH source screen: near-reversal strand frame diagnostic

8 distinct GRH paths, proposed198/495 from190,1842 selected returned lines. Source screening, not proof verification. Source quasi-reflection motivates independent Euclidean shortest-arc rotation H(v)H(n0) with v=(n0+n1)/|n0+n1|, H(a)=I-2aa^T. For t0 perpendicular to unit n0 and n1 not antipodal, t1=t0-(t0.n1)(n0+n1)/(1+n0.n1). Ordinary known formula. Stable denominator via |n0+n1|²/2 avoids subtraction but not ill-conditioning. Calculated n0=(0,0,1), n1=(sin d,0,-cos d), alternative n1'=(0,sin d,-cos d), d=.1 degree, direction discrepancy .002468, tangent starting (1,0,0) outputs (-cos d,0,-sin d) and (1,0,0), ~179.9 degree difference. Cannot recover missing path or twist at exact antipode. Ordinary rotation-minimizing frames and sampled trajectory or authored twist guide stronger; Wang et al 2008 https://doi.org/10.1145/1330511.1330513 double reflection (trajectory chord based) distinct from shortest-arc factorization. HOLD as quality diagnostic, no novel rig/render method, native or GPU test.

Exact pin72fead102f663d5c7a407964a13dc0cf9d977207, prefix grh/src/Lib/.
```
Adelic/Witt/WittTheorem.lean 202560583b36fdfbed065ef7de81ac20a44feea4 L1–330,83–120,192–207,208–294
Adelic/Witt/SmoothWitt.lean b649fb818f6d92a7d27cad6609c41bfc54e8df9b L1–111,31–47,48–86,87–110
Adelic/Witt/IwasawaDecomposition.lean 5d19000318957195c1d4176e2bc9d351f25639e8 L1–330,108–173,174–209,210–318
Adelic/Unitary/GramMatrix.lean 992224f113789b34e8e7fa7a99c067c5469a284d L1–140,77–106,107–139
Adelic/Unitary/RationalPoints.lean f9879a927dd7582c1cf6025557033ebe63201cfd L1–241,47–108,180–221
Adelic/Unitary/WeakApproximation.lean 592a8cc563c8904f5142fc6eb25f0d6333f18cbf L1–330,127–172,183–221,222–315
Adelic/Unitary/ComponentsAndBlockSums.lean b203428f2597d2864f6ea118defca93a979a4264 L1–180,94–152,153–180
Adelic/Unitary/Defs.lean a1ae2030f34ca0dc697a4c7f21259a7710c06682 L1–180,57–112,113–176
```
