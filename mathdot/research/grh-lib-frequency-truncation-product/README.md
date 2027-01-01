# GRH Lib: frequency truncation and products (round 33)

Source screened, not proof verified: lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/, each L1–250; 8 distinct modules/2000 lines, cumulative 278/495.

- Adelic/Adeles/AdditiveCharacter.lean a2e632ed40fa66081cedda0003b5f4e57537cb3e
- Adelic/Adeles/IdeleModulus.lean 0270c3a68fd61098bbd77bd26198d9872de1919c
- Adelic/AutomorphicForms/AutomorphicAsAlgebraic.lean f00f096d3fda49bddcd19550b5afc59e3dad6095
- Adelic/AutomorphicForms/HeckeEigenforms.lean 9d05d502f09644c145313a95d6a6f275fcda86e9
- ClassField/GaloisCohomology/ContinuousCocycles.lean 8ea69167cafb5fad0fb4c97331c9cda3d576f0d2
- ClassField/GaloisCohomology/ShapiroCorestriction.lean 153e27476fd896d020013167010f5273944130f9
- Cohomology/LerayHirsch.lean d8aa3432277db5f27463d75c96832bc49033efb6
- Shimura/CongruenceRelation/HeckeNeighbours.lean a1bb5a3feae4974805c7c757f6e174f97a498b7b

LerayHirsch L96–118 uses homogeneous positive graded truncation, not signed Fourier. Calculated example f=.5+.4cos32θ, g=.5+.4cos33θ: lowpass product |k|≤1 gives .25+.08cosθ; separate truncation .25. RMS .0565685, max .08 (20.4 linear 8-bit codes). Ordinary joint filtering/bake/dealias wins. HOLD; no visual/native/GPU evidence.
