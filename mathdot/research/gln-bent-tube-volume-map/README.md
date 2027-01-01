# GLn: incompressible material transport through a circular bend (round44)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1147 selected lines, canonical4252 unchanged; source-only.
- Crossing/Labels.lean 9096d3c5fd7ef1daeee02436c751cf2c534efc78 L1–80
- Crossing/NumbersOverPrime.lean b0bda5b29d188323474cb63d3ff09b0421abb095 L1–120
- Crossing/OneCuspFormFactor.lean f875eacf73a357d58cdb34eddc35fdc8bc137dc0 L1–89
- Crossing/Restriction.lean 61d64e3aa286b870c1f53dad76d510ce52a2abb6 L1–105
- Crossing/Sublattices.lean 97b0e155042375c7166b3d07d467e8a49c720526 L1–120
- Crossing/VonMangoldt.lean b201077188f4fc280d4a7d170383eb9f6b4d3c9f L1–120
- CuspForms/Bounded.lean 0d31a88ce19d0a10e164c9b78d712ccd426dfdd5 L1–120
- CuspForms/MildlySmooth.lean 0c77f7a3a52f1bfd77dd63fae511d1ccc670eca8 L1–83
- CuspForms/PoincareSeries.lean f9048a018adfa60928ebe1c4f0a221367e35206d L1–53
- CuspForms/Smooth/Germs.lean 76aefeb9a16487388a5b0eaba9805b0191622fc9 L1–72
- CuspForms/SmoothVector.lean f2e16ea2e99f46f579442c58c5e10fd59137cee1 L1–108
- CuspForms/Theta.lean 48dc1dbf3c73c6c6b8618bd71150dfe46e2494e8 L1–77

Germs L30–32 log determinant/inverse smoothness inspires Jacobian correction for unit circular tube, planar unit-speed centerline k=κr<1, no self overlap. Ordinary sweep J=1−ky, preserves global but not local volume. A(y)=asin y+y√(1−y²)+π/2, solve B(g)=A(y) where B=A(g)+(2k/3)(1−g²)^(3/2); map (y,z)→(g,z√((1−g²)/(1−y²))). Boundary exactly preserved and J=(1−kg)g′√((1−g²)/(1−y²))=1 ideal. 20480 calculated random cross-section points k.1/.3/.5/.8/.95, ordinary determinant RMS .0503/.1501/.2493/.4010/.4706 vs corrected FD ~1e−10. k.5/.8 surface area strain RMS .35355/.56569→.23685/.38238 (~33%); mark angular RMS6.91°/11.59°, peaks9.79°/16.41°, no actual texture test. Ordinary surface-only equal-area UV θ′−k sinθ′=θ gives zero surface strain, but disk extension local vol RMS .5740/1.1687; ordinary wins when only surface area matters, candidate compromise when local material volume also matters. 17×129 F32 LUT8772B heldout k.025/.275/.525/.775 J RMS .000226/.000928/.002164/.005971 max.00067/.00347/.01228/.06331. Tight bend k.95 transverse derivative4.89 displacement.352 radius; require precision/fold checks. HOLD circular ropes/tentacles/tubes/sleeves only, not arbitrary anatomy/physical tissue. Same silhouette, no repair of bad mesh shape; actual visual/GPU/proof unverified.
