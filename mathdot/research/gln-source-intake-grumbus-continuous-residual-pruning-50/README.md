# GLn selected source intake: continuous vector residual pruning — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt e8814d281c88a5083e6c7e0505d4d7ff47bebb94 (3,702). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 3,956 path-shaped prior receipt references (not a canonical count). 98 proof-body excerpt anchors; 7,989 LF split lines in selected files, not a claim that every line was reviewed. FNV-1a64 over UTF-16 code units of selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or claim of proof validity.

## Ordinary method first: conditional smooth detail omission
Ordinary offline morph/corrective animation pruning by magnitude or authored curves is a strong baseline. GLn [TruncatedWeights.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/TensorProducts/CuspForms/TruncatedWeights.lean#L11-L35) states a nonnegative cutoff bounded by one, a cutoff magnitude max(norm−floor,0), a residual difference bounded by floor, and a factor-three Lipschitz estimate for its complex-valued truncation. Its source context is cusp weights, not animation. The independent engineering transfer is well-known vector soft threshold S(x)=max(1−τ/||x||,0)x (zero if x=0), applied to an authored correction displacement in arbitrary units before skinning. It is a proximal map, not a new algorithm: writing r=||x||, s=||y||, angle cosine c, the squared pair difference is (a−b)^2+2ab(1−c) for a=(r−τ)+, b=(s−τ)+; each term is bounded by the corresponding unshrunk term because positive part is 1-Lipschitz and ab≤rs. Consequently nonexpansive in a Euclidean vector space, and local magnitude error=min(r,τ). This sharper bound is an independent calculation, not a GLn theorem claim.

Compare standard hard cutoff (identity above τ) and standard continuous firm threshold ramp (0 below τ; output magnitude 2(r−τ) until 2τ; identity beyond 2τ), the latter with continuity but up to twice local magnitude slew. Hard cutoff minimizes per-frame error for fixed omitted support; soft shrink may distort important always-active details. Ordinary animation tracks with authored transitions or fixed per-clip sparsity avoid many runtime discontinuities and should be tried first.

## Synthetic arithmetic measured, not renderer or asset evidence
128 points t=i/128, 2D vector magnitude a(t), orientation 3t radians, τ=.1; crossing=.09+.06sin(2πt), strong=.16+.04sin(2πt), weak=.07+.025sin(2πt), mixed=.10+.09sin(6πt). RMS position error against unpruned vector; peak output adjacent sample displacement, not an isolated error derivative. No periodic endpoint comparison. JS floating synthetic only; hard >=τ vs soft >τ creates one boundary active difference in mixed. All methods use same τ (not an equal quality/rate sweep).

| case | mode | active | RMS error | peak adjacent step |
|---|---|---:|---:|---:|
|crossing|hard|57|0.0448038|0.1017054|
|crossing|soft|57|0.0803773|0.0028741|
|crossing|firm|57|0.0644479|0.0057483|
|strong|hard|128|0.0000000|0.0046871|
|strong|soft|128|0.1000000|0.0025328|
|strong|firm|128|0.0489898|0.0050656|
|weak|hard|0|0.0721976|0.0000000|
|weak|soft|0|0.0721976|0.0000000|
|weak|firm|0|0.0721976|0.0000000|
|mixed|hard|65|0.0349063|0.1088215|
|mixed|soft|64|0.0793509|0.0132057|
|mixed|firm|64|0.0509229|0.0264115|

Soft shrink lowers worst jump at crossing but loses fidelity: with strong always-active correction it creates .1 RMS bias while hard retains exact vector and saves no reads itself; firm removes some bias and also avoids jumps. In real geometry even sub-threshold local displacements can visibly change silhouette, normals, interpenetration and skinning, and many correlated terms may accumulate; neither a local certificate nor smoother samples imply better visible animation. No-byte/perf benefit measured, no storage layout or runtime implementation, no real asset or GPU. Prior Mathdot morph dictionary and pair-omission receipts test other methods and are not superseded. HOLD ordinary-first: only revisit if actual animated residual threshold popping is observed, compare fixed support, hysteresis, smooth/firm and existing authored animation with screen-space normal/position protection and equal memory.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
