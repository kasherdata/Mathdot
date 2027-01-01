# GLn 12 diffusion source screens: conservative nonlocal transport
Pin9924a353b78b2920c20fdf585ae0e302d6206451; 12 new exact actual files, 1200 selected lines L1–100 each, disjoint verified4252 and later receipts, unknown50 no canonical count add.
| Path under GaussianModel/FiniteCovers/Diffusion/ | Blob | Selected key lines |
|---|---|---|
| ConeProfiles.lean |53acf60239bca8b088f431419583f469c29a33ce|13–35,46–75|
| CutoffProfiles.lean|a02129a5f9094df40088ca8a2bd2b4b6e7865729|10–46,51–75|
| LevyKhintchine/ApproximateIdentity.lean|937f1fbbfb78eb15c568c0eec1eb50318ba55ff2|10–29,48–84,87–91|
| LevyKhintchine/ExplicitFormulaInequality.lean|4abb3a48bb03126eafc689b9471663913564e25d|11–15,19–49,56–100|
| LevyKhintchine/Main.lean|98449b809850b76f38a8522339e714afe39fcf47|14–20,21–42,43–87|
| LevyKhintchine/MeanSquareTranslation.lean|676df9f39e571287bda2f39836ded6cb3dccf36a|9–25,32–39,49–60,67–98,99–100|
| LevyKhintchine/QuadraticForm.lean|bc153f67af2c9a15ffce798fc00a4c5d31e1b5a5|34–54,58–95|
| MainTermCancellation.lean|4fc13bfd53db6894c0df49558cf605934eb27f11|11–29,30–67,68–100|
| Marginals/Limit.lean|f9e3f8ae1a7c05444e9b42aa0c9dc801e0823988|9–28,36–55,66–88|
| Marginals/RankDegreeBound.lean|a45f49bfcae8268d9e1a9258fcd71e334b181142|9–24,44–84,85–100|
| PieceEstimates.lean|a175206eacbca3340abef5619a0405665b82e6ca|27–46,47–68,69–100|
| SteepMarginals.lean|6379afeea8a708e5a86d93c08b474d5d1f81cfa4|10–44,45–85,86–100|

Abstract arithmetic diffusion analogy, not physical PDE. Equal-area cell symmetric positive pair conductance k, u_i'=u_i+dtΣk_ij(u_j−u_i), dtΣk≤1 gives convex bounded update, symmetric sum conserved and Jensen doubly stochastic L2 nonincrease. Varying volume divide conductance by volume, weighted sum conserved. Ordinary graph Laplacian/finite-volume, no novel algorithm, known positive convolution and correlation identity. Nonlocal jumps can spread wetness across dry barriers instantly; matching variance not support. HOLD no new engine, prefer ordinary geometry-dependent flux or implicit/exact separable method. Calculated algebra only.
