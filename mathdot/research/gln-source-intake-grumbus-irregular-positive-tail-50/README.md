# GLn source intake: irregular positive filter tail certificate

Source-only receipt, public constantterm/gln commit `9924a353b78b2920c20fdf585ae0e302d6206451`, recursive tree `67b01c7c25b2ab0d38bded4db7c131a31dd541ce`. Canonical prior 1402 at `7e9fb48d8053007dc6bf81b12ca3d85e4b59936e`. Read 72 complete source files; retained 50 pure mathematical modules, 100 actual selected body anchor ranges, 7733 LF-split lines, all exact tree/content blob matches. Zero overlap against conservative prior source set (canonical and extra tracked). Proposed 1452 after adoption, not a completion denominator. Excluded modules not counted. TSV fingerprints FNV1a64 over UTF-16 code units of body excerpt joined by LF; exact blob SHA authoritative. Source screening only: no Lean execution or proof-validation claim.

## Actual source technique

- [LatticePackingSums.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AllRanks/EntryTimes/Analysis/LatticePackingSums.lean), blob `1f3288989f32a9918f537d0d0148f2641d2c447d`. L9–25 compares disjoint radius-epsilon/2 balls with a single enlarged ball to bound number of separated points in a radius-rho region. L41–58 groups points by integer part of their distance, applies the cumulative count bound and sums inverse-square tails. This is not directly a texture/renderer proof.
- [PositiveDefiniteBump.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/AllRanks/EntryTimes/Analysis/PositiveDefiniteBump.lean), blob `68a94efbcc6b2df60d74902a19aa09251ca89c62`, L63–77 factorizes cosine transform of convolution with an even kernel; L137–158 constructs normalized compact bump via self-convolution. Nonnegative spatial bump and nonnegative response are distinct properties.
- SmoothedBalls/ApproximateValues.lean L24–32 controls a Gaussian expectation change using Lipschitz bound and covariance trace. Cycles/Flatness/FiniteDifferences.lean L15–18 establishes exact forward difference annihilation of polynomials. None imply general antialiasing or visual quality.

## Conditional finite transfer: irregular authored positive kernel cutoff

For a finite *known* authored set of sample centers p_i with pairwise metric separation epsilon>0 in d-dimensional Euclidean space, count N_x(r) of centers in radius r of query x. Ball packing gives N_x(r) <= (1+2r/epsilon)^d <= A r^d for r>=1, A=(1+2/epsilon)^d in chosen distance units. A measured or hierarchical exact certified count may be far tighter. Let nonnegative weights w_i(x) <= C/(1+||p_i-x||)^p, with p>d. For R>=1, dyadic shells from R yield absolute omitted mass
```
T = sum_{||p_i-x||>=R} w_i
  <= C A 2^d R^(d-p) / (1-2^(d-p)).
```
Indeed shell k at distances [2^k R,2^(k+1)R) contains at most A(2^(k+1)R)^d centers, each weight <= C(2^k R)^(-p). No equal weights assumed; C must cover all authored amplitude variation. A finite local BVH/count bound can replace loose global packing and tighten actual shell contributions.

If normalized positive interpolation uses retained weight S>0 and each known sample value lies in [a,b], difference between normalized truncated and full interpolation is <= (b-a)*T/(S+T), hence a conservative bound with any certified upper T. Derivation: full mean is convex mixture of retained and omitted means; the latter lies within authored range. Componentwise HDR requires its actual finite range. Do not silently drop normalization or use this bound with signed filters (see prior signed-moment receipt). No angle/light visibility inference or unavailable offscreen samples: actual authored centers, weights, scene/texture domain and possible transforms must preserve the count, range and envelope; reject changed topology, overlap removing separation, unknown footprint or denominator near zero, and add numerical guard after decoding. For compact support exact spatial culling often wins. This is standard packing/tail arithmetic, not new theorem or evidence a runtime renderer becomes faster.

Potential scope: offline authored sparse material or directional positive interpolation with reusable metadata and explicit fallback. Compare ordinary nearest-neighbor search and finite BVH exact cutoff, native mip/EWA for ordinary regular textures, precomputed LUT, strong Gaussian/exact kernels at equal read/bytes. Global count bound may be far too loose (exponential in dimension and inverse separation); reject if no useful bound. Quantization, GPU divergence, bandwidth and per-query metadata may overwhelm any saved samples. No new visual/latency data; HOLD unless ordinary-first actual gameplay-scale appearance/memory gate wins.

## Coordination

Fresh main `bf6c9467a24c384a09d6a12cf8eea650d17ce5eb`, ledger `184867dbd58008d5f5c85144749bffd0cbe3bf1d`, failed results `c7d37281d2a4489cb4f1eae6caff17fdd07e90d5`, SWARM `166528b06d233a172ccf77c65566c048a87c9843`, Cloud board `2d14e92e0778077b47344d749868113749e1262f` unchanged before archive. Source-only unique review paths, no engine/main/PC/shared file changes, no prototype or GPU claim.
