# Proof technique inventory II: balanced representatives and nearest periodic image

**Source:** OpenAI, *The extended Riemann hypothesis for Dedekind zeta functions* (11 December 2026), [official paper](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [searchable PDF mirror](https://4unitmaths.com/erh-openai.pdf#page=1). This pass selectively examines sections not used for the earlier endpoint-projector experiment. Line numbers refer to a 9377-line text extraction; printed page numbers are stable.

| Location | Transferable observation | Potential direction |
|---|---|---|
| §3.4, printed p25, lines1609–1647 | Partition dependent spatial events into independent groups, certify on finite net, preserve result under bounded perturbation | Testable spatial sampling uncertainty only with actual independence |
| §3.5, printed p26, lines1652–1678 | Smooth an irregular set through averaging its scale parameter | Stability analysis for scale-dependent texture filters |
| §3.6, printed p26, lines1679–1711 | Change generator to balance embeddings; integral-basis rounding gives bounded residue representatives | Choose a better equivalent periodic basis before nearest-representative queries |
| §4.1, printed pp26–27, lines1723–1774 | Separate local changes of representation from transformations with different rank | Track representation equivalence rather than conflate it with compression |
| §20.5, printed p136, lines8691–8696 | Use separated angular supports and explicit coordinate accounting to connect cuts to a product | Guard directional pruning by support, not appearance |

These are readings of the paper's arithmetic tensor argument, not direct applications of its conclusion. The lattice-reduction method below is classical in two dimensions, not a novel number theory result; this is a focused transfer experiment.

## Exact nearest periodic image in an authored skew integer lattice

Given two nonsingular integer 2-vectors u and v representing repeat translations, and integer point t representing displacement, minimize Euclidean squared distance to a lattice point. This can model opt-in nearest image for arbitrary oblique periodic decal/procedural patterns, or authored periodic physics worlds. It is not a replacement for standard texture repetition (which may be parameter-space wrapping, not nearest Euclidean image) or a generic periodic EDT.

First compute Gauss-reduced basis with swaps and integer nearest-coordinate subtractions, preserving the lattice. Orientations may be negative; determinant magnitude preserved. At termination U=dot(u,u), V=dot(v,v) and D=cross(u,v) satisfy U<=V, 2|dot(u,v)|<=U, and hence D²=UV-dot(u,v)²>=3U²/4. Compare rows indexed by coefficient m of v, where continuous perpendicular optimum is beta=cross(u,t)/D.

The nearest rounded row has an integer lattice point within squared distance U/4+D²/(4U): perpendicular residual <=half row spacing, parallel residual <=half u length. Any integer row outside floor/ceil(beta) is at least one row spacing away, squared lower bound D²/U, strictly exceeding that upper bound. Thus no other row can win. On each eligible row choose exact nearest integer n=round(dot(u,t-mv)/U), evaluating both at ties. Evaluate nearer row first, then only evaluate other if (cross(u,t)-m_other D)²<=bestDistanceSquared*U. Ties use lexicographically smallest lattice point. Exact order, signs, integer division handled in BigInt. A unimodular basis change preserves all points, not just determinant. Gauss subtraction with |dot|>U/2 strictly reduces chosen vector length; swap until reduced.

Baseline chooses shorter original basis vector first, computes one trial row and enumerates all rows whose cross residual lower bound <= trial squared distance (integer square root bound). It does not double count initial row. Independent brute oracle enumerates all coefficients -60..60 for tiny instances. For |basis coordinate|<=4, |target coordinate|<=6 and |det|>=2, origin supplies radius <=sqrt(72), implying nearest point coordinates <=15 and inverse coordinates <=60, so enumeration covers all minimizers.

## Reproduce and results

Run `node probe.mjs` (deterministic V8/Node, no dependencies). Exact BigInt comparisons against baseline: 24,000 queries from 240 distinct generated fixture trials, no position/distance mismatches, including ties. Independent small 100 brute cases, each 121² grid, zero mismatches. Counters measure row evaluations, not runtime.

Near-parallel input family: 649,218→4,526 candidate-row evaluations (~99.3% reduction) over 4000 queries, plus 93 basis-reduction steps amortized across 40 static lattices. Other five families near parity (identical orthogonal/tie row counts; slight benefit high shear/reduced random). Independent coordinate rounding is wrong on 9709 queries; e.g. u=(12,0), v=(9,19), t=(47,-46), baseline squared distance 89 vs naive 113. Singular basis rejects.

**HOLD for integration:** no Mathdot native implementation, performance measurement, arbitrary real-valued input, non-Euclidean metric or 3D claim. Before implementing, identify actual oblique nearest-periodic query workload with enough repeated static-basis queries; compare against existing Gauss/Babai, direct floor+ceil in reduced basis, and simple orthogonal specialization. Integer/rational grid constraints must be explicit; finite production arithmetic and overflow/refusal need independent validation. Dynamic lattices may not amortize precomputation. No promise that normal texture tiling benefits. Consider combining with other lane's conservative magnitude guards for float bounds, only if meaningful. 
