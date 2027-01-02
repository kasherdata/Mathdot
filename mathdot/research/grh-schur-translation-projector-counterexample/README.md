# GRH source screen — translation reproducer counterexample (REJECT)
Pinned public source lsernau/grh-lean `72fead102f663d5c7a407964a13dc0cf9d977207`. Eight original paths screened L1–250 (2,000 returned lines), plus SchurBound L251–440 (190). The reviewer matched 408 exact source SHA identities in 52 existing central GRH README studies against the untruncated 495-file Lib inventory; these eight are absent from that matched set, bringing directly accounted identities to 416/495. The earlier declared 454 total and remaining 46 historical identities have not been reconciled, so 462/495 is only provisional, not a verified count. No proofs were verified.

## Potential transfer and ordinary reference
Could a common band-limited kernel supply a correlation shortcut for different textures, deformation patterns or temporal re-use? The Schur kernel argument defines a stronger reproducing property (SchurBound L25–28), uses a convolution sandwich in L290–309, and obtains a correlation identity at L258–265,340–347. A mere Fourier-band projector is not sufficient. Ordinary per-signal DFT power-spectrum autocorrelation and local history rejection already provide the baseline.

**Exact calculated counterexample:** normalized Haar measure dt/(2π) on the circle, real even kernel ψ(t)=2cos(t)+2cos(2t), with ψ(0)=4. Its Fourier coefficients are 1 at ±1, ±2 and zero elsewhere, so convolution by ψ is an idempotent Fourier projector. Both F(t)=cos(t) and G(t)=cos(2t) are reproduced; their squared norm is 1/2 by orthogonality. At shift s=π/2 their exact normalized autocorrelations are (1/2)cos(s)=0 and (1/2)cos(2s)=−1/2. A common-kernel factor ψ(s)/ψ(0)·1/2 would give −1/4 for both, absolute error 1/4. The Fourier phase of ψ*δ_s*ψ differs by mode, so the counterexample does not meet the actual stronger Schur hypotheses. No contradiction of the source theorem. Ordinary signal-dependent autocorrelation is correct.

Disposition: **REJECT direct graphics transfer** from these selections; no useful new feature, no render/benchmark/visual claim. Source themes of special Haar measures or frame-fibre geometry are not automatically ordinary mesh geometry. Avoid duplicating prior translation-history research.

## Exact source anchors
All relative to `grh/src/Lib/` at pinned commit.
- DiscreteSeries/Bessel/Basic.lean 435d25e2fc281839f52937bc143372639596b23a L4–37,67–116,131–174
- DiscreteSeries/Bessel/FrameFibre.lean f81bfa5ab77ea641c82fe2854a1f57a575a3f46e L4–35,80–109,162–199,237–250
- DiscreteSeries/Bessel/SchurBound.lean bb0fd13cdf3afc0a9c4ca1e1e4691de760a8ad39 L25–35,258–309,340–347,380–415
- DiscreteSeries/Bessel/UnipotentHaarMeasure.lean 4722fa0d847d69a62cb5bb3db275a6cad5b2522d L4–37,95–137,203–250
- DiscreteSeries/Bruhat/FourierKernels.lean 533f102edb2fec97ed314eb55a9b2bf1d109df17 L7–31,38–97,118–151,167–201
- DiscreteSeries/Bruhat/QuadricBlocks.lean 1aa122d2bb983fb9d8c93189d48c7725f5d67039 L4–33,87–105,138–169,224–250
- DiscreteSeries/Haar/GramFibre.lean 80acbd642d229712f0f79638fe4b3c8f879b781d L4–35,134–180,195–239
- Weil/Periods/BesselIntegral.lean 5c88c1374df61496da301cb097bfd4c6091cf7f0 L4–37,69–133,204–250.
