# GLn source-only screen: tight-frame filter residual

Prior canonical count 2402, commit a26d7b9be2e8ea90c393021eb2f907f00525b3da. Upstream constantterm/gln exact commit 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. 80 pinned file bodies retrieved and blob-matched, 50 path-disjoint selected mathematical modules, 100 selected proof body anchors, 30,598 LF-split lines in selected retrieved files. These are selected excerpts, not all lines audited or proof validation. No Lean or upstream code executed. Fingerprints are FNV1a over UTF-16 code units. Lexical markers include comments and are not proof status.

## Actual source

* [GelfandInvariants/Smoothing.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/Functoriality/SmallRank/RealGroups/GelfandInvariants/Smoothing.lean#L261-L307), blob 122cbffdbf7953d388a058c8a4794f12951fe9f9. The core proof uses self-adjoint P_j and a sum of squares equal to identity on the specified image, then sums inner products to obtain exactly the squared norm. The bound theorem moves L through each P_j by an explicit commutation hypothesis. The partition construction takes the square roots of a continuous nonnegative partition of unity, obtaining a square sum of one.
* OneVariableEstimates.lean L9–31 uses an integrating factor for a scalar forced linear differential equation and bounds its derivative on a time interval.
* PositiveForms.lean includes finite inner-product frame reconstruction and tensor contraction; other selected bodies include parametric integral, spectral and kernel structure.

## Independent finite engineering connection: approximate commutation under known smooth windows

Suppose a discrete linear postfilter L (fixed sample positions, weights and border rules) and real pointwise windows p_j satisfy Σ_j p_j(x)^2=1 at every output and input position. P_j multiplies by p_j. Then Σ_j||P_j e||₂²=||e||₂² exactly. For a decoded texture/shading residual e, assume measured/certified band-window gains ||L P_j e||₂ ≤ b_j ||P_j e||₂ and define r_j=[P_j,L]e. The triangle inequality on the stacked vectors gives

||L e||₂ ≤ sqrt(Σ_j b_j²||P_j e||₂²) + sqrt(Σ_j||r_j||₂²).

The second term is mandatory for spatial windows: in general P_j and L do not commute. For L a discrete spatially invariant convolution with coefficients k[s], triangle inequality over offsets in the stacked norm gives

sqrt(Σ_j||r_j||₂²) ≤ ||e||₂ Σ_s |k[s]| sup_x sqrt(Σ_j |p_j(x)−p_j(x−s)|²),

assuming shifts preserve norm (periodic or zero extension with compatible output domain; otherwise account for addressing norm). The formula follows directly from r_j(x)=Σ_s k[s](p_j(x)−p_j(x−s))e(x−s). For a known joint window derivative bound D over the relevant region the supremum is ≤min(2,D||s||), since the window vector has unit norm. Sharp masks can make the commutator large even if disjoint tiles individually have small residual. Smooth overlapping windows may reduce that term, but their larger storage/work can defeat the point.

This familiar tight-frame energy/commutator estimate gives a conditional way to bound texture compression error propagated by a *known linear* blur or numerical stencil across localized windows without assuming independent tile errors. It is an L2 bound, not a local peak, motion, visibility, HDR-display or perceptual guarantee; nonlinear shading, unknown samples, and moving filters are not covered. Signed weights permitted via absolute coefficients. No inferred gains from sparse visual samples: use an independently validated operator or actual residual. Strong conventional global operator norm/FFT error bound, wavelet/tiled transform energy and direct full-reference difference are baselines. A direct image comparison may be cheaper and stronger; HOLD until real authored data shows useful localized quality/byte tradeoff. No implementation or GPU claims.

Coordination refresh: Mathdot main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; failed results c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board 2d14e92e0778077b47344d749868113749e1262f. Independent research-only branch. No PC or claimed source edits.
