# GRH source screen: weighted radiosity tail budget

Eight distinct paths after182, proposed190/495, 2160 selected returned lines. Source-screening, not proof verification. Weighted walk estimate inspires independent ordinary nonnegative-matrix estimate: if B=e+T B, T>=0, positive w and checked T w<=q w, q<1, the tail after0..K terms componentwise <=max_i(e_i/w_i)*q^(K+1)/(1-q)*w (assuming nonnegative e). Follows directly by induction. Calculated 2-patch example T=[[0,.95],[.1,0]],e=(1,1),K=4: unweighted max-row .95 tail bound15.4756; w=(sqrt9.5,1),q=sqrt(.095)=.3082207 first-patch bound .0123938, exact tail .0104211. Not a perceptual bound; ordinary Perron scaling, power iteration, progressive radiosity, hierarchical or exact small solve already strong comparators (Cohen et al 1988 https://www.cs.princeton.edu/courses/archive/fall10/cos526/papers/cohen88.pdf). Static diffuse form factors with rigorously checked upper bound only, not dynamic specular/GI estimation, no FP certificate or GPU timing. No engine or Cloud Claude GI changes. HOLD for measured real bake bottleneck.

Exact pin72fead102f663d5c7a407964a13dc0cf9d977207, prefix grh/src/Lib/.
```
SiegelWeil/UnramifiedSeries/RallisSeries.lean 1f78ef24f80cb3204bf83617e47c5cd4fd6ea82e L1–420,84–164,246–287,361–420
SiegelWeil/UnramifiedSeries/VacuumCoefficients.lean e692143d67a9ed558a9ba1ad3dede1d0af900603 L1–420,75–156,189–213,214–279,339–378
Weil/Unramified/HeckeGL.lean 9fd08150f24782c1dfe2b61c8e21d87de0d1c943 L1–180,75–136,137–167
Weil/Unramified/HeckeTransfer.lean a8150176564ae56d5db55f266983019b70a10c4e L1–180,87–137,161–180
Weil/Unramified/SplitHecke.lean acd34f0868eb3ba3e1735e7126ce64aeee83cbf2 L1–420,128–174,204–221,247–275,276–365
Weil/Periods/StringPowers.lean c5a3c285ff1f31f055a6a8b21d8b208ad705fead L1–180,47–89,90–164
Weil/Periods/GradedLattice.lean 33df5482588d18101d3a8f0e047dc2de2e5c6662 L1–180,45–105,132–180
Weil/Periods/PointLattice.lean dca4284608c7efe57f344505c457d520c16761a5 L1–180,79–130,139–180
```
