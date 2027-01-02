# GLn r52 — global light thinning (REJECT)
Pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 new selected sources1271 lines, canonical4252 unchanged; exact prior exclusions. RandomThinning L8–10,73–86 inspires global 16/64 selection scaled×4, not theorem for rendering. 64² planar receiver, four seeds each broad/mixed/narrow point height. Fit on disjoint16² via greedy discrepancy plus4 swap passes. Ordinary random16, 4×4 spatial cluster flux center/sumRGB, ordinary 8×8 tiles top16 at center plus omitted diffuse tail bilinear four corners. Calculated pixel max-channel display code RMS broad random6.984/balanced1.699/cluster1.139/tile-tail.0634, mixed23.589/14.440/11.888/.2707, narrow35.186/24.623/21.713/.3081; balanced narrow12276/16384 >10 codes, tile-tail0. Reweighted channels .5–1.5 same selection balanced3.335/15.897/25.816 vs recomputed cluster1.263/12.475/22.400 and local .0638/.2856/.3203; tile-tail max<1.27 all six. Full262144 evaluations, tile65536 local+4096 ranking+12288 corners=81920; not GPU timing. Only smooth unoccluded diffuse, no normals/specular/shadows. Seed LCG1664525/1013904223 four0x5b6e1241,0x817a34f2,0xe93d234f,0x115aa823 each regime. x/y=-1+2u, h broad .5+.7u narrow .06+.12u mixed alternating .07+.15u and .5+.7u; I=.001+.004u, RGB=I(.3+.7u). contrib RGB*h/(r²+h²)^1.5. Display255*sRGB((.02+max(v,0))/(1+.02+max(v,0))). Training/test centered [-1,1]². Greedy minimize SSE to (iter+1)/64 full at training RGB, swap deterministic final full/4; random Fisher–Yates. Cluster uses summed RGB weights. Recompute local metadata on intensity changes; ordinary local wins. No theorem/render/GPU verification.
Paths GaussianModel/FiniteCovers:
Shadows/Products/RandomThinning.lean 99d00fc4b4309a576d43212bd4cfad9b4b84aa8c L1–88
Shadows/Products/SheafChainRamp.lean 23aa63a5fa9191b5c586698a8d25e9f7b21e9ed5 L1–115
Shadows/Products/SlopeAdditivity.lean e47bde434bd824f30b08717af1a64bb287176a5e L1–119
Shadows/GaloisMarkings/CoherenceBound.lean 0ed3226ac1e6df89cefefcbe55c86352973ced7c L1–120
Shadows/GaloisMarkings/WindowCentres.lean 137b6c9923ac82e42e265d1705d4eedb97a200ca L1–69
Shadows/GaloisMarkings/WindowConvergence.lean cab4c79c6c700348534ec0e19711232658314e46 L1–120
Shadows/GaloisMarkings/MarkAverage.lean effb21eff4189371d0073bd131cff10b3ff94071 L1–110
Shadows/StageProbes/RandomPoint.lean f952b7323845d28712e5cca24f61e685d8fdd34e L1–103
Shadows/StageProbes/WindowLimit.lean 3e256cf3e0c30a18893f6ec08d8a2bbe48b23b5e L1–120
Shadows/SmallSubspaces/MeanPairing.lean 5725d8a2854af936401eab2c04add35c5aa905c7 L1–119
Shadows/Grading/BoundedSteps.lean 3a628784b75c17b3d1b4bdbd222ff6b837b691eb L1–68
Shadows/Grading/GradedPieces.lean 5ef37cf0827c8cfba2a865752d15936eb8ec3f81 L1–120
