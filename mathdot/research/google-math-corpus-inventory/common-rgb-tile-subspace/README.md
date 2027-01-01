# Adaptive common-subspace compression for authored linear RGB texture tiles

Research-only, offline. No engine changes. Not a neural model, no inference-time hardware claims.

## Reading and precise transfer
[GCNO: Gramian Chebyshev Neural Operator for Physics-Based Compression of Wireless Channels](https://arxiv.org/abs/2608.18522), Murshed et al. (2026). Read four modules in Google's pinned formalization `formal-papers-2026@f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2608.18522/Papers/arxiv_2608_18522/`:
- [BilateralFilter.lean:89,99](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2608.18522/Papers/arxiv_2608_18522/BilateralFilter.lean#L89) defines multi-channel left/right Gramian sums; :183,189 positive semidefiniteness.
- [SubspaceAction.lean:125,146](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2608.18522/Papers/arxiv_2608_18522/SubspaceAction.lean#L125) ranges equal joint channel column/row subspaces; :300 bilateral filter subspace inclusion. SpectralStability.lean:350 eigenvalue enclosure and :454 |Chebyshev|<=1; QuadratureLimit.lean:662 continuum operator norm bound. These are not claims of learned model generalization. Lean not independently built.
- Mathdot actual [LightmapGIData::set_lightmap_textures](https://github.com/kasherdata/Mathdot/blob/4f5c44e845137043402571bdf520490988d2a1a8/scene/3d/lightmap_gi.cpp#L117) and [forward clustered shader :1977–1979](https://github.com/kasherdata/Mathdot/blob/4f5c44e845137043402571bdf520490988d2a1a8/servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl#L1977) samples lightmap RGB with bicubic or linear clamp. This research only considers nonnegative linear RGB tile values, not directional SH signed components or compressed production lightmaps.

Classical tensor/HOSVD projection, not a novel algebra theorem: form A=sum_c X_c X_c^T and B=sum_c X_c^T X_c; retain leading orthonormal U_r,V_s. Approximate X_c as U_r K_c V_s^T, K_c=U_r^T X_c V_s. Exact-arithmetic projection residual E equals total energy minus retained core energy. Since P=UU^T,Q=VV^T, P X(I-Q) is orthogonal to (I-P)X, and E <= tail eigenvalue sum of A + tail eigenvalue sum of B. The bound is for ideal projection, not float rounding. This is a concrete application of common subspaces, not a wireless model or its neural/Chebyshev pipeline. Dense eigensolve overhead is offline.

Original practical contribution is a hybrid tile candidate selection with asymmetric (r,s), nonnegativity, per-channel/dark/peak error gates and paid sparse coefficient indexing. Avoid blindly forcing common subspace. For bilinear sampling, max absolute component texel error bounds any convex interpolation within the same tile (separable factor interpolation also commutes), absent quantization/reordering effects. Bound does not cover bicubic negative weights, cross-tile addressing, normal maps, gamma/tone mapping, mip streaming, or downstream shading.

## Witness
`node experiment.js > results.json`. 280 deterministic 16x16 RGB tiles (40 each) x7 classes. Inputs and stored factors/core are float32; operations in binary64 simulation. Budget 256 float32-word equivalents (1024 bytes) vs raw 768 (3072 bytes), excluding per-tile headers/metadata. Joint payload 16(r+s)+3rs words. Independent rank matrices use singular amplitude folded into right vectors, 32 words/rank, greedy rank allocation by discarded eigenvalues. One-sided common basis uses 64r words, both directions tested. Sparse 2D DCT uses analytic basis, float32 coefficient and uint16 index (1.5 words), and a separate unrealistically favorable free-index DCT oracle. No claim against actual BC6H/BC7, PNG/EXR, conventional lightmap compression or GPU residency.

For each family inspect equal 1024-byte (approx) budget result and lowest-cost admissible searched candidate, rejecting if any channel NRMSE>2%, any normalized peak error>3.5%, any dark-sensitive relative error>10% using denominator |texel|+0.02*channelPeak, or negative reconstructed values beyond -1e-7. Among acceptable tested representations select lower storage then MAC count; raw if none. Rank candidates and DCT prefixes not globally exhaustive for all possible bases. Sample comparisons on 193,200 independent random bilinear positions across full-budget alternatives and selected compressed candidates: zero texel-max error bound violations. 15,960 joint rank-pair bound checks: zero observed violations.

| sample family | joint chosen | independent chosen | DCT chosen | raw | mean selected words |
|---|---:|---:|---:|---:|---:|
| shared smooth factors |38|0|2|0|122.775|
| differing channel mixes of shared factors |38|0|2|0|175.675|
| disjoint random channel factors |0|40|0|0|192|
| rotated hard edges |6|0|2|32|635.875|
| speckle |0|0|0|40|768|
| HDR spots |0|0|0|40|768|
| noisy shared |8|0|32|0|111.05|

Overall 168/280 compressed, 112 raw; mean 396.196 words vs 768 raw across this deliberately mixed synthetic suite (48.4% storage reduction before metadata). Joint 90, independent 40, DCT 38. Joint minimum passing shared family 123 words vs one-sided 192; paid DCT mean 164.06, optimistic free-index DCT mean109.38 (shows finite index overhead matters). Differing factor mixes joint176, one-sided256, paid DCT220.5 across 37 passes; actual disjoint factors joint fails all, independent192 exact to float32-scale. Noisy shared DCT wins more often, and raw protects high-rank or high-dynamic peaks.

Full-budget joint 3rs MAC per sampled RGB pixel vs independent sum of ranks (8), one-sided 3r, DCT terms (170); direct sample uses additional basis interpolation/fetches, not a hardware speedup. Offline decode back into ordinary GPU texture would retain disk-size benefit only, not GPU memory savings. Quantized, mip-aware compressed or on-demand decoder would need actual engine/GPU tests, conventional texture codec comparison, atlas seams, directional illumination and sampling mode tests. No real game asset or visual study.

**Hold:** investigate using actual nonnegative baked incident-light tiles, compare established texture compression and decode overhead. Potential conditional archive/material-authoring representation, no automatic engine integration.
