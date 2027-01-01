# GRH Lib: affine orbit drift (round42)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct L1–250,2000 lines, cumulative350/495.
- ClassField/GreenbergWiles/Relations.lean 04e920c4e2097875f207daf0debf682e38776269 L142–181,204–236
- ClassField/GreenbergWiles/RelationsModL.lean 320e767d5df5cf7a7860f6901f5b4e1b0d164193 L40–87,200–239
- ClassField/GreenbergWiles/SelmerLevels.lean ae2ae32f8ee5fe68afc4924dad14016248fd7d7a L60–103,118–153
- ClassField/GreenbergWiles/SelmerRelations.lean 6b842d54b66a70db88867439ac03de5671a671c7 L52–90,175–239
- ClassField/GreenbergWiles/SplitPrimeReciprocity.lean f73538be97f146d31a8653666984884a743bbff7 L57–98,147–195
- ClassField/GaloisCohomology/TateIndexFormula.lean 75c666dddce51a6c1d4db69923188e93a7165106 L47–88,142–180
- ClassField/GaloisCohomology/KummerCyclicClasses.lean debc5e9c0509699cf0bdfe1e1fd83230d197094d L147–169,213–239
- ClassField/GaloisCohomology/TameSelmerCocycles.lean 8ae40ed62856a8148d357af84f63cfbef8a7b1e8 L122–137

TameSelmerCocycles affine action c(gh)=c(g)+ρ(g)c(h). Repeated rotation R pivot p=(12.5,−8.3)m, offset(I−R)p; F32 separate-rounded sequential vs binary powering vs ordinary direct angle kθ. 196608 steps θ=2π/120,.001,.00001, checkpoints120/1024/12000/65536. θ=2π/120 k12000 direct1.3e−21m vs sequential4.236mm/squaring3.904mm; k65536 direct3.91e−8m vs23.23mm/21.28mm, norm .99845/.99865. θ=.00001 k65536 direct.106µm vs1.998mm/.441mm, squaring at12000 worse. Ordinary absolute integer phase + analytic pivot preferred, not time-varying physics. REJECT generic new optimization, HOLD ordinary precision diagnostic only; no hardware/visible/proof claim.
