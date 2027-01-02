# Anthropic formal-math r10 — cached light mixture (REJECT)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b.12 distinct selected files876 lines,116/6480. Distance/Mixture/Reweight and Pmf/Weighted motivate ordinary defensive mixture pγ=γq+(1−γ)s, q current unoccluded proposal, s stale visibility weighted, ratio cap q/p≤2 using γ=max(0,(.5−min s/q)/(1−min s/q)) if min<.5. Calculated4096 synthetic64-light pixels8 samples,1024 each stable/small drift/moving occluder/newly unblocked bright. Stratified code RMS current2.352/2.119/3.282/1.977; stale.260/1.735/12.696/15.056; fixedγ.5 1.297/1.457/3.844/3.313; ratio2 1.204/1.406/3.973/3.790, avgγ.463/.464/.463/.431; γ.25 .944/1.418/6.009/6.198; γ.75 1.544/1.675/3.170/2.476. IID SD ratio2 .851/.924/1.951/3.005 vs current1.513/1.547/1.515/1.462. 2 current pilot+6 adaptive samples IID RMS2.639/2.657/8.211/6.874, missed336/1024 moving193/1024 bright. Seed0xf37c21aa LCG1664525+1013904223. start=floor64u,width=5+floor35u,shift=6+floor30u,U=3+17u. w=exp(−4+8u), old visibility outside width .75+.25u else .01+.18u. g0 equal old,g1 clamp(old+(u−.5)*.4),g2/3 shift independently. g3 j=start w×100 old=.01/current1. q=w/sum, f=Uq current, s normalize q(.02+.98old).8 IID plus8 stratified CDF shared, estimate mean f/p, compare D=sum f tone/sRGB; variance=(Σf²/p−F²)/8. Pilot first2 q, rest choose q if mismatch>.25 else .1q+.9s. Ratio bound not variance or appearance guarantee. Ordinary invalidation/current proposal stronger, precompute cost not measured, no native/render/GPU/proof claim.
Paths lattices/proof/QL/Prob:
Distance/Mixture.lean ebd9afa7caf6c840aa0b1dc872cd1c33194f5af3 L33–52
Distance/Reweight.lean fb254abe91be0678518092fe9e06faca9b41c316 L18–41
Measure/JointDensity.lean 4105704a28ec463394d149735fb16b0c390ecaf0 L24–37
Measure/Mixture.lean 6b5097202e5653e7b0bff2b48c88338437511887 L24–33,47–60
Measure/PiMix.lean 05c6041de59335b09cefc6512a1c74c6d2d899f4 L25–33
Pmf/Expect.lean c54971b622880badb069ca49614d30bb1da409db L23–53
Pmf/Weighted.lean aa95431ae463dcde9f238508c53d9846163c879f L24–53
Sampling/Inversion.lean d95224b35dcc057f3d3f4b8b4181b377fd3ddfd7 L21–41
Sampling/Reject.lean 6ab7c17dac28daaa4756567112608f71ecd659f9 L27–60
Tail/Variance.lean 14d4f1c42a4b2d7173e141347ae08b76b57a9121 L26–30,65–78
Tail/Chebyshev.lean 9c0699d4f25a4fc802989cccfa3c9f5132619b08 L16–26,37–61
Coupling/Functional.lean e3d382fa01d0c365e96f9e939d5efb33c4237734 L28–40,53–68
