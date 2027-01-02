# GRH Lean — filtered-height derivatives (REJECT novel method)

Public pinned source `lsernau/grh-lean` at `72fead102f663d5c7a407964a13dc0cf9d977207`. Ten exact source names and blob identities absent from all 53 central GRH README studies checked by the lane. Total 2,507 returned selected lines. The previous study directly accounted 416/495 against its inventory; these ten are new against the checked README set, but the full underlying inventory was not independently reconciled and no new verified canonical count is asserted. Not theorem/proof verification.

## Ordinary method first
`RightDerivatives.lean` L418–455 uses continuity, smooth compactly supported kernel, invariant Haar integration and differentiable group curve to place a convolution derivative on the kernel; L486–502 extends to the derivative operator. Root verified the exact pinned source identity and relevant statement. In Euclidean/circular surface filtering the ordinary established derivative-of-convolution identity is the baseline: ∇(K*f)=(∇K)*f, even when f has a crease. This may help author prefiltered height gradients, not infer unknown detail.

Calculated circle control: normalized measure dt/(2π), f(t)=|t| on [−π,π], K(t)=1+cos t. Orthogonality gives (K*f)(x)=π/2−(2/π)cos x and derivative (2/π)sin x. Centered finite difference at spacing δ multiplies by sinδ/δ, with max error at x=π/2. Root independently reproduced 0.00106050 (δ=.1), 0.02619622 (.5), 0.10092271 (1); analytic derivative/ordinary derivative convolution exactly zero in exact arithmetic. `verify.py` records the calculation. Coarse finite differences are weaker than the ordinary analytic/prefiltered derivative baseline.

**REJECT a new runtime algorithm**; retain normal ordinary filtering for authored height derivatives, not a new graphics, actual shader, GPU or visible result.

## Source anchors (relative to `grh/src/Lib`)
- `DiscreteSeries/Rigidity/KernelFixes.lean` 2a41b692a2e3af63716d039f57acd193e848e6cc L1–250
- `CM/FiniteLattices.lean` c612327f8e3543e355ffb52d13f31cab9e1d909d L1–189
- `General/Measure/HaarNormalisation.lean` 5e9284e0dc623eefad869754b3f6b77efa0cf5b6 L1–227
- `General/Topology.lean` a2def398631d6f376e80b68a111ceeafb02f156c L1–178
- `DiscreteSeries/FlenstedJensen/RightDerivatives.lean` 39a5874f326515ad9767ed95151205ff0c3803e4 L1–508; relevant L418–455,486–502
- `Weil/Periods/Grading.lean` 77f64a8fd4f8a030b7fbb8d71f660699b21e1c44 L1–250
- `DiscreteSeries/Bruhat/FloorMeasures.lean` fc48f529cd5b30da79df5be4480440cc607a2317 L1–250
- `General/Algebra/SeriesBounds.lean` 6159c8a0a2ded255945fd2bb9d1a9710eafe8fa5 L1–250
- `Weil/Seesaw.lean` 0d000bcb34b64b0463cd78cc76191b43a991190f L1–250
- `General/Algebra/AbsIntegrallyClosed.lean` 5deaf5903619da343ab187e4349f8ed2ceed4f39 L1–155
