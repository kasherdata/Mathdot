# GRH r51 — forward-mode procedural surface normals (HOLD)
Pin lsernau/grh-lean 72fead102f663d5c7a407964a13dc0cf9d977207.8 distinct selected modules2000 lines,422/495. GenericFibre and Map square-zero infinitesimals analogous to standard forward AD (not using p-adics). h=.005sin(kx+.3sin(ky))+.003cos(1.3ky−.2sin(kx)), local normal normalize(−hx,−hy,1). Calculated 12288 seeded coordinates k16/128/1024, separately rounded FP32 height and two-derivative dual operations versus analytic double, manual FP32 chain rule strongest ordinary and four spacings central finite difference. k16 AD RMS .000001744° manual .000001374° best FD .000228°; k128 AD .00009846° manual .00007588° best FD .003008°; k1024 AD .001909° max .017536°, manual .001515°, best FD .035022°, coarse1/256 FD114.16° RMS. Ordinary symbolic gradients stronger; AD maintainability only, no footprint prefilter or anti-alias/visual/native/GPU claim. Selected source not proof verification.
Paths relative grh/src/Lib:
GaloisRep/LocalGlobal/LocalFormTypes.lean 2f83a6738a256756d78f9e96e5a30deab6e5d7bd L129–143,183–223
LocalGL/Shintani/CosetDescent.lean af8bb57548d31582ddb98bf7b77a287454ff5964 L71–143,152–184
LocalGL/Shintani/LiftingGreenCharacters.lean 0f11f6eb8131dc081a3342c658d670df4cdf28d6 L78–126,150–164
PadicComparison/Primitive/ComparisonTheorem.lean ae9638f4c1ba3e701f55caed7e92143b9b91fcf5 L158–230
PadicComparison/Primitive/PeriodCoefficients.lean 2222b2933350a2128ce0ee56a37cccc1941dcdb7 L67–82,144–175,227–248
PadicComparison/Primitive/Periods.lean 95598115d6813477053b17373d1d4e30a5733b11 L61–121,140–173
PadicComparison/HodgeTate/GenericFibre.lean 92bda81162169eda88d488a389836a730a905956 L151–162
PadicComparison/HodgeTate/Map.lean 91afaf9c25a351d4e02cb04918eec9270e26ca42 L153–189,205–235
