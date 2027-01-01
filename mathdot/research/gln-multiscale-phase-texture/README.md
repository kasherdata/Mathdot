# GLn: multiscale phase texture encoding (round35)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct,1426 source lines; canonical4252 unchanged. Source screened, not proof verified.
- CutsAndConvexity/ActualCut.lean 7c0d1c06c8fa09d69d1128e7f0058ab43077d478 L1–120
- CutsAndConvexity/Codes.lean e988f6f6b04a25b38876f0e3b72cbf2642997518 L1–120
- CutsAndConvexity/Cuts.lean 70e4d9f9a5843d2203b91258ffeab4d8a6891030 L1–120
- CutsAndConvexity/Detection.lean eceb4fa0806078738c91c27b011129f888c661d5 L1–106
- CutsAndConvexity/EntryTime.lean f639de386b285653564061983da3324a2ee75234 L1–120
- CutsAndConvexity/Labels.lean c9640e54165fb6f1f501b698c7667aedd3beef25 L1–120
- CutsAndConvexity/Points.lean 6c160543cab5d649780ce6efdd3b16f641ec8a1e L1–120
- Cycles/Tube/ExactCut.lean f1df96f0d0fa8e443e840d04554aac78b244d751 L1–120
- Cycles/Wall/OneChart.lean b33344505d71c55ebf33c7091e38606762ef19d6 L1–120
- FibreProduct/ToricInequalities/ClosedCondition.lean 7598a9987926de2fbbe13a28df799da53eb68563 L1–120
- Polarisation/CutRelation.lean b5cba84bf363bb975a305a59972615c79b5a323f L1–120
- Zeros/SharpCut.lean 32454a6f0cebf14613dd7e1547c97ba5570697e4 L1–120

Codes L68–80 inspires coarse R8 + fine phase RG8 at K cycles vs ordinary R16 UNORM. Reconstruct x=(phase+round(K*coarse−phase))/K after atan2 scaling. Calculated K16/32/64/128/256 × widths0/.001/.01/.04/.08 ×256 pairs×17 interpolation=108800. K128 width0 RMS2.234e−6 vs R16 4.405e−6, but width.001 7.826e−6 vs3.217e−6; width.01 .002339 vs3.348e−6, max.004798,309/4352 >half period. K256 point17/4352 errors. Three bytes vs two. REJECT general interpolated texture/displacement, ordinary R16 wins; no hardware/visible proof.
