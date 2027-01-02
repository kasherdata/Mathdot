# GLn weighted max-volume anchor error (HOLD)

## Scope and receipt
Targeted public Lean source screen, not theorem verification or full proof ingestion. Pin [constantterm/gln 9924a353](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451). Eight distinct returned source windows (694 returned lines by connector line splits), each exact source blob and line window in `source_receipts.tsv`. All eight exact paths are absent from the recovered normalized 4,252 identity archive: decoded verified-canonical.tsv SHA256 `8ca4193b068eb229d0e6d8fb218158c9e9c32afc425b2bfb057bd290ffc1c3d8`, gzip SHA256 `89d449c20737b960c6eee9436a81b20cd3ac10689d50b2d74ef287088bf0a937`. Also checked 54 GLn study README pages linked in DOTS_LEDGER.md for path, last two path components, and blob strings; no matches. This is not exhaustive across unrelated studies or the missing purported 50 historical receipts, so leave canonical count **4,252** unchanged and separately record these eight selected windows.

## Source techniques
- SmallEntries/EntryBound L4–47: norm bounds for entrywise bounded vectors/matrices; ordinary exact absolute row sums tighter than cardinality times a global maximum.
- SmallEntries/Span L12–125: bounded rational/integer generator span and transport. Assumes algebraic exactness; no finite-precision or low-rank residual guarantee.
- PositiveForm/Basic L33–118: PSD Cauchy–Schwarz/Bessel and SPD inverse quadratic support. Standard ellipsoid support via a Cholesky solve already exact; no nonlinear deformation guarantee.
- Determinant/Bounds L9–34: multiplicative seminorm determinant upper bound; the sharper nonarchimedean versions rely on that hypothesis and do not transfer to ordinary real Euclidean arithmetic.
- Determinant/MaximalDeterminantBasis L84–106: finite spanning family, positive weights, multiplicative absolute value, maximum weighted determinant subfamily gives a coordinate bound. L108–120 begins the extension to the dimension of the actual span.
- BlockMatrix/TensorPower L12–51: exact tensor-product multiplicativity and Kronecker relation. Ordinary factored transforms already use this.
- Congruence/AlmostIsometry L4–23: exact integer congruence/isometry assumptions (modulus ≥3); no floating-point near-rigidity conclusion.
- Subspace/Avoidance L11–43: a nonzero bounded-total-degree polynomial has a nonzero evaluation somewhere on a grid if casts injective. Existence/nonzero is not a quantitative numerical separation certificate.

## Practical transfer and strong ordinary baselines
A local rig-response or calibration model has exact linear feature vector \(a_i\in\mathbb{R}^r\) and scalar response \(f_i=a_i^T\theta\). Select exactly r actual measurements from a finite full-rank set. Let w_i>0 encode justified importance and inverse uncertainty (anchor measurements satisfy |e_i|≤ε/w_i). Select basis A=[a_j] maximizing |det A| times the product of selected weights. Cramer's column replacement gives |c_j(i)|w_i≤w_j for a_i=Σ_j c_j(i)a_j. Therefore worst-case error satisfies w_i |δf_i| ≤ ε Σ_j |c_j(i)|w_i/w_j ≤ rε. The sharper direct sum is exact under independent bounded anchor errors; an admissible weighted error floor and exact span must be established separately. This permits offline QA on **authored linear calibration patches**, not arbitrary pose interpolation, skinning, nonlinear deformation, texture reconstruction or visibility. Heterogeneous weights are not automatically screen-space pixels; an actual projected-error calibration is needed.

The maximizer is exactly **ordinary max-volume selection on scaled vectors w_i a_i**, not novel mathematics. Compare conventional unweighted maxvol, weighted column-pivoted Gram–Schmidt QR, and strongest ordinary exact minimax subset at same rank/candidate set. All choices use three existing measurements, with explicit measured target-coefficient amplification. No runtime operation claim.

## Calculated falsification
`node witness.js` evaluates 240 reproducible synthetic sets (80 isotropic, 80 near-planar with third axis scaled .001, 80 clustered directional features and weights), 12 candidate vectors, 220 triples per case, rank3. Weighted maxvol's 8,640 weighted coefficient checks had maximum1.0000000000000004 and zero observed violations of the analytic bound with 1e-9 comparison allowance. Direct exact weighted worst-case independent bounded-error amplification:

| Same three anchors | Mean | p95 | Worst | Cases amplification >3 |
|---|---:|---:|---:|---:|
| Ordinary unweighted maxvol | 8.266844 | 21.969237 | 68.969111 | 195 |
| Ordinary weighted maxvol | 1.490637 | 2.178911 | 2.617022 | 0 |
| Weighted pivoted QR | 1.572340 | 2.577176 | 3.603160 | 4 |
| Ordinary exhaustive minimax | 1.473080 | 2.101559 | 2.617022 | 0 |

Weighted maxvol improved over unweighted in 227/240; exact minimax improved over weighted in 31/240; weighted QR improved over weighted in three. Computed sign extremizer attains each max sum; no actual capture noise, model error, FP32 bound, hardware or screenshots measured. This screen uses direct binary64 determinant calculations only; singular/ill-conditioned cases need certified rank and robust QR/SVD, and exact maximum may be impractical at larger rank.

**Nonlinear falsification**: anchors e1,e2,e3 with weights2, target (1,1,0) weight1. Weighted determinant objective8 at basis vs≤4 if replacing a basis anchor. Actual nonlinear response f(x,y,z)=xy is zero at all three anchors, but1 at target. The linear prediction0 is wrong even with exact noiseless measurements. The coefficient certificate only covers anchor noise in exact linear response, not approximation error. In a real rig this can correspond to an unmodelled corrective cross term. Do not present as robust general skinning or photorealism.

**Disposition: HOLD** narrowly as offline calibration/reconstruction QA with explicit rank/model residual and positive uncertainty weights; **REJECT** a new generalized engine algorithm or visual-quality claim. Baseline is conventional weighted maxvol/minimax/QR; actual per-target verification is required. No production code, native renderer, GPU or proof validation.
