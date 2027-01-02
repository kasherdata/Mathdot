# Google P2 selected-source screen — conserved angular moments versus visible light-cache fit (REJECT general)
Public source pin google-deepmind/formal-papers-2021 `44d59df0aa601f2129f6a1eab8d44caedfddbccc`. 12 source identities absent from 1,478 distinct IDs explicitly listed in 59 central Google-P2 README studies (1,490 directly matched after addition). 2021 metadata tree untruncated 2,748 IDs. Earlier broader 4,793 declared count not reconciled with this subset; do not assert 4,805 verified. Selected 3,310 returned lines, not proof verification.

## Ordinary method first and calculated comparison
Primary source [Anistratov & Coale, thermal radiative transfer, §3.2](https://arxiv.org/abs/2103.02726) uses P2 decomposition, affine SVD and exact low-order transport moment preservation. Known numerical technique, not novel graphics claim. Could exact stored low angular moments plus low-rank residual improve directional-light/material cache at equal scalar storage? Baseline direct SVD; actual authored cubemap/SH/probe remains ordinary renderer baseline.

J=48 locations, M=96 directions; mu=-1+2(i+.5)/M, discrete orthonormal basis Q from 1,mu,mu², P=AQQᵀ, R=A−P. Direct rank r+1 versus hybrid P+rank-r residual, equal storage (r+1)(J+M)=3J+r(J+M), singular values absorbed, basis analytic. Numerical projection via Euclidean QR, finite analogue of source's quadrature; exact raw discrete moments preserved. Reproducible generator and independent root NumPy SVD implementation `verify.py` (agent independently ran Jacobi eigensolver). 24 nonnegative matrices, eight each broad two-lobe, narrow moving, mixed, total110,592 entries. Display mapping 255(max(0,I)/(1+max(0,I)))^(1/2.2). Calculated not actual renderer/texture/GPU benchmark.

| group | direct rank2 display RMS | hybrid rank1 display RMS | direct rank3 | hybrid rank2 |
|---|---:|---:|---:|---:|
| broad |2.934|15.142|~0|~0|
| narrow moving |24.333|26.485|24.112|27.473|
| mixed |10.779|16.559|9.685|13.177|

Root independently reproduced agent reported display and linear RMS to rounding. Raw moment error hybrid row ≤6.29e−16 (root), but raw negative intensities rank1 hybrid 402/703/248 vs direct rank2 0/244/11; clamping changes moment conservation. Narrow linear RMS can improve while modeled display error worsens. Agent independent symmetric Jacobi SVD converged ≤14 sweeps, Frobenius tail relative error ≤9.08e−13. Equal storage direct low rank generally better visible proxy. **REJECT general visual fidelity enhancement**, HOLD only when exact low-order transport constraints are actually essential and positivity/angular coverage validated. No new renderer feature or reserved Cloud renderer changes.

## Source anchors
Relative to arxiv/{id}/Papers/arxiv_{id period→underscore}/ at pinned commit.
- 2103.01729 ProjectionCorrelations.lean 17d6f2e52aad8ba3ca23fb4aa1d095341c0276ea L23–45,204–250
- 2103.01921 OptimalSplit.lean e5a4b727615c6709edc21d99b99549eb88287795 L27–47,92–130
- 2103.02002 KirkwoodSuperposition.lean 2e455659ba2572e59c3f9d3430c3ed4c5bcaf3f3 L22–47,134–219
- 2103.02059 RampApproximation.lean 5059518e19dbfc2d50e1c6ac2a99d728823d438e L25–50,108–150
- 2103.02254 ConeDesingularization.lean c87c85caa7bbc290633e6e225e5ef4cf60b119e4 L28–55,85–123,186–233
- 2103.02307 BridgeContraction.lean a41b1542ba330678f0af1da7a50234927c149bcd L23–53
- 2103.02356 TangentLinearization.lean 9f95c42ca6f3008e2a0b8cc11a31697907ffd385 L20–42,136–194
- 2103.02478 SierpinskiKnopp.lean 8f4f3fc2021ec10f5cc67662ac6d192ccd633f3b L18–42
- 2103.02726 PODRemainder.lean ec460a0fd7a7018a0eb6c3dc35260fda16b1fdf8 L140–217,264–308,339–373,394–458,477–503
- 2103.02756 OneDimOrder.lean c8a50d36528aab1ef77902c1b80419382363fccd L20–38,142–195
- 2103.02989 SensitivityExchange.lean 867c74917a533838883a63cba80d02d113b500bf L26–48,209–250
- 2103.03204 SymmetricRankTwoTheorem.lean 33a75a1daa2a4cb0ef9d7674819bc6cc65fa7e4f L15–40.
