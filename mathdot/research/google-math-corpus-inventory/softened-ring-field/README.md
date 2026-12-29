# Softened ring field from the axisymmetric modal Green function

Offline research only. Authored game attraction fields around rings, portals or stylized spatial puzzles. Not engine gravity replacement, not a general fast multipole solver.

## Source and reading
[Michael J. Carley, A Fast Multipole Method for Axisymmetric Domains](https://arxiv.org/abs/2301.01179). The pinned Google formalization `formal-papers-2023@b88130070ffb844bc77a5c0ce553e87c8954dea7/arxiv/2301.01179/Papers/arxiv_2301_01179/` includes:
- [Derivatives.lean:119,131](https://github.com/google-deepmind/formal-papers-2023/blob/b88130070ffb844bc77a5c0ce553e87c8954dea7/arxiv/2301.01179/Papers/arxiv_2301_01179/Derivatives.lean#L119) zero-/one-mode complete elliptic integrals.
- Potential.lean:841 coordinate scaling; LaplaceRecursion.lean:890 counterexample to unrepaired radial recursion; Taylor.lean:1052 separation Taylor remainder; Algorithm.lean:1018 analytic FMM error. Read theorem declarations and associated source, not independent Lean build. The formalization identifies corrections; this small transfer does not implement their FMM.
- Mathdot [GodotArea3D::compute_gravity, modules/godot_physics_3d/godot_area_3d.cpp:321](https://github.com/kasherdata/Mathdot/blob/be48a9e3545d98ae3f328be5067ca61ea3b15411/modules/godot_physics_3d/godot_area_3d.cpp#L321) supports point and direction gravity. Our source targets a **different explicitly authored field**, not speedup for default point gravity.

## Mathematical construction
Normalize ring radius and strength to one. Cylindrical query radius r, height z, positive softening e. Mean scalar inverse distance of a uniformly distributed softened line source:
`P = average_theta [(r-1)^2+z²+e²+4r sin²(theta/2)]^(-1/2)`.
Define H=z²+e², S²=(r+1)²+H, D=(r-1)²+H, elliptic parameter m=4r/S². Then P=2K(m)/(pi S). From differentiation for r>0:
`dP/dr = (((1-r²+H)E(m)/D)-K(m))/(pi r S)`
and `dP/dz = -2z E(m)/(pi S D)`.
The complementary AGM seed sqrt(D)/S avoids subtracting 1-m near the ring. Use standard AGM complete elliptic K and E formulas. Field is analytic gradient of a softened line potential, not a finite solid torus density; softening merely regularizes this model. At r=0 use exact axial field; near-axis r<1e-5 S use cancellation-stable paired-angle direct quadrature, not radial formula divided by tiny r. Pair c=cos theta with -c. If a=sqrt(base-2rc), b=sqrt(base+2rc), evaluate a^-3-b^-3 as `4rc*(a²+ab+b²)/(a+b)*a^-3*b^-3`. Reference near-axis uses same cancellation-free identity, independent adaptive Simpson nodes and radial normalization by r; additionally compare to analytic limiting derivative. Refuse D/S²<1e-14 and malformed inputs, rather than truncated fixed-grid near-singular fallback. Thresholds empirical floating-point safeguards, not certified interval bounds.

Original transfer is the small constant-work compensated implementation and guarded authored field use; elliptic formulas and AGM are established mathematics. Radius/strength/world transforms and local-space force limits would need explicit units and tests. No unsupported claim about realistic torus gravity.

## Reproducible witness
Run `node experiment.js > results.json`. 480 seeded binary64 queries across 6 families; independent adaptive Simpson integral of the original scalar and derivative integrands, 32/128/512 midpoint trapezoid, adaptive doubling midpoint trap tolerance 1e-9 capped at8192 final samples, and point-source wrong-model control. Reference Simpson is estimated rather than interval-certified, zero depth-exhausted queries. Force normalized error = Euclidean difference/max(1e-9, reference force norm). Operation counts are AGM iterations or integrand evaluations (unequal operation costs, no timing claim).

| family | candidate worst force error | 512-point worst | doubling convergence/80 | doubling mean integrand calls | AGM mean iterations or pair calls |
|---|---:|---:|---:|---:|---:|
| far | 2.92e-11 | 2.92e-11 |80|48.8|3.16|
| general | 3.68e-14 |3.72e-14|80|124|4.25|
| near ring | 9.63e-15 |7.81%|80|6025.6|6|
| axis | <1e-15 |~1e-14|80|48|0 iterations|
| tiny axis |1.62e-15|3.89e-7|47|6883.2|32 paired point evaluations|
| very thin softened ring |2.39e-11|100.01%|0|16368|7|

Additional 80 ultra-thin near-singular queries refused; 4 malformed inputs rejected. 80 tiny-axis analytic limiting radial derivative tests agreed within 5e-16 absolute in normalized units. Kernel counts show a plausible efficiency advantage over sampled ring sources, especially near peaks; they do not establish runtime FPS. Independent reference tolerance does not guarantee error at floating precision. Normalized field force itself may grow huge near the ring even if evaluated accurately; designer caps or physical model required. Default point gravity remains vastly simpler and should not be replaced.

Recommendation: **review-only candidate** for a named optional authored attraction field; next robust C++ real_t precision, rescaling, near-axis limit, transformed field and timestep stability. Scope restricted to normalized model; no engine/PC/main changes.
