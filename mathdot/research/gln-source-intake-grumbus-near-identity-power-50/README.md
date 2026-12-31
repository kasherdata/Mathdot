# GLn source-only screen: near-identity power map residual

Prior canonical count 2652, commit 3868a4a090296e39d8850b630c787d7d0e434dc4. Upstream constantterm/gln exact commit 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. 80 pinned file bodies retrieved and blob-matched, 50 path-disjoint selected mathematical modules, 95 selected proof body anchors, 6,094 LF-split lines in selected retrieved files. These are selected excerpts, not all lines audited or proof validation. No Lean or upstream code executed. Fingerprints are FNV1a over UTF-16 code units. Lexical markers include comments and are not proof status.

## Actual source

* [BoundedExponent.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/FormsAsCovers/Correspondence/Hermite/BoundedExponent.lean#L11-L28), blob aefa65c8f4f08f4d22e8be81cc8713e1a346567e. Its local expansion proof uses strict differentiability of a power map at identity, bounds the difference from e times the input change and obtains a lower bound by the reverse triangle inequality. Another theorem covers a compact unitary set with finitely many metric balls. The first proof is local and existential in its radius.
* Other selected bodies involve finite representations, kernels, products, local bounds and regularity. No graphics benefit inferred directly.

## Independent finite analogue: explicit local power inverse guard

Let A,B be same-size matrices and use a submultiplicative induced norm with ||I||=1. Assume e≥2 integer and ||A−I||,||B−I||≤r. Without requiring A,B to commute the exact telescoping identity is

A^e−B^e=Σ_{k=0}^{e−1} A^(e−1−k)(A−B) B^k.

For X=A−B, each summand differs from X by at most [(1+r)^(e−1)−1]||X||, using ||A^j−I||≤(1+r)^j−1 and splitting A^j X B^k − X = (A^j−I)X B^k+X(B^k−I). Hence

||A^e−B^e|| ≥ e[2−(1+r)^(e−1)]||A−B||.

Positive denominator gives an explicit local comparison. For contractive A and B (norm≤1), in particular orthogonal/unitary matrices, ||A^j−I||≤jr and the sharper bound is e[1−(e−1)r]||A−B||. Refuse nonpositive lower bound. If only an observed power discrepancy d is available but both candidates known to be in the radius and satisfy the conditions, this yields an upper bound on their substep difference, plus independently accounted input/output quantization. No root existence or uniqueness beyond that radius, nor a cheap way to obtain either candidate. Powers can alias globally, especially rotations by different 2π/e branches; near-integer identity of final power alone is insufficient to establish near-identity substeps.

Conditional numerical use: validate a *known constant repeated* small orientation/operator step against a precomputed reference power in an authored sequence. Strong ordinary quaternion log/exp, direct matrix difference when available, interpolation/standard matrix root and direct repeated-step evaluation are comparators; typical direct SO(3) closed-form branch/angle tests are stronger. Does not apply to varying rotations, translated affine transforms without metric scaling, contact solvers, unstable linear operators, unknown history or reconstructing motion from final pose. No runtime or storage claim. HOLD unless a real repeated-step representation needs this residual validation and beats ordinary direct comparison. No native edits.

Coordination refresh: Mathdot main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; failed results c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board 2d14e92e0778077b47344d749868113749e1262f. Independent research-only branch. No PC or claimed source edits.
