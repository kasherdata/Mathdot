# Anthropic formal-math r8 — bright fog cutoff (HOLD ordinary radiance-aware)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b,12 distinct1032 selected lines cumulative92/6480. Exp L29–56 dyadic bound τ≥.694·8 guarantees T≤1/256 but not small visible radiance. 4096 scalar synthetic volume rays×96 exact constant-light segments, four equal regimes. Oracle full, ordinary T≤1/255, source dyadic, ordinary radiance-aware display bound D(C+TM)−D(C)≤1 code with whole-ray conservative remaining max M including sky. Source mean steps96/49.985/20.769/13.284, ordinary96/49.911/20.739/13.261; source first2 max0/.2735 codes, bright groups964/1024 and1024/1024 >1code max9.134/81.710. Radiance-aware mean96/38.756/30.183/24.769, all4096≤1 code max0/.7437/.7547/.8617. Full393216 steps, ordinary184229, source184359, radiance-aware194260 (50.6% fewer than full,5.45% more than ordinary cutoff). Seed0x7bda2197 LCG1664525+1013904223, g=i%4, sky=[.1,.8,4,25][g](.2+.8u); τ=[.015,.09,.22,.35][g](.25+2u)(j<70?1:.65), q g0=.08+.3u, g1=.25+1.5u, g2 j>23?1+18u:.03+.4u, g3 j>15?10+70u:.002+.035u. alpha=−expm1(−τ), C+=T alpha q, T=exp(−sumτ), exact C+T sky, truncate all residual. D(x)=255*sRGB(x/(1+x)). Reject source dyadic opacity alone; HOLD ordinary conservative radiance cutoff if M cheap/precomputed; per-step maps/certification cost and HDR colored scene not tested. Simulated code output not rendered/GPU evidence, no theorem verification.
Relative lattices/proof/QL:
Num/App/Basic.lean f2e6a99da066180a62ae9e4e40107b6a4c3ee1ea L26–46
Num/App/FloorLog.lean 1f0b5596e0cadd7452eaba9ffa7717721e1b5584 L23–33
Num/App/Functions.lean d05a93548fa9c1c7921c673e0cb54a3275be4369 L72–74
Num/App/PartialSums.lean 0003c44bd684231fcf36e96f7fb23ab12ec51b35 L22–35,63–66
Num/Real/Error.lean f394cf7691ad9a665c024ec5a98075aeeb97dc2c L20–37,48–75
Num/Real/Log.lean 698e3edf8efaf04661f89364c182727adcaf91bd L44–80
Num/Real/LogNear.lean a6feb5bf90ed607dca603b77fb532d9c2273ecfa L17,37–51,63–97
Num/Real/Root.lean 7f2c2b57e73e4b08fcc03413a363b07aed5ff62e L22–34,88–97
Num/Special/Exp.lean 3dd2068dd6027abb37ae0f9cb2d1d58d6a9d9f1b L29–56
Num/Special/ExpIntegers.lean 5e0371bdf22d1cfdc7d2cc59af66ee03ad984c6d L26–29,55–79
Num/Special/Trig.lean baedf8182a7d63fe41cf8c6023b5bfe9d67a53af L35–55
Num/Series/Harmonic.lean 1c13d928754e40fa628ac475197ee5851b8fcaa2 L31–48
