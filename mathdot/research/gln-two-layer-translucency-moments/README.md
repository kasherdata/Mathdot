# GLn: two translucent layer moment reconstruction (round43)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1329 lines, canonical4252 unchanged. Source-only.
- Cycles/FullRank.lean 30ab9eb161d7371c1de33445e24e4a8f479398c1 L1–120
- Cycles/FullRankLattices.lean 2cdab72969e0810273c5d4e7d6834bf27a7b6031 L1–120
- Cycles/Horocycle.lean 4f59061fdaab20c13ec34fe8b1b4592153de8a52 L1–120
- Cycles/LabelTest.lean 658e976ae09dd1bcffb2d840fceaa1a1ab36faeb L1–120
- Cycles/Lattices.lean 0636a7cb2f93af0407aaf618426c858ba2341c03 L1–120
- Cycles/LatticesOfEachRank.lean 26089617c9733a6ccafff2d360dce1417a608559 L1–120
- Cycles/Peaks.lean de756d64bfbc3e127ef6f8e33461eb984190dc2f L1–120
- Cycles/PoincareSeries.lean 2c8af4cb71753d84b264519b2f389be03b68f097 L1–120
- Cycles/Tube/AdelicLattice.lean 74fe4b45057e79a019b0103d922155cb117c7535 L1–120
- Cycles/Tube/Label.lean bca43669ad19058699d54a69a26791c21838ad1e L1–72
- Cycles/Vanishing.lean c9693181889af2d777de6a600bcee04afae68286 L1–109
- Cycles/Wall/Restriction.lean 57b2549ac8c1367b5c040864d8ca26de268e2817 L1–68

LabelTest L15–23 recurrence and FullRank L70–81: exactly two layers, τ=−log(1−α), m0..3=Στ z^k,c0,c1=Στ RGB z^k; D=m0m2−m1²,s=(m0m3−m1m2)/D,p=(m1m3−m2²)/D, roots two depths, weights/colors 2×2 solve exact alpha order. 10240 synthetic,2048 per depth sep [.0001,.001],[.001,.01],[.01,.05],[.05,.3],[.3,.8], τ uniform.025–2,color[0,1]. Strong ordinary weighted blend (1−z)^k, k0–4 floor.01, exact sorted K2 reference. FP32 separate rounded guard D/m0²>1e−4+physical checks medium2026/2048 accepted, zero admitted >8/255, fallback RMS.00520 vs best weighted.05206; far2048/2048 RMS4.50e−7 vs .05529. Close .01–.05 850/2048 accepted29>8/255, .001 guard rejects entire close group. Double tiny sep62/1836 false accepts. Three-layer4096 random .001+physical admits3782, 1646 >8/255, max.302, so exact count essential. 10 float moments+count vs sorted two RGBA+depth10. HOLD known Prony/moment OIT for exactly two separated authored layers only if measured additive benefit; exact sort, actual hardware precision/storage, no generic hair/smoke, timing/visual/proof claim.
