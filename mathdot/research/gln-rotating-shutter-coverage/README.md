# GLn: certified rotating rectangular particle shutter coverage (round40)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1275 source lines, canonical4252 unchanged; source screen, not proof verification.
- FibreProduct/InvariantMean.lean 28c36d315dfccf980c1118aaff87c5e3e4c3a30f L1–78
- FibreProduct/Lift.lean ab2108c46beb0de9b9c58fdd256281272c95a64e L1–108
- FibreProduct/Limits.lean 61583d837f7e322747140efd49a79628e47f9142 L1–120
- FibreProduct/Transfer/Dimension.lean 6b07ecb8af93b600d032012a17f0e15ae565927e L1–120
- FibreProduct/Transfer/Null.lean 5cb8fc083f3bc6cdce95e2bc85b7776dcbd76d0a L1–120
- FibreProduct/Transfer/PolytopeClasses.lean 5fd87ab0a48d3db51a8b7aa4b523dd4b902019f7 L1–120
- FibreProduct/Transfer/SiegelLemma.lean 5e6fc23d426a69e97a1b74f38d1faa5e818f611e L1–54
- LocalCalculus/GoodDivisors.lean 4ad6cbb6ccca7b6b6a76d0f18f518030c21d48b2 L1–120
- LocalCalculus/NegligibleClasses.lean dc6a240f795e3a89f4bc0ec4c9d93e2845119b16 L1–120
- Polarisation/Constructions.lean ce5c2c76a2e1d52af7ef15427b45fc0b6789b4b7 L1–75
- Polarisation/MildPart.lean f2841c39a72237c15b33d6130d68f699f033e8a1 L1–120
- Polarisation/QuadraticErrorBoundsCost/Basic.lean 9c842c477ebd19972e8b71d7e72b9d05a5017eff L1–120

Translation invariant mean L36–45, nested polytope sets L12–16 and bounded nearby functions L14 inspire coverage of moving rotating opaque rectangle. Local point y(t)=R(θ(t))ᵀ(p−vt), constant v,ω, M=ω²max endpoint ||p−vt||+2|ω| ||v||; chord deviation e≤Mh²/8 on each duration h. Ordinary slab intersections with expanded/shrunk rectangle bound ideal coverage; adaptively bisect max uncertainty until global width≤1/255, midpoint error≤1/510 in ideal arithmetic. No rotation ordinary exact slab wins. 1536 synthetic cases,512 each ω0/±.6/±1.8 radians per shutter, half extents .2–3/.15–1.2px, each velocity±12px, random near-motion query points; seed0x9A6E72B1 LCG1664525/1013904223. Reference8192 midpoint samples; rotating RMS .0003135/.0003448 versus ordinary32 samples .0084914/.0077876 (~96.3/95.6% lower),8 samples .03346/.03154. Average transforms4.25/5.30 vs adaptive first-derivative bound27.27/27.80; max15/14 vs747/469. All attained bound, no reference outside within .0005 reference tolerance; worst observed rotating error .00184. HOLD rectangular authored sparks/stylized blur, no texture, 3D, depth occlusion, real shader, timing or visible-game claim. Branch/two slab tests per segment can cost more than saved transforms.
