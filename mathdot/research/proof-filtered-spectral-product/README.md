# Proof technique inventory IV: filtered products and exact low-band sparse texture products

**Source:** OpenAI, *The extended Riemann hypothesis for Dedekind zeta functions* (11 December 2026), [official PDF](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [searchable mirror](https://4unitmaths.com/erh-openai.pdf#page=1). Extraction 9377 lines, printed pages indicated.

| Location | Technique interpreted | Transfer boundary |
|---|---|---|
| §16, p98, lines6252–6308 | Controlled permutations carry information not present from fixed reordering; compare configurations by unfolding | Not a graphics-reflection or texture-permutation theorem; do not transplant |
| §17, p107, lines6787–6799 | Filter multiplication at intermediate stages and distinguish retained information from discarded terms | Explicit support certificate for requested spectral product |
| §17.2–17.3.1, pp109–110, lines6893–6949 | Separate scales; carry a formal degree tag through composition | Typed intermediate representations, separate exact support from numerical approximation |
| §18.1, pp113–114, lines7143–7212 | Restrict surviving operand decompositions on the target band, account for propagation | Backward reachability bounds rather than arbitrary local cropping |
| §18.3, p119, lines7518–7550 | Different windows for retention and localization, additive error bounds | Preserve margin between support tests and approximate coefficients |

The original theorem uses arithmetic tensor machinery. Here the analogy is to *classical* convolution/reachability and modular screening. No number-theory result directly improves graphics.

## Finite analytic texture test

Four authored real periodic Fourier factors with exact symmetric integer coefficient sets (real cosine-like factors, possibly signed). Product in spatial domain corresponds to convolution of integer 2D frequency supports. Query a rectangular target band. This is **linear** spectral convolution, not circular DFT aliasing; a renderer would need separate sampling/aliasing and radiometric rules. Not a replacement for ordinary image mipmaps or arbitrary procedural textures.

If partial frequency k may contribute to target t after multiplying the remaining suffix, then t-k must belong to Minkowski sum of the remaining supports. Necessary tests:
- Axis interval: suffix minima/maxima, exact rectangular reject.
- Modular projection: for any integer linear functional d(x,y) among x,y,x+y,x-y, reduce mod32. Let S be bitmask of reachable residue sums of remaining support. Compute via circular OR of rotated bitsets. Let T be mask of projected target rectangle. Intermediate residue d(k) must lie in T-S (union of target masks shifted by every negated suffix residue). If any tested mask rejects, no contributing path exists. Frequency cancellation is safe because support masks overapproximate paths, including any canceled coefficient.

These are necessary tests, never sufficient. Use known support superset and fixed target; recompute if frequency supports or query band change. Ignore full target projections; compare admissible residues with interval of possible prefix frequencies, use at most two masks that accept no more than 75% of possible projected residues and no more than 24/32 overall. This is an economical heuristic, not a guarantee of net benefit. Coefficients are exact BigInt, frequencies small exact integers.

Compare full left-fold product, interval pruned left fold, modular pruned left fold; stronger comparison uses balanced meet-in-middle: two half-products, then iterate smaller support against each queried output using map lookup, or scan pairs if the target area exceeds the larger support. Compare unpruned, axis-pruned halves and axis-plus-modular-pruned halves. Mask planning uses only static frequency supports. Cost counters include pair iterations/map lookups and multiplications, bit rotations, projected input terms, filter checks and peak support. Counts are not equal-cost operations or timings; actual GPU/CPU amortization must be measured.

## Reproduce and result

`node probe.mjs` for development suite; `node probe.mjs heldout` for independent frozen-seed suite. 168 cases each, 336 total, seven different spectrum families. All six exact algorithms agree on every nonzero requested output coefficient. 320 independent coefficient queries checked by direct quadruple enumeration (160 in each run), zero mismatches. Prematurely cropping each ±50-frequency factor to DC loses nonzero DC=2; backward support filter retains it.

The left-fold candidate often looks impressive against a full product but the **strong balanced axis-pruned** baseline is much cheaper. On heldout axis-comb with static suffix frequency structure (24 cases):
- Pair/map lookups 105,840→68,940 (-34.9%).
- Multiplications 8,347→5,905 (-29.3%).
- Peak combined half-support 372→272.
- Additional preflight 3,356 bit rotations, 5,024 projected input terms; 3,884 filter checks, plus ordinary planning comparisons/popcounts. Can amortize only with unchanged frequency support and output band.
- Diagonal comb: 109,514→104,312 lookups (-4.75%), small improvement unlikely to offset added work. Uniform, dense-small, cluster, and strong-cancellation balanced cases show no meaningful benefit. Wide target has no modular preparation/checks. Dense spectra may favor FFT instead; no such speed comparison performed.

**HOLD** general integration. A plausible future opt-in experiment is animated coefficients of explicitly sparse analytic materials with fixed comb frequencies and requested narrow band, where repeated coefficient updates amortize support planning. Compare strong existing sparse and FFT methods in native code with actual material quality, finite arithmetic guard and performance. Do not force into ordinary texture pipeline. 
