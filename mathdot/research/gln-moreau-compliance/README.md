# GLn: Moreau smoothing compliance tradeoff

12 distinct source modules, 1,169 selected lines. Public constantterm/gln pin 9924a353b78b2920c20fdf585ae0e302d6206451. Absent verified4252 and later explicit receipts through edf2b29; historical missing50 prevents canonical increment.

|Path|blob SHA1|selected lines|
|---|---|---|
|GaussianModel/FormsAsCovers/MainTheorem/FarBound/TorsionSheavesShort/ProductWithLine/NormComparison.lean|a3d16f73718dc62953446fec33cbc28a423b8dac|22–33,57–74|
|GaussianModel/Foundations/SlidingFunctions/Systems/Chevalley/SingularValues.lean|639f3c8a1379ea62f3eac9b70f1c5ebbf5eea609|21–50,51–79|
|GaussianModel/RankTwo/Automorphic/Measure/Poisson/MajorantEnvelope.lean|744ffbebc8db08489738c7e5a8d27fe8553610f1|12–32,33–85|
|GaussianModel/RankTwo/TameSystems/Heights/NormComparison.lean|ba9b94f7325559da30ab9315d03db4fe9c2d344c|23–46,47–92|
|GaussianModel/RationalPoints/Construction/QuadraticForms/ContinuousCase.lean|13d52647641ba22df679699d7a82cbac1c775805|12–24,39–54,55–84|
|GaussianModel/RationalPoints/Construction/QuadraticForms/IntegerForms.lean|714dc8da238f711a7b9306da454b55ff275c60bf|13–30,55–87,97–100|
|GaussianModel/RationalPoints/Construction/QuadraticForms/InvariantForms.lean|45ee8f813f73900ae0b77a909451d0a39a91ec28|12–18,63–79,86–100|
|GaussianModel/RationalPoints/Construction/QuadraticForms/MaximumPrinciple.lean|68b32fc84abbb6635175b08574ab2658106c8acd|13–24,25–45,46–67,68–96|
|GaussianModel/RationalPoints/Construction/QuadraticForms/Mixture.lean|cbbe9d614fba2e73dfa36c1a3a7af9fa78e46317|10–25,48–58,60–95|
|GaussianModel/RationalPoints/Construction/QuadraticForms/PositiveMixture.lean|e40c0688f95bc68dcb99e8265b427ebdf0ef991f|12–17,25–41,42–78|
|GaussianModel/RationalPoints/Construction/QuadraticForms/QuadraticDegree.lean|7472d0e2bfa99dde0ef95474245e3a6f4eea90ac|13–38,39–51,52–78|
|GaussianModel/RationalPoints/Construction/QuadraticForms/RealForms.lean|b3e76d15ffab609be8d91f05a7b4ab2bba18478f|11–28,72–100|

Source analogy to ordinary Moreau proximal envelope: quadratic half-space penetration penalty f(x)=k/2 max(0,-x)^2, Eλ(x)=inf_y[f(y)+(x-y)^2/(2λ)] = k/(2(1+λk)) max(0,-x)^2, prox x if nonnegative, x/(1+λk) else. Hard feasible set envelope dist²/(2λ). Smoothing reduces k_eff; constant load F penetration changes F/k to F/k+λF, so smooth penalty may worsen clearance. Nonconvex multiple contact prox may be multivalued; no CCD/time-step guarantee. Ordinary compliant XPBD/projected contact with CCD, history and validated multipoint reference stronger. HOLD source-only, no solver recommendation before measured baseline, no GPU/runtime.
