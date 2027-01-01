# GRH Lib: reflection-space correctness audit (round41)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207 prefix grh/src/Lib/. 8 distinct, 1924 nontrailing lines (six250, MarkedPairs231, WeilData193), cumulative342/495.
- Shimura/Uniformisation/TorusModel.lean 95447de1430547d5a751148dda1676e75d312e92 L106–200
- Shimura/Uniformisation/AdelicFrames.lean 1981b1c6150f2fe60e8c900b3c2f06de15d8b78d L160–185
- Shimura/Transfer/Lefschetz.lean 5fbb9997a7c07e7462260fb64b08a1c3739a4049 L65–130,189–216
- Shimura/Transfer/MarkedPairs.lean c6b7180fcd39476f69468283048b0b9e6be6628a L52–106,122–166
- Weil/Construction/WeilData.lean ceb2c06f66e704f84e22611c364b67d9a0db6aa7 L141–177
- Weil/Construction/AdelicRepresentation.lean 5b6a2897be93a262dc1987879f7faef0ec3eddcd L122–166,215–222
- Adelic/AutomorphicForms/PAdicGauge.lean 8cc51bc7053b7ee56e5402f16d6727f34de70951 L144–167,192–232
- Adelic/AutomorphicForms/SmoothAlgebraicForms.lean eae8aeee0f2ce44e750145943d80ef40c559530c L69–105,126–155

Algebraic reflection under conjugation remains involution, not Euclidean physical specular. World incident I, local normal n, S=diag(k,1,1/k). Ordinary reflect(I,normalize(S^-T n)) vs wrong S·reflect(S^-1 I,n) and wrong S n. 20480 seeded independent pairs k1/1.25/2/4/8 ×4096, double calculated. k1 error near1e−6° rounding; k1.25 conjugate RMS17.923°, max49.42°,2981>5°, wrong normal RMS27.545°; k2 RMS49.039°,max122.93°,3743>5°, wrong normal74.787°; k4 conjugation76.69° max162.04° vector norm15.60 instead of1. REJECT transfer, ordinary world reflection/inverse transpose solves; HOLD custom authoring audit only, no actual Godot fault/visual/GPU/proof claim.
