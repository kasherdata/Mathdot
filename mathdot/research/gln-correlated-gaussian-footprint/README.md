# GLn round 27: full covariance Gaussian footprint

**HOLD: standard oriented filtering.** 12 distinct explicitly recorded modules, 1,054 selected source lines. Verified against the exact pin and prior explicit receipts; canonical source count remains 4,252 pending historic identity reconciliation. No proof verification.

GaussianKernel L19,43–56 relates Gaussian filtering to a full quadratic normalized frequency response. For a texture footprint covariance Σ=.04[[1,.9],[.9,1]], normalized Fourier modes k=(1,±1) have exact attenuation exp(−2π² kᵀΣk) .049769161 and .853923498. Dropping covariance gives .206152992 in both directions, amplitude RMS .471202. Ordinary oriented 8×8 Gauss–Hermite after Cholesky gives .049293549/.853923498, max error .000475612. The analytic values were independently recomputed by coordinator. No shader or actual image claim; EWA/oriented sampling and conventional Gaussian mip filtering are the baseline. Useful reminder to preserve correlation and declared kernel; no new production algorithm.

Source pin: constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451, prefix GaussianModel/.

| Module | Blob | Selected lines |
|---|---|---|
| AllRanks/Ample/SmoothCutoff.lean | 4327a561be35f76b84bf7b09295c10f196e0b342 | 1–15 |
| AllRanks/Chain/GaussianKernel.lean | f31522a8c32de9c3f73fa694e967a1fc3310f5a9 | 1–120 |
| AllRanks/Chart/Decay/SmoothedBall.lean | 6429661aca07596dedc5eb0a068618b2473afbc2 | 1–120 |
| AllRanks/Units/SmoothCells.lean | b43f723a939dd560ed7d584f96b0c6bf2bc2a534 | 1–120 |
| ArthurParameters/BaseChange/Cusp/ApproximateEigenvectors.lean | 0c7ae739918d71e6d6454da745ba7f5f859b1fb5 | 1–120 |
| ArthurParameters/Spectrum/Induction/PlaneWave.lean | 495e91ea5c50b1846f0e633733f35c0fb5965cb3 | 1–99 |
| FiniteCovers/Averages/VariationalPrinciple.lean | 9d60c9dc30f622f6f7428bbe515f0a32493c35be | 1–39 |
| FiniteCovers/GenericPrime/Fit/Smoothing.lean | 96993d165437d3f286b236641e90009b311e6a3d | 1–120 |
| FormsAsCovers/MainTheorem/Diagonal/LatticeTests/ApproximateAgreement.lean | 8fb6ba28498d0215bd5b3f8114697905ba37cf65 | 1–120 |
| FormsAsCovers/MainTheorem/FarBound/Lift/ApproximateIsomorphismPullbackLeak.lean | d3d2eee6b259d0178f7fc9ba07d231597602bc87 | 1–67 |
| SteinbergRankThree/Descent/Tower/Construction/Existence/Smoothing/Approximation.lean | 66c2ffc36bc4a69da12b03b25c84ffc3e2441d50 | 1–49 |
| SteinbergRankThree/Descent/Tower/Construction/Existence/Smoothing/FixedTerm.lean | 2088e2faf44b3867be48e80fb5435b5f927aaa0c | 1–65 |
