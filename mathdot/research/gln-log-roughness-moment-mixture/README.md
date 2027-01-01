# GLn round 47 — compositional roughness moments (HOLD)

Pinned constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 additional selected modules, 1150 returned lines, canonical 4252 unchanged. Source-screen, not proof verification. The power-mean idea from Crossing/Hecke L61–63 and separable factors from CuspForms/Shalika L22–46 motivate storing moments of normalized log(t), t=alpha², alpha in [.035,1], linear mip/blending then positive two-node ordinary Gaussian moment quadrature. Fixed normal/F0 only. Ordinary baseline single harmonic roughness and offline two-lobe fit at separate 48 angles; fixed two modes are exactly represented by cheap ordinary coverage mipmaps.

Calculated 3072 synthetic distributions ×72 held-out angles: raw-t 3/8-component RMS .03164/.06955; log moments .003174/.007599; reciprocal .006993/.015470. 1920 independent display-response cases (512 two,512 three,384 eight,512 mixtures of neighboring two-mode texels), GGX D*G1*F/4, view normal, base .04, exposure4, tone x/(1+x)^1/2.2: log moment RMS for three/eight/four-mode mixed .003261/.007758/.004626; single harmonic .02933/.03720/.03226; offline two-lobe .002918/.006549/.004432. Interpolating independent lobes gives .052669 mixed. FP32 storage-rounded moments (double decode) matched; UNORM16 two-mode RMS .000493 max .04466, four-mode max .07556. Requires extra RGB storage, decoder, two lighting lobes; no varying normals, visibility, actual asset, GPU speed or screen claim. HOLD specialist only; not new mathematics.

Relative paths GaussianModel/TensorProducts, exact blob SHA, selected lines:
- Crossing/Hecke.lean 1c34997dae72eaa00ef2200e64db15a85a89e7ab 1–88
- Crossing/Main.lean d18a0341e771e2e8a3520aa34769c6f3b56cbbb7 1–120
- CuspForms/Basic.lean 207a6af1468db15f9b22f2c1f95fbd2ba83529a3 1–92
- CuspForms/Shalika.lean 1416edb2202047d4d2f4feac2f80ae59f7054d4a 1–72
- CuspForms/Whittaker.lean 238e8ea277a7fc77c76eedb146e0d6fd4f75454e 1–101
- Polarisation/AbstractStatement.lean 0353e0140c464c463c74e36b1c8ce466526fd87c 1–31
- Polarisation/Sign.lean e6b94445dc8b6240ca85544aa7ee7476dd26cd77 1–120
- Polarisation/SignProposition.lean 1df593ece036d9eaee42feac9d5c69795a05a2b7 1–46
- Polarisation/Stumps/DivisorAction.lean 90eaed43bd92e3cd06b42f2d7ca70188c296d43e 1–120
- Polarisation/Stumps/Shallowness.lean e486451852a08f964b98c878ee15773ac5d9cdd2 1–120
- Volume/Cusp.lean b770fa3a63d684abcfccbb0cfe79666a46714567 1–120
- Volume/Nonzero.lean 9202e1369ed4242735180ca2c0da71e2052ace25 1–120
