# GRH Lib: spectrally identical transient amplification (round 26)
8 distinct original Lib modules, 2000 selected lines. Proposed222/495. lsernau/grh-lean pin72fead102f663d5c7a407964a13dc0cf9d977207, prefix grh/src/Lib/. Source-only.
```
Adelic/TraceFormula/LineDeterminant.lean aa71d259f7917685a5460782ed8dd258f81a63fa L1–250,41–100,148–188
Adelic/TraceFormula/ReduciblePolynomials.lean f5b82378ce1ab3cbadf16c049c762c4cc6af12ed L1–250
Adelic/TraceFormula/ChangingSigns.lean 342bd2265813c98780ff6f2283f7ed9315897038 L1–250
DiscreteSeries/CuspKernel.lean f6b69cc94b37e0cd617e1ad43b3837d189b8d54b L1–250,66–102
DiscreteSeries/Theta/FockDualPair.lean 9d13e574b545a0614257057061dab455c74f5f90 L1–250
GLn/Dual.lean 4d84ecf2420eb07eefcfebde271b67feec5b0605 L1–250
Cohomology/ProperBaseChange/LineCharts.lean 19c55921c5a4f5de582bc328cc8b66f5b1a1f891 L1–250
Weil/DualPair/MixedModel.lean 0c67ee04dfefa693171c0d8ddfd7ddfabf967248 L1–250
```
LineDeterminant trace-power decomposition/equality of spectrum from exact moments does not guarantee transient damping. Calculated A=[[.9,1],[0,.9]], B=.9I: traces2*.9^n, spectral radius.9 both, A^n off-diagonal n*.9^(n−1). ||A^9||₂=3.912567, ||B^9||=.38742049, over10x transient amplification. Ordinary singular/energy norm and actual sequence tests required; not evidence of existing native bug. CuspKernel translate L1 control, ideal Gaussian δ=.1σ TV=2Φ(.05)−1=.0398776 (10.17 linear code), tight [0,1] signal bound. Ordinary analytic derivative or continuous CDF stronger baseline. HOLD numerical QA only, no engine or measured visual claim.
