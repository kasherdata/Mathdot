# GLn adaptive geomorph slope (round39)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1329 lines, canonical4252 unchanged; source-only.
- IntersectionNumbers/Profiles.lean 60f4eba4bcbe9499589119c81bc5c78ee23c33a8 L1–77
- Polarisation/Flow.lean f273a1fe9fec8359b0acd9e3ae968d83802d2b8c L1–120
- Polarisation/Scales.lean e5b2b4e6982d141146274b52993bc0d0ccb28818 L1–87
- Polarisation/TwoGraphs.lean e12d407540e80d557d13abd5dde2c598a7ce1f38 L1–120
- WeilInequality/Profiles.lean 61d827dc20b0da61fd8fe3cf69e242ef0fcbcdde L1–90
- Windows/TestFunction.lean 0345c1483120bbbb5edf02bfae79ea950bf96f78 L1–120
- Zeros/CharactersAndTwists.lean 84a5bb93c3ff1dc18354be66afbc7438ba9f9832 L1–120
- Zeros/EulerProduct.lean 375b9d72a2c835c3bc495b14d9d587385797c23c L1–115
- Zeros/LaplaceTransform.lean a87dd7099bbe2b469f6392a37965457ab16016af L1–120
- Zeros/OscillatingProfiles.lean 03272c236f902bae265e782dfcdf2dc8d5380158 L1–120
- Zeros/Recurrences.lean 5e1c999cdd62dd807746a5f8a1c67a56e23d5d86 L1–120
- Zeros/VonKoch.lean 756c538d9ed8a341ea58e9a40ccd2183e03736d8 L1–120

TwoGraphs L9–12 convex mixture; height levels f±δ/2, derivative error (w−.5)δ′+w′δ. Candidate w′ proportional6x(1−x)/max(|δ|,.15A) normalized. 512 synthetic smooth transitions (256 strictly positive,256 crossing),256 samples. Peak artificial slope .2180→.1396 (36%), .07251→.03108(57%), improves508/512; but true normal-angle RMS positive10.542°→10.437°, crossing8.448°→8.410°, ordinary linear8.989°/7.089°, conventional shade normal blend8.469°/8.225° (not geometric). Candidate total-angle improves323/512, crossing peak worsens15.95°→16.41°. REJECT proxy improvement not visible fidelity, ordinary controls better; no real mesh/GPU/proof claim.
