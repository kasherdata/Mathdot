# GLn: 3D incompressible circular sweep (round45)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1222 lines, canonical4252 unchanged, source screen.
- FibreProduct/Compositum/Existence.lean ddd3e0b412f8761568648b27cbb0c559424fbfcb L1–96
- FibreProduct/Compositum/OneFactor.lean 9fd68ace0df7d9f51c4ac384a1bb66ed3473bce9 L1–87
- FibreProduct/Compositum/Places.lean 125220237d291026b700bf9f79a7ba9d5a87daf3 L1–120
- FibreProduct/Flow.lean 161dea9ad7b6e42c32c3503725ec779ef9e998a3 L1–120
- FibreProduct/Places.lean 85f696c1824720e1b1f45f1bb77d0987cdd91854 L1–120
- FibreProduct/Rational.lean c1b74e83a6a367e139ee47ebbcf993d5d4765252 L1–120
- FibreProduct/ToricInequalities/ExplicitStatement.lean 2a6ac361f8c02450a6c822d4802eec6ec00a2c85 L1–61
- FibreProductData.lean 9ed499ad9327a357b602b2b1f633c071c30f5e3d L1–120
- Hodge/Datum.lean 4a63f82d90752914554f77f44012dd421f8b0728 L1–120
- Hodge/Horocycle.lean c6aeb3f00cdf244c44b5e8d033812afb7e0ad4af L1–65
- Hodge/MildData.lean 68f710efc906cac6ea94c9924ce7dd6e3b3389d5 L1–120
- HodgeSign/Equation.lean 5fe9f396a5d9f4fc39b08168aafe0496831a3835 L1–73

Flow L64–74 and FibreProductData L24–27 inspire r44 mapping extension. v=|C′|, rest radius r0(s), ordinary volume compensation R=r0/√v. Rotate material to curvature-normal frame, k=κR<1, apply r44 g and z scale, rotate back. Ideal relative determinant vR²/r0²(1−kg)g_u sqrt((1−g²)/(1−u²))=1; transverse radius/frame derivatives cancel. 8192 helical samples 4 configurations variable stretch .2/.4 base radii .2/.45/.65 twist0/1/3; ordinary volume RMS.0900/.2009/.2074/.2990→≤2.46e−10, area RMS.15086/.32807/.33303/.44992→.11508/.24466/.24977/.32112. 6144 varying-curvature samples C(t)=(cos t,sin t,.35t+.12sin2t), t=s+.4sin s; radii .45/.75/1.15, twist1/3/3+.25sin s. k ranges .267–.521/.446–.869/.684–1.332; guard k<.98 accepts2048/2048/678, refuses1370. RMS ordinary .21797/.35927/.42220→6.79e−11/4.63e−10/4.52e−10; area strain .34543/.52294/.59755→.25323/.36379/.41085; surface shear cos RMS .527/.913/.925→.519/.889/.892 (high). Corrected-radius silhouette same, ordinary surface-only UV better if local volume irrelevant. HOLD authored circular sweep, non-overlap global & positive speed continuous frame required, local volume not elasticity, rig or visible/GPU claim.
