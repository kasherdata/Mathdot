# Exact projected orientation over a convex blend of three poses

Research only; no engine changes. Original synthetic fixtures.

## Use and scope

A mesh importer or offline rig/morph validation tool could inspect a triangle across **three authored states** under convex weights (nonnegative, sum 1). Project all three states onto one explicitly chosen, fixed, consistently oriented local 2D tangent basis. At each state use the two projected edge vectors from the corresponding first vertex. Blending per-vertex positions linearly blends the edge vectors. Certify strictly positive signed double area over the entire triangular weight domain, or return a specific rational violating weight. This is a useful offline detector for foldovers hidden between authored shapes, including cases invisible to all pairwise blend checks. It is a local fixed-projection test, not skinning, continuous 3D normal rotation, morph extrapolation, arbitrary independent weight-box combinations, whole-mesh self-intersection detection or global orientation/injectivity certification. Use the test only where the fixed tangent projection and convex weight envelope have an authored semantic purpose (e.g. constrained corrective blends).

## Primary source and transfer

A. Johnen, J.-F. Remacle, C. Geuzaine, *Geometrical validity of curvilinear finite elements*, Journal of Computational Physics 233 (2013), 359–372. [DOI 10.1016/j.jcp.2012.08.051](https://doi.org/10.1016/j.jcp.2012.08.051); [authors' preprint PDF](https://gmsh.info/doc/preprints/gmsh_curved2_preprint.pdf); [university record](https://orbi.uliege.be/handle/2268/128340). Their Bernstein positivity/boundedness idea checks determinant validity over curvilinear element parameter domains. Here the determinant concerns *morph weights*, not element spatial coordinates. We use a coefficient-sign fast acceptance gate and a closed exact quadratic extremum fallback rather than arbitrary-degree subdivision. Classical convex optimization and polynomial determinant identities, not claimed novel in the literature.

## Mathematical certificate

Let the three pairs of 2D edges be (E_i,F_i), with i=0,1,2. The determinant at barycentric weights w is

    Q(w) = det(sum_i w_i E_i, sum_i w_i F_i)
         = sum_i v_i w_i^2 + sum_(i<j) n_ij w_i w_j
    v_i = det(E_i,F_i)
    n_ij = det(E_i,F_j) + det(E_j,F_i).

- Reject immediately if any v_i <= 0; that authored endpoint is a witness. If all v_i and all n_ij are strictly positive, accept: all barycentric products are nonnegative and some w_i > 0.
- Otherwise check the three edges. On edge (i,j), set w_j=t and w_i=1-t. Set A=v_i+v_j-n_ij, B=n_ij-2v_i, C=v_i. The quadratic has an interior minimum only if A>0 and 0< -B <2A. Its sign there is the sign of 4AC-B^2. If nonpositive, a rational weight witness is (2A+B,-B) placed in coordinates (i,j), normalized by 2A.
- For the interior set w=(1-s-t,s,t) and expand q(s,t)=a s^2+b st+c t^2+d s+e t+f. Coefficients are a=v_0+v_1-n_01, c=v_0+v_2-n_02, b=2v_0-n_01-n_02+n_12, d=n_01-2v_0, e=n_02-2v_0, f=v_0. Solve stationary equations with D=4ac-b^2, S=be-2cd, T=bd-2ae; negate all three when D<0. If D>0, S,T>0 and S+T<D, evaluate determinant directly at integer weights (D-S-T,S,T); division by D^2 is positive and unnecessary for sign. A nonpositive value is a witness. If D=0, any stationary interior minimum lies on an affine stationary set with a null direction; move along it to the boundary without changing q. Boundary checks already cover it. If extrema checked are strictly positive, the entire compact domain is strictly positive. All computations in the fixtures use BigInt exact arithmetic, which requires integer coordinates (or an exact common rational denominator). Never quantize arbitrary floating points just to claim correctness: arbitrary native floating inputs need proven error enclosures or exact dyadic/rational representation.

## Results

Run `node run.cjs` and `node heldout.cjs` (no dependencies). See results.json. Source and tests were executed under V8 using the exact fixture logic.

- 2,000 synthetic cases, five families, 306,000 rational grid checks. Every returned violating witness (1,182) verified by directly taking determinant of weighted edge vectors. Fast-gated and always-fallback classifications agreed. 551 certified positive by cheap gate, another 267 certified positive by exact fallback. Endpoint-only checking misses 810 bad cases; exact pairwise boundary checks miss 465; a 16-step triangular sampling lattice misses 420 (including 399 intentionally tiny islands). This is a deliberately adversarial synthetic mix, not observed game-asset prevalence.
- Hidden nonpositive island: matrices represented by complex numbers (x,y) with an extra anti-complex diagonal shear h use E=(x+h,y), F=(-y,x-h), determinant x^2+y^2-h^2. Take (10000,0),(-10000,10000),(-10000,-11000), h=1. Every pairwise boundary has positive orientation, yet at weights (1/2, 11/42, 10/42) determinant = -1. Exact zero contact is also detected and considered invalid by this strict certificate.
- Independent KKT oracle enumerates all nonempty supports and solves the bordered stationary system by exact Cramer's rule, with the same singular-extremum boundary argument. A distinct 2,000-case seeded held-out set agrees: 407 valid, 1,593 invalid. All 2,000 remain correct after positive integer scaling, deliberately huge integer unimodular shear and cyclic permutation of authored states. The extreme conditioning stress intentionally breaks naive binary64 endpoint determinant signs (4,271/6,000 mismatches), so a bare float port is not a trustworthy certificate. This huge-shear stress is NOT representative of real game geometry.
- No real assets, actual engine path, performance gain, or native integration measured. HOLD until actual import/rig use case identifies appropriately constrained convex blends and a robust native implementation with exact fallback, scale-aware policy and independent tests. Contact degeneracy strictly invalid here; application may choose a positive absolute/relative area margin rather than simple positivity, but margin must itself be defined and verified.
