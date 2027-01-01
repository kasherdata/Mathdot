# GRH Lib: heterogeneous transmittance (round43)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct1988 nontrailing lines seven L1–250, NormTheorems238; cumulative358/495.
- Adelic/Adeles/Basic.lean 8f1e3814be70f8f78ec1c562ad704deb57906bf6 L107–174
- Adelic/Hecke/Basic.lean 9b5986af75627dc49100dcd51dd4eaa3b69fd210 L54–93,149–214
- Adelic/Landherr.lean 61e6be188613eaef2b0ce1a5f23b1994fa969731 L62–128,202–239
- Adelic/Unitary/CongruenceLevels.lean b914c959127f6a07b2accb3e341ba8a1f4ce59b8 L91–113,148–201
- ClassField/HeckeCharacter/Basic.lean de96940769276be34e8102c5d707a597b18bd1b7 L58–118,235–246
- ClassField/HeckeL/EulerProduct.lean f12a472f9f6eeac9536204117a9eb5910213c8ec L173–201,224–248
- ClassField/HeckeL/ContinuationAtOne.lean 21cf186980f4f7dae787612e77c684cc1c38b8ca L66–108,200–218
- ClassField/Global/NormTheorems.lean 55ee62158376cf3c0b5dafa404dd6a9023744166 L64–134,162–175

EulerProduct log-product series. T=∏(1−a_i), S=Σ(a+a²/2), B=Σa³/[3(1−a)], opacity approximation error≤exp(−S)(1−exp(−B)). 4608 calculated sets thin1e−5..1.1e−4, mixed U^4*.025, opaque U^6*.55 ×32/128/512/1024 layers×384. Separately rounded F32 and half round nearest vs ideal double, not hardware. Thin1024 half RMS.059648 max.062496, F32 product7.48e−7, log accumulation2.45e−8, polynomial1.18e−10. Mixed128 half.001438 F32.000000184 log.0000000584 polynomial.0000270. Opaque32 polynomial RMS.007384 max.02356; 1-code guard admitted56/384 and all others4280/4608, zero observed bound misses. Ordinary F32 product/log1p strong; guard divisions/exponent not measured cheaper. HOLD only low-alpha transmittance specialist if actual half loss, no colored order-dependent blend/OIT, GPU/visual/proof verification.
