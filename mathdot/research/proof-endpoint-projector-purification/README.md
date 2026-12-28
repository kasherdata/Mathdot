# Proof technique inventory: angular and operator-filtering ideas

**Source:** OpenAI, *The extended Riemann hypothesis for Dedekind zeta functions*, December 11, 2026, [official publication](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [searchable PDF mirror](https://4unitmaths.com/erh-openai.pdf). Page numbers are printed page numbers, line ranges refer to retrieved mirror text and may vary with extraction. This is a targeted reading, not complete verification of the 145-page proof.

| Location | Technique, in our interpretation | Possible transfer |
|---|---|---|
| §8.1, pp57–58, lines2521–2536 | Direction-dependent radial bands; charge missing coverage | Certified sparse frequency/LOD budget |
| §10.1, pp69–70, lines3048–3059 | Replace abstract domain cuts with finite validation steps | Bounded offline certificate construction |
| §15, p94, lines4242–4243 | Divide a signal by directional regions | Sparse spectral-product pruning |
| §19.1, pp124–125, lines5686–5723 | Measure incremental displacement with a fixed linear anchor | Path budget accounting; not a new perspective formula |
| §19.2, pp126–127, lines5724–5769 | Ordered decomposition retains average slope support; cuts can break commutation | Check order-sensitive filtering and avoid assuming projected operators commute |
| §19.3, pp127–128, lines5770–5848 | Polynomial matches idempotent endpoints to high order | Bounded endpoint spectral purification, witness below |

The manuscript develops these within arithmetic tensor geometry. The individual linear algebra and polynomial identities used in the transfer below are established mathematical tools. No numerical graphics claim is a consequence of ERH.

## Candidate: certified near-projector endpoint purification

Suppose (M) is real symmetric with spectrum in [0,1] (an independently verified condition), and using an exact or outward-rounded bound (d\geq ||M^2-M||_2) with (d<1/4). Then any eigenvalue (x\) satisfies (x(1-x)\leq d). In particular its distance from the closest binary endpoint is at most (e=(1-\sqrt{1-4d})/2), preferably evaluated as (2d/(1+\sqrt{1-4d})) against cancellation. The cubic (p(x)=3x^2-2x^3) gives error at most (p(e)); the quintic (q(x)=10x^3-15x^4+6x^5) similarly gives (q(e)). Both monotone and symmetric under swapping endpoints. For symmetric exact-real (M), maximum absolute row sum of (M^2-M) bounds its spectral norm, since induced 1- and infinity-norms coincide. This bound can be conservative.

This is related to the classical McWeeny density-matrix purification and well-known smoothstep polynomials, not a claim of mathematical invention. It might help repeated application of a known near-binary spectral projector in offline deformation/physics/asset filtering, only if its correct subspace is independently validated and if preparing/using the polynomial beats an actual direct projection. It does not fix a rotated wrong eigenbasis. Never apply to ordinary soft coverage/physical material blends, where forcing endpoints can corrupt meaning. Cost includes construction of defect bound and 3 or 5 matrix-vector passes for a matrix-free application; compare against sparse factorization/eigensolve and existing production methods. No general engine integration proposed.

## Reproduce

`node probe.mjs` uses deterministic LCG seeds, 60,000 scalar cases across six endpoint-noise bands, then 3000 symmetric 8x8 matrices from known eigenvalues and 30 random Givens rotations. It compares original, naive cubic power and endpoint polynomials in the scalar fixture. Matrix guard uses binary64 row sum of defect and known spectral target for oracle; accepted counts 500/500/500/491/11/4 with zero observed bound violations (numerical comparison tolerance 1e-12, NOT outward interval certification). For eps=.05, mean Frobenius error .080523→.008911 after cubic. Negative controls show exact but wrong projector, ambiguous mid-spectrum and soft blend bias. Matrix test uses approximate floating trigonometric rotation, not exact symmetric arithmetic; actual hardware certification requires symmetry and spectrum enclosure, outward error including norm computation, native/perf comparisons. No actual physics/rendering measurements, no novel universal algorithm. **HOLD** until a real candidate with explicit near-projector semantics warrants the additional work.
