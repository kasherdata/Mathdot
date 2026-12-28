# Guarded local diffusion correction (research-only; HOLD)

Status: **HOLD** (synthetic V8 numerical evidence; no native engine, real mesh, GPU or elapsed-time evidence). This is an independently authored offline research fixture, not an engine integration. Branch base: `bab4c405f2c7017228a8f43d8b50daa6a7887f8b`.

## Motivation and provenance

A local edit to a scalar diffusion/weight/attribute smoothing operation can sometimes be corrected in a small neighborhood rather than re-solving the entire graph. This experiment investigates classical coordinate residual push with an explicit pointwise error bound, using the proof's general habit of controlling operators as inspiration.

* [Alpöge–Claude/Sernau readable formal proof, `New/Spanning/Bessel/SchurBound.lean`](https://github.com/lsernau/grh-lean/blob/main/grh/src/New/Spanning/Bessel/SchurBound.lean): the file establishes discrete-series Schur orthogonality-based norm bounds for a Bessel function and derivatives. That result is not the graph theorem below; the transfer is an analogy about using a bound to govern an approximation.
* J. M. Varah (1975), [A lower bound for the smallest singular value of a matrix](https://doi.org/10.1016/0024-3795(75)90112-3), on inverse norm bounds from diagonal dominance.
* R. Andersen, F. Chung, K. Lang (2006/2007), [Local Graph Partitioning using PageRank Vectors](https://snap.stanford.edu/class/cs224w-readings/andersen06localgraph.pdf), classical local residual push.
* G. Cui, Z. Wei, M. Yang (2026), [Revisiting Local Push: Faster Algorithms and Optimal Query Complexity for PageRank and Effective Resistance](https://arxiv.org/abs/2609.12076v2), December 14 revision, active-set SDD solve and expansion. The earlier arXiv:2608.16339 was withdrawn because it was merged into this paper. The fixture here implements neither that paper's faster randomized algorithm nor an RH-specific theorem.

## Exact-real arithmetic guard

Let `A = M + τ L` for a finite undirected weighted graph, positive diagonal masses `m_i>0`, finite symmetric nonnegative edge conductances `w_ij>=0`, and `τ>=0`. In coordinates:

    (A x)_i = m_i x_i + Σ_j τ w_ij (x_i-x_j)

For an approximation `x_hat`, let `r=b-A x_hat` and `e=x_exact-x_hat`. Pick an index `i*` attaining the largest absolute error. Multiplying the identity `r=A e` at this index by the sign of `e_i*` makes every conductance term nonnegative, since `sign(e_i*) e_j <= |e_i*|`. Thus

    ||e||_∞ <= max_i |r_i|/m_i.

In particular the screened Laplacian is nonsingular (apply the inequality to a homogeneous solution). This sufficient bound does not require computing singular values, nor using a probabilistic approximation.

Maintain a correction vector and its residual, initially zero and `b`. For a selected active coordinate `i`, let `D_i=m_i+Σ_j τw_ij`, update `x_i += r_i / D_i`, clear `r_i`, and add `τ w_ij * r_i_old / D_i` to each neighbor residual. In exact arithmetic, the L1 norm of the residual decreases by at least `|r_i_old| m_i/D_i` per update, by the triangle inequality. For finite graph, positive masses, fixed positive threshold for `|r_i|/m_i`, this yields finite termination. A FIFO queue keeps coordinates only while their normalized residual exceeds 95% of the requested tolerance. The final residual is recomputed globally in binary64; reject if it exceeds the tolerance.

An existing solution `x0` of an earlier problem can be corrected by solving `A δ=b_new-Ax0` and forming `x0+δ`. The supplied correction RHS must actually include the full residual, or a prior residual bound must be accounted for. The fixture solves the correction directly and does not simulate accumulated errors from repeated edits.

## Guarded policy and comparison

* For localized correction only, require the known exact nonzero support to be at most N/8 of the vertices and max row coupling `(D_i-m_i)/D_i <= .98`.
* If there is more than one nonzero source, perform a bounded breadth-first search from the first source, rejecting unless all sources are within 12 graph steps. Count every explored directed edge in the work proxy.
* Cap the coordinate push plus final full residual audit at 8 directed-edge sweeps, including the BFS work. Refuse on budget exhaustion or final residual failure. The fixture uses diagonal-preconditioned conjugate gradient (PCG) for fallback, starting independently at zero; partial push work is charged even if discarded.
* Compare with PCG at the same normalized residual tolerance `1e-4` and with a tighter PCG reference at `1e-11`. Recompute residuals using the direct difference-form matrix product, and check observed infinity errors against the sum of both residual bounds with binary64 slack `1e-10`.
* Counts are **directed edge visits**, including BFS, local updates and the complete residual audit, and for PCG the matrix products and final audit. This is a work proxy, not elapsed time, flops, speedup, frame rate, memory or GPU evidence. Array construction, full-vector arithmetic, queue overhead and topology preprocessing are not priced in this metric.

## Reproduction

Run in Node.js, with no dependencies:

    node run.cjs > regenerated-results.json

The exact tested function is in `run.cjs`; `results.json` is the complete recorded output from the V8 fixture. An independent repeat of the stored function in a fresh V8 evaluation gave byte-identical JSON serialization. JSON null in `acceptedRatio` or `forcedRatio` means a non-applicable zero-denominator ratio, not a zero measured value.

Six fixtures, each with 24 deterministic xorshift seeds, include 48×48 four-neighbor graphs with randomized positive conductances, a separate 37×53 anisotropic graph family with variable masses and random diagonals, sparse point/cluster sources, dispersed signed sources, stiff coupling, and dense forcing. Details and exact seeds are in source. The distinct anisotropic geometry family was also reused during gate refinement; it is not statistically blinded validation.

## Results

| Family | Accepted / 24 | Hybrid / PCG directed-edge work | Max accepted reference error |
| --- | ---: | ---: | ---: |
| point_weak | 24 | 0.149801 | 8.227729e-5 |
| cluster_medium | 24 | 0.139350 | 7.163205e-5 |
| signed_medium | 0 | 1.004507 | N/A |
| stiff_local | 0 | 1.000000 | N/A |
| dense | 0 | 1.000000 | N/A |
| heldout | 24 | 0.175982 | 7.344247e-5 |

All 72 accepted local cases met the residual tolerance and there were zero recorded bound violations across the 144 main comparisons and the six forced local controls. The largest final normalized local residual was 9.499717e-5; the tighter reference's largest residual was 9.774166e-12. The geometry-family name `heldout` describes a separate graph construction, not a claim of unseen final validation.

The earlier three-sweep cap without the locality gate accepted only 14/24 anisotropic cases and rejected all 24 dispersed cases after spending 12.63% extra directed-edge work. An eight-sweep cap without locality accepted 7/24 dispersed cases but caused 16.20% extra total work. The final bounded-BFS locality gate rejects these dispersed samples with only 0.45% proxy overhead.

## Negative controls and failure boundaries

1. Uniform periodic 48×48 dense graph, unit masses, every RHS entry 1: exact solution is all ones. PCG requires 18,432 directed-edge visits; forcing local push costs 158,660, **8.6079×** the edge-visit work, with error 6.14662e-5. The support gate rejects the local route. This is a direct negative throughput control, not a timing measurement.
2. Forced local variants on the first three stiff and first three random-dense seeds did succeed and were slightly cheaper in this edge proxy (ratios .9217 and .9242). Their blanket rejection is conservative and not proof that all such cases are slower. Revisit with native measured timings.
3. Nonnegative conductances are essential. The SPD matrix `[[.6,.4],[.4,.6]]` has row sum 1 but positive off-diagonals; RHS `[1,-1]` has solution `[5,-5]`, disproving the naive row-sum error certificate for arbitrary SPD matrices. Negative cotangent weights cannot be passed to this guard without a separately proved transformation.
4. No tests on actual game meshes, nonlinear elasticity, cloth constraints, contact, saddle-point systems, unshifted Poisson systems or varying geometry/topology; no general physical guarantee.

Production ingress must validate positive finite masses, finite symmetric nonnegative conductances, nonnegative finite timestep, finite RHS and correct sparse support. The synthetic generator supplies them by construction; this is not hardened arbitrary input code. Floating-point final residual is independently recomputed but not outward-rounded. For a certified production result, establish a conservative rounding-error margin on the residual (with scale dependence on masses, conductances and solution), or use interval arithmetic. Check dense PCG, optimized sparse methods and whole end-to-end actual asset edits at equal tolerances before considering integration. **Do not promote to engine defaults.**
