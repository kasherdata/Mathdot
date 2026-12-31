# GLn selected source intake: metric choice for material covariance interpolation — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt 844a64bb17bd882f5b7d8240f3c2ca6e1b6ee2fc (3,752). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 4,006 path-shaped prior receipt references (not a canonical count). 97 proof-body excerpt anchors; 6,904 LF split lines in selected files, not a claim that every line was reviewed. FNV-1a64 over UTF-16 code units of selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or proof validity claim.

## Ordinary method first
For authored rotating anisotropic grain, interpolate the principal direction on its axial circle and principal values separately. For a statistical mixture of zero-mean slope distributions, use weighted arithmetic covariance (law of total covariance; nonzero means require between-mean term). GLn [Motives/FlagGeometry/Barycentres.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/Motives/FlagGeometry/Barycentres.lean#L63-L86) establishes a nonpositive curved-space midpoint instance and barycentre minimizing squared metric distances, with a variance inequality. The flag space is not the SPD matrices of materials. The engineering transfer investigated is the independent, established affine-invariant SPD matrix midpoint, not deduction or new theorem.

For 2×2 SPD A,B of identical determinant d, relative matrix X=A^(-1/2) B A^(-1/2) has determinant 1. Cayley-Hamilton X²−tr(X)X+I=0 gives principal square root (X+I)/sqrt(tr(X)+2); conjugate by A^(1/2) to obtain geodesic midpoint G=(A+B)/sqrt(tr(A^-1 B)+2) = sqrt(d/det(C))*C where C=(A+B)/2. Thus only one scalar rescale needed in this restricted case. It preserves determinant but leaves shape/eigenvalue ratio of C unchanged. Ordinary log-Euclidean midpoint exp((log A+log B)/2) also preserves determinant (trace log) and is independent comparison. A,B must be actual SPD; unequal determinants or arbitrary interpolation weight need another formula; determinant test alone does not establish physical semantics. This is calculated, no renderer or test on real materials.

## Synthetic numerical witness
Let A=diag(R,1), B rotated by θ, equal mean and determinant. Ordinary rotating authored target has constant eigenratio R at angle θ/2. Arithmetic ratio and determinant ratio are measured from 2×2 entries in JS doubles. Geodesic eigenratio equals arithmetic, scale multiplies numerical arithmetic entries; log-Euclidean ratio = R^|cosθ| by averaging symmetric logs. No visible rendering, GPU timing or memory benchmark.

|R|θ degrees|arithmetic/geodesic eigenratio|arithmetic det / d|geodesic scale|log-Euclidean ratio|
|---:|---:|---:|---:|---:|---:|
|4|15|3.75687|1.03768|0.98168|3.81545|
|4|45|2.47381|1.28125|0.88345|2.66514|
|4|60|1.85714|1.42188|0.83863|2.00000|
|4|90|1.00000|1.56250|0.80000|1.00000|
|16|15|12.53981|1.23550|0.89966|14.55763|
|16|45|4.31799|2.75781|0.60217|7.10299|
|16|60|2.57895|3.63672|0.52438|4.00000|
|16|90|1.00000|4.51563|0.47059|1.00000|
|64|15|30.35043|2.03856|0.70039|55.54384|
|64|45|5.35626|8.75195|0.33802|18.93050|
|64|60|2.88060|12.62793|0.28141|8.00000|
|64|90|1.00000|16.50391|0.24615|1.00000|

At R=16, θ=60°, geodesic preserves determinant but gives eigenratio 2.58 instead of authored 16, log-Euclidean only 4. At 90° all matrix averages isotropic; the authored direction path is ambiguous without extra path information, while a physical mixture is isotropic in second moments and arithmetic exactly correct. Geodesic scales that correct mixture by .47059, erasing variance (nonphysical in this interpretation). Thus ordinary method wins both primary semantic classes, although genuinely intrinsic SPD blending is a separate authoring representation and the formula could be a cheap exact specialization *only if* a specific renderer uses that metric and equal determinant endpoints. No evidence Mathdot needs it or that it improves appearance. HOLD. Do not alter mips/material filtering based on metric choice alone; ordinary explicitly authored direction, covariance blending, native roughness averaging and actual material comparisons first. No overlap with prior azimuth or covariance tiling proposal.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
