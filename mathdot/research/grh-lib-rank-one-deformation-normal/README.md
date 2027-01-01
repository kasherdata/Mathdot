# GRH Lib: authored rank-one deformation normals (round35)
lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, grh/src/Lib/. 8 distinct,2000 selected lines L1–250 each, cumulative294/495, source not proof checked.
- Weil/DualPair/KernelDecay.lean 547ef0d0ad5fd55ecd31ccb9f09dd2ecacd9b60f L135–161
- Weil/Fock/WeightedNorms.lean 3766eb47061deb2b025975b22502d6e6f582c2b8 L81–134
- Weil/Fock/Basic.lean fd45706b5c54f907f5e4f51db98d3924d54dca92 L86–126,154–184
- Weil/Construction/FourierInversion.lean 8b12f6ceabdc1d45c7d6490a8cbb8c9c0aa1ac04 L91–116,135–157
- Shimura/TraceFormula/TestFunction.lean fbe6cc8b34d1fd6a74b536e830bb42bdd4c409cc L164–197
- Shimura/GoodReduction/GaussSums.lean d2201506a9d253aac04106c778595dddb8eaca41 L143–174,213–226
- PadicHodge/RadiusLemma.lean 0e7134f44e6cf950892465c145345f4f56208a3a L60–105,179–191
- GLn/Branching/IntegralMap.lean fca6112cfbc1551723c2406e3b29e4829c0fd60c L80–163

Fixed direction u and scalar gradient v, J=I+uvᵀ. Standard cofactor(J)n=(1+v·u)n−v(u·n), normalize if nonzero, account orientation. Calculated12 multiply+8 adds vs ordinary 3 crosses + matvec27/15 (not GPU cost). Separate-rounded f32 vs f64 on10240 seeded normals, det1/.5/.01/.0001/1e−6: det.5 RMS2.058e−6° vs2.938e−6°, det.0001 RMS.000329° vs .000534°; max.014340° vs.023299°. 6144 adversarial perpendicular-normal cases: det target1e−8 1336/2048 zero,1363/2048 >1°; no >1° at1e−4/1e−6. Need robust nonzero norm/determinant, fallback ordinary cofactor/high precision. HOLD established identity for explicit one-direction authored displacement, not cloth/rig general, no visual/native/GPU.
