# Certified direct-only F82 angular specialist — research-only HOLD

At actual Radeon native Forward+ co-located calibration, both F82 direct and environment implementation parity passed: 450 channels each, max direct parity .000559731, env ABC .000489573; negative controls direct0/env .000122; ramp .000390625. This does NOT establish physical superiority. Synthetic ideal conductor grid showed 12/90 direct and104/450 environment strict physical regressions. Existing F82 remains explicit opt-in, off by default. Here we test a new, separate authored angular selector without engine changes.

## Exact proof

For a constant RGB conductor optical index n+ik, define physical unpolarized Fresnel T(c), legacy Schlick S(c)=F0+(1−F0)(1−c)^5, and corrected polynomial P(c)=S(c)−a*c*(1−c)^6 with existing conservative coefficient limits. Squared error difference is (P−S)*(P+S−2T). For c∈(0,1) and nonzero a, sign of P−S is opposite sign of a. Thus for a>0 it suffices S−T−a*b/2≥0; for a<0 require ≤0. Require each of three channels independently. A final [0,1] clamp cannot worsen distance to true reflectance in [0,1].

The selector uses 2^-80 dyadic fixed-point interval arithmetic as BigInt. Source finite binary64 optical constants converted by exact bit decomposition and outward ticks; all arithmetic uses integer floor/ceil, integer square-root floor/ceil, known nonnegative/range constraints. No hardware floating rounding assumed inside proof. Endpoint c intervals dyadic, subdivide until certified or rejected/unknown (depth14 default, max18; budget100k default, cap250k visits, no partial result on cap). An internal denominator interval containing zero means subdivide/refuse, never assume positivity. Source n,k only [.01,16] finite three-vectors, no inferred optical constants from F0. Accepted bands require ideal sign inequality with margin 1e−5 and absolute correction >=1e−5 in every channel. Outside band use unchanged Schlick. Includes exact endpoints of accepted closed intervals; no whole-material certificate asserted. Endpoint output dyadic exactly representable binary64 and binary32 at depth<=18. Optional robust mode requires a direct ideal absolute-error reduction lower bound >=.002 in **every** channel using exact interval absolute values; conditionally preserves strict improvement under two independent ≤.001 output errors, not a hardware guarantee. No authored jitter/angle error or measured optical uncertainty is certified here.

Primary basis: Lazányi and Szirmay-Kalos, Fresnel Term Approximations for Metals, 2005, https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content ; Hoffman 2019 https://doi.org/10.2312/mam.20191305 ; existing Mathdot F82 calibration at review/f82-native-calibration-colocated, exact code `servers/rendering/storage/metal_f82_inc.glsl`. Exact interval implementation original, no novelty claim. Optical triples synthetic RGB complex indices (not named measured metals, not spectral colorimetry).

## Direct results

One certified interval each, in cosine space (not uniform incidence-angle measure):
- high F0 [.005371,.225159], 21.98% coverage; robust [.026245,.215088],18.88%.
- mid F0 [.000122,.873962],87.38%; robust [.000916,.678406],67.75%.
- low F0 [.139893,.180786],4.09%; robust none.
- mixed channels [.016235,.820435],80.42%; robust [.026001,.521484],49.55%.
- edge-negative [.001160,.233948],23.28%; robust [.005859,.228394],22.25%.

Independent complex-index Fresnel implementation (complex sqrt/reflection, not interval real formula) sampled 274105 total angles including endpoints, 16 held-out optical tuples, 120375 selected, zero physical channel violations. Four robust bands also tested on 50000+ additional angles, zero violations with observed minimum accepted absolute error reduction >=.002107. Even mid/mixed sampled native grid did not justify whole-material selection: dense ideal samples mixed had 585 strict regressions under always-on; direct interval proof conservatively refuses unresolved regions. Invalid/NaN/out-of-range constants and tiny budget all refused. This is exact ideal mathematical certificate, not native shader-output proof or a measured-material claim.

## Environment cancellation counterexample

Do NOT use direct angular selection for environment or claim full material correctness. Nonnegative weights preserve pointwise *signed* ordering but absolute error dominance does not commute with weighted integration when errors cancel. Example baseline errors −1,+1 cancel, candidate −1,0 is pointwise no worse but integrated worse.

Independent GGX Schlick-geometry quadrature (native F0 compensation convention), splitting azimuth at band boundaries and radial at crossing changes, 450 channels q24/48/96; convergence max2.08e−7 and zero unconverged. Angular-gated ideal direct Fresnel still worsened **38** integrated channels, worst previous .00033352→.00496367 (edge-negative, c=.05 r=.55 blue), delta .00463015. Robust direct bands still **19** integrated regressions, same worst previous .00033352→.00476175. Both no >.005 but strict proof fails. This hypothetical gated integral is not the existing ABC baked full F82 option, and cannot be evaluated by merely applying direct band at NoV. Full flag still separately authored, never auto-enable. Similar multi-light signed cancellation can defeat per-light physical improvements in aggregate. No native or GPU claim.

## Reproduce

```sh
node fixture.mjs > direct-result.json
node environment_fixture.mjs > env-result.json
node environment_fixture.mjs --robust > env-robust-result.json
```
Standalone CPU JS, bounded exact certificate; environment quadrature only a sampled negative control, not a universal bound. Combined results included. No engine/default changes. See DIRECT_ONLY_DESIGN.md for possible future opt-in integration, deliberately HOLD.
