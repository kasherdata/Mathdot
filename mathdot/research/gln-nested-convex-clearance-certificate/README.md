# GLn collection: nested convex projection for local clearance correction

**Disposition: HOLD as ordinary offline QA only; REJECT as novel general solver.** Potentially relevant to outfit fitting where an explicitly validated local planar body patch defines convex exterior constraints; not the actual nonlinear cloth/skin collision problem. No engine edit, game image, runtime or GPU test.

## Primary source receipts

Pinned [constantterm/gln collection at 9924a353b78b2920c20fdf585ae0e302d6206451](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451). Selected six files under `AbcConjecture/Foundations/HadamardValuedLattices/` were read from that exact commit (519 returned lines total); these are in the ABC subcollection of the GLn repository, not evidence of a GLn theorem. None matches the six recent targeted GLn source-screen README file lists; earlier 4,302 selected-module inventory is unavailable for exact full deduplication. No canonical module count increment, proof verification, Lean replay or full theorem ingestion.

| File relative to common path | exact blob SHA1 | lines / transfer |
|---|---|---|
| CatInequalities/InductiveMean.lean | 1a1488806eb5e4336ed6d5e2bef20541c494baa3 | 1–114; 15–37 recursive geodesic mean with squared-error inequality; 92–110 averaged finite-group orbit bound, not deterministic sample/order guarantee |
| CatInequalities/Busemann.lean | 34130488ba68f837d00428d227ffc3d2ae0489a2 | 1–29; 16–26 geodesic concavity of Busemann limiting function |
| Barycenters/Barycenter.lean | 913248a2fd76c213f9ce3c02021442b48c33c10d | 1–69; 19–34 weighted squared-distance inequality and convex membership; 44–56 weighted Lipschitz |
| Barycenters/Minimizers.lean | 26a50b17364cd2b1b2b11f34093898a8ab19eea9 | 1–105; 13–37 strong geodesic convexity and approximate minimizer distance, 65–103 proper convex projection and sum objective |
| Barycenters/NearestPoint.lean | 1b9d2e61810fa7d4cfcd7e4a20e988837af190a1 | 1–129; 13–21 projection Pythagorean inequality, 58–64 nonexpansiveness, 76–96 nested convex projections |
| CatInequalities/Enflo.lean | 96926ebcdde67840c97553ef84bf97354f514125 | 1–73; 49–70 squared cube diagonals bounded by edge sum under Hadamard assumptions |

## Applied mathematical candidate

Let x = original point (set to 0 without loss of generality in test). Let full local feasible set F consist of unit-normal halfspaces A_i p >= b_i; let C omit some of those rows, so F subset C. p_C and p_F are the exact ordinary least-squared-displacement projections of x. Let q be any independently checked full-feasible point. The source-inspired Euclidean projection inequality gives

`||p_F-x||² >= ||p_C-x||² + ||p_F-p_C||².`

Apply the analogous inequality to q in F:

`||q-x||² >= ||p_F-x||² + ||q-p_F||².`

Thus even the sum of both squared errors is bounded by `D = ||q-x||² - ||p_C-x||²`. A full-feasible q can be returned with certified Euclidean error to the constrained optimum at most sqrt(D). p_C itself is **not** generally feasible. This is exactly the usual convex QP duality bound: if nonnegative multipliers lambda solve coarse KKT, extended by zero for omitted planes, then the lower bound is `L = 2 b^T lambda - ||A^T lambda||² = ||p_C||²`. For an approximate coarse solve use a genuinely feasible nonnegative multiplier, not the approximate primal objective as a lower bound. Ordinary duality is at least as general, including the tested coordinate sweep.

## Calculated original CPU evidence

Run `OPENBLAS_NUM_THREADS=1 python nested_projection.py` (NumPy), deterministic seed 20270101. Each of 800 independent tests has 8 unit normals uniformly parameterized in azimuth and polar-angle range up to .05/.2/.5/1.1 rad (200 each), right sides uniform −5 to +15 mm. All normals have positive z, so a feasible upward q can be constructed by the maximum remaining violation divided by its positive z coefficient. This is deliberately favorable synthetic local convex geometry, not authored garments. Compare exact 3D active-set oracle (enumerates <=3 linearly independent active planes, KKT/feasibility checked), coarse maximum-depth 1/2/4 row exact projections, and ordinary coordinate-dual 1/2 full sweeps. No timings or equal-work claims: different operation counts.

| Method | sqrt(gap) <=1 mm | RMS certificate (mm) | RMS q-to-exact (mm) |
|---|---:|---:|---:|
| deepest 1 plane | 568/800 | 7.822 | 3.925 |
| deepest 2 planes | 682/800 | 5.699 | 2.662 |
| deepest 4 planes | 775/800 | 2.473 | 1.087 |
| ordinary dual 1 sweep | 572/800 | 3.798 | 1.359 |
| ordinary dual 2 sweeps | 590/800 | 2.508 | 0.797 |

All 4,000 certificate checks against exact reference passed within 10 nm test tolerance; all 2,400 coarse geometric and ordinary dual certificate comparisons agree to <0.47 nm (sqrt near zero cancellation). This is observed float64 arithmetic, not a finite-precision rigorous directed-rounding guarantee. Strong ordinary alternative: adding the most violated plane to an exact restricted projection until it is full-feasible solved **all 800 cases exactly** to <10 nm, using only 1/2/3/4/5 selected planes in 562/172/55/10/1 cases, average 1.395. Thus ordinary active-set with full feasibility validation already wins the selected setting. No reason to implement a new solver. Source inequality may document an ordinary offline approximate-solver QA test if the true linearized objective is useful.

## Limitations and visible-value gate

Entire convex intersection and known outward direction are required. Actual body exterior is nonconvex (e.g. outside a sphere at its center has infinitely many projections), so selecting a local branch cannot establish global collision-free correction, layer order, intertriangle clearance, or preserved skin weights. Near-folds, opposite normals, changing pose and tangential slip can invalidate the planar feasible witness. If any normal has nonpositive dot with outward direction, do not construct q by this rule. Outward floating point slack and independently validated actual triangle intersections/pose coverage would be required. At 14 m, a 1 mm displacement is usually subpixel (~0.1 px at 1080p/40° vertical FOV); at 2 m ~0.74 px, so geometry-specific close-up and silhouette relevance must be evaluated. The large-angle 1.1 rad group had max certificate 29.74 mm with deepest four; rejecting outside tolerance is necessary. Positive curvature of SO(3) rotations invalidates Hadamard inequalities in the source; the recursive/orbit/barycentric lemmas are not a quaternion averaging proof. Ordinary exact active set and QP dual residual preferred. No graphics fidelity or FPS improvement established.

Coordinator independently ran the archived NumPy script: results were byte-identical. No rendered claim.
