# GLn round30 — anisotropic scale cost
12 distinct modules,856 selected lines, canonical4252 unchanged. **HOLD** numerical QA not optimization. UnscaledSides L12–21 bounds S(x,y)=(x+y)(1+|log(x/y)|), S(x,ye^-ξ)≤(1+ξ)S for ξ≥0; not a physical numerical cost bound. Calculated constant coefficient diffusion D=.01m²/s, dx=dy=.02m, then dy=.00125m; S ratio2.00419≤3.77259; ordinary explicit five-point stability dt .01→.000077821, 60Hz substeps2→215. At1/120s compressed checkerboard amplification forward Euler−213.1667, backward Euler .004648, Crank–Nicolson−.981496, exact exp~9.74e−94. Standard directional CFL and implicit L-stable/appropriate ADI/spectral methods better. No source theorem transfer, native/GPU or proof-validation claim.
constantterm/gln pin9924a353b78b2920c20fdf585ae0e302d6206451, prefix GaussianModel/RankTwo/.
| Path | Blob | Selected |
|---|---|---|
| HybridCorrelationCriterion/Tower/Sections/ApproximateGeneration.lean | 0d1db3494a34c9ddac6392b48de787e9bcb88ff1 | 1–120 |
| Planes/Codes/SmallVariation.lean | cbe6fe1cd758f84f4d59c68adfac047216707fa2 | 1–51 |
| Planes/ColouredLattices/GaussianMarkings.lean | 2d75c31d48953b08c5e2450e4f7ceaf8d2062791 | 1–28 |
| Planes/ColouredLattices/ScaledLattice.lean | 6efecc3ae6770a4b555fa4f0f2338f9ecc37e9c4 | 1–56 |
| Planes/Degree/ScaleSeparation.lean | 7bcdf9c8ceb621ecb75c8d9eaeaa3d96aed6cf6e | 1–89 |
| Planes/Sheets/ScaledLattices.lean | 4d12377f1f289d2e9ec1389a23ba30e140e1c93b | 1–102 |
| Planes/States/ApproximateCorrelations.lean | 8e02bb9f0c7c521414e18351e291bd805e73baf6 | 1–120 |
| SecondReduction/Eigenvalues/ApproximateActions.lean | 54f505b29b873e306f54e175c0e76f3baf154398 | 1–120 |
| SecondReduction/LeafDensity/LongPoints/ApproximateConstancy.lean | 82e800576a21422ee40efe2feb06052bd40a8a9b | 1–81 |
| SecondReduction/Series/CountableCopies/UnsmoothedDerivatives.lean | 5f902583f5c89ea6decf93bd45dddba815a4c13e | 1–26 |
| SignComparison/Cuts/NearClassProjection.lean | c9030f0f8f03a7c16e591c766e809393929f0b88 | 1–13 |
| SignComparison/Twist/LocalBound/UnscaledSides.lean | 852d84b7206eed30337e054509c58657b0a5655f | 1–50 |
