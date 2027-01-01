# GRH Lib: energy polarization diagnostic (round37)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct L1–250,2000 lines, cumulative310/495, source-only.
- SiegelWeil/SingularForms/CentreCoefficients.lean 19130f42f3a1d6ac04880b489821b2181c270000 L74–134,225–234
- SiegelWeil/SingularForms/UnimodularCoefficients.lean c7334466a240a315f88132aecb7017d7c6f76538 L138–163,193–240
- SiegelWeil/Formula/LagrangianZeroTerms.lean a2446b75fefb3c59f50934d7b2694c93d6cba85b L98–145,193–241
- Weil/TameGaussSum.lean eb0625dddc3fa2fdd58b9dececfe955851070ff4 L60–89,141–154
- PadicComparison/Crystalline/DividedPowerEnvelope.lean c2419d222bb3e421a300468433e166083c913fbe L96–123,201–225
- PadicHodge/Limit/TraceLimit.lean 69287d79383c631e7b3e26846ca49ec036f0339e L99–157,229–250
- Shimura/CongruenceRelation/KernelReduction.lean 55e106c969158b3ea7f6378073e092ed47779274 L65–97,155–211
- Shimura/AbelianScheme/Pairings.lean f7b2a2390753ab322ff863093beb6d39ff368cad L116–143,169–173

Real energy polarization is ordinary central mixed Hessian. 512 seeded 3D K=AᵀA+I, E=10+.5xᵀKx+a(v·x)^3+b(v·x)^4, exact Hessian K+(6a(v·x)+12b(v·x)^2)vvᵀ. 3 off-diagonal×5 step sizes=7680 calculated, energy/force separately rounded to F32 then double differences. h=.03 one-sided RMS.028585, central energy.001195, ordinary central force derivative .000630; h=.003 one side .06110, central .015279, force .000006549; h=.001 central .13754. Remove offset10 before rounding h=.003 central .000071858; f64 energy .000011811. Direct analytic/AD Hessian or force derivative stronger. REJECT novel optimization, HOLD conventional diagnostic, not actual physics solver or hardware.
