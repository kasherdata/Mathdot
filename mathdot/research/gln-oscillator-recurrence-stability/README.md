# GLn r51 — compressed oscillatory recurrence (REJECT)
Pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 new FiniteCovers selected modules1228 lines, canonical4252 unchanged; exact exclusions. VandermondeRecurrence L14–23 exact modal annihilator inspires compressing sum of waves into order2K recurrence. Calculated 192 cases K2/4/8 × spread.45–3Hz or clustered.9–1.1Hz ×32,16 points×600 frames60Hz, reference analytic h and slopes. F32 separately rounded/F64 recurrence vs ordinary F32 per-mode oscillator normalized every60. Any point failure >.1mm height or>.005 slope. F32 K2 spread median600 censored14/32 fail by600, cluster median84.5 all fail; K4 median14 all fail; K8 median17 all fail. F64 K4 spread survives, cluster18/32 fail median570.5; K8 all64 fail by38 frames median35–36, >2 codes by median39–40. Ordinary over1,843,200 samples max height1.81e−7m slope1.72e−6 display code .000929 no failure. Aggregate needs6K history per point vs ordinary shared2K time state+precomputed spatial phases. LCG0x76b31d2f 1664525,1013904223. For spread f=.45+(j+.15+.7u)*2.55/K, cluster .9+.2u, amplitude=.002+.009u, |k|=2π/(.25+1.25u), dir,phase2πu, positions (i%4,floor(i/4))*.05. Polynomial product(z²−2cosω z+1), initial2K exact sample history cast, recurrence separate rounded. Display255*sRGB((.03+max(0,n·H)^64)/(1+.03+max(...)^64)), H normalize(.2,.97,−.12), n normalize(−dx,1,−dz). Ordinary wins, no render/GPU/novel theorem claim.
Paths GaussianModel/FiniteCovers:
Cells/BallVolumes.lean 56c557788c0eed1a1fd899a6233bf7d4ee27b144 L1–120
Cells/FinePartitions.lean b73029982764758f8c4e5804c9583bc2c465108a L1–120
Cells/LinearFlows.lean 2a69d348f026a052ee39a178afbed93f3c548cea L1–120
CostFunction/Crossings/SubmodularFunctions.lean 5b9d1a90edd2a93761ddf6aac05e007394bd39a3 L1–120
CostFunction/BaseFibreExchange/PartitionsAndJets.lean f1c943d1ff79a7717260c33d79acd0cb17313ba0 L1–119
CostFunction/TestFunctions/RoundedErrors.lean 29b005550082a1c2b48f79b9df2c15b5cd484240 L1–96
IsolatedValues/DitheredDigits/Digits.lean d0a98e66fabe48752c66a4d0f03569af5d1e56f1 L1–120
IsolatedValues/DitheredDigits/AdaptedCharts.lean ce6bae340813dba4885494835843ce327d134b21 L1–120
IsolatedValues/Cells/RoundedCells.lean 06232f3801aa940402bfb7851d42920bb36c2045 L1–120
Diffusion/AmbientCurves.lean fcb9c8d0270bdc7b6ea7ba19a45147d0052e353e L1–22
IsolatedValues/Poles/VandermondeRecurrence.lean f09e052a8aace9d904c56b5f41e68a0b8eccd51c L1–76
IsolatedValues/Poles/VandermondeSums.lean 022fb78fbee858f7ad4dd9095d6f787050ce41f9 L1–75
