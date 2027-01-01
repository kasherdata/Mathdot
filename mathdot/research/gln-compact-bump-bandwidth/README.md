# GLn: compact bump bandwidth (round 33)

Source screened, not proof verified: constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/SteinbergRankThree/. Twelve substantive, 1045 lines; historical 4252 canonical count unchanged. Import-only and inconsistent identity excluded.

- Automorphic/GL3/ConverseTheorem/AutomorphyOnAverage/SmoothPiece.lean 673243ebebbd645e52c36495b25d4ab63040c074 L1–107
- Automorphic/GL3/ConverseTheorem/Family/GeometricSide/LengthScales.lean 8621a751fbb6c0290e55c6531eb39a94af5d936d L1–104
- Automorphic/GL3/ConverseTheorem/Family/Smooth/SmoothnessComparison.lean 66d0619220b2fa30f05bfec552b2bd5eee16f3ad L1–120
- ConstantExtension/Twists/LatticeFunctionApproximation.lean 2170c928d7eb67f786838d9f5b10ab87155b88b8 L1–63
- Descent/Flat/Jets/Relations/ApproximateRelations.lean 16dcf61ee46bbe69193515d30ec9e8dc171932cb L1–64
- Descent/Flat/Projection.lean befba43426f9194dfc581cfee531c82bdeb0075b L1–120
- Descent/RuledSurface/Heights/SubsheafSections/LargeScale.lean 4689235d0b92914a699b31ab07374ec65cdfd08a L1–81
- Descent/Tower/Construction/Existence/Sections/ApproximateGeneration.lean 7c7913c2f9496f4340a7d48d6acc923d33f9d3c7 L1–120
- Descent/Tower/Construction/Existence/Smoothing/Defs.lean f23dd0ecbf0ac8678f0cb557045b29d240ad190c L1–17
- Descent/Tower/Construction/Existence/Smoothing/SubsheafSumLevel.lean 909748e24cd8428b31a6e609e3bc876576729b19 L1–93
- Frames/ApproximateRationality.lean 57e9ad5a42de127c01ab27e2ef4addf23ee0fd31 L1–36
- Frames/Forms/FrameInclusion/ApproximateIsomorphisms.lean 4eb9de1d3f0fcc5aef512d4bb1c7c262c66f9f0e L1–120

SmoothPiece L9–21 C∞ plateau |x|≤1/4 and zero outside |x|≥1/3. Calculated w(t)=exp(-1/(1-t))/(exp(-1/t)+exp(-1/(1-t))), 4096 periodic DFT to512. Cutoff16/32/64/128 tails bump .007096/.001592/.00008226/.000001460; quintic .003717/.0002876/.00003391/.000002795; cubic .003165/.000818/.000124/.0000243. Bump wins only cutoff128 with tiny margin. Ordinary filtering HOLD; no actual GPU/display evidence.
