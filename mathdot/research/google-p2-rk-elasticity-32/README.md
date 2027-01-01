# Google P2: 32 more numerical mechanics and filtering screens

Proposed 3481/11003 distinct, previously3449; zero overlap per screening lane. Sorted IDs LF-terminated FNV1a64 b5731a0c6deae639. 33,315 selected primary returned lines +1,006 support. Selected math, not full proof verification. Repositories google-deepmind/formal-papers-2024 pin386f845dce130a8604f86e8df99303918c544a9f, 2023 pinb88130070ffb844bc77a5c0ce553e87c8954dea7, 2026 pinf9d1bd914e884d4f49573abc7aa3f2ba82fec413; path arxiv/ID/Papers/arxiv_ID_underscore/module.

2607.06788 OrderConditions warns classical RK4 reuse of prior last stage reduces algebraic order4→3; alternate reuse tableau with negative coefficients meets fourth-order conditions but no unconditional stability. Correct ordinary RK4 or FSAL Dormand–Prince remains. 2401.15962 restricted incompressible Hencky strain matrix-log Padé absolute Frobenius error<.0258 on E1,E2∈[-.25,.65]^2, corner relative2.52–2.53%, NOT global relative; no benefit measured. 2407.13459 fixed stress contraction L>α²/(2λ) with positive constitutive parameters, SPD permeability; specialized poroelasticity not arbitrary contact. 2404.00390 printed TV gradient example (1/sqrt2,-1) vs correct (1/sqrt2,-1/sqrt2), ordinary adjoint gradient. No implementation, benchmark or visual claim.

|ID|module|blob SHA1|lines|ordinary comparator/limit|
|---|---|---|---|---|
|2412.12396|AnalyticTests.lean|449155ef846aac0432fa55893107b3fe40ae8bcd|120–155,809–822|anisotropic diffusion|
|2411.17671|Algorithm.lean|77e600293078ec5c1388f8538c0799521e42652b|104–128,1147–1185|library eigensolver|
|2411.09162|DiscreteLimit.lean|e9ac4a93367e5b630b8a319cc1bbdd74ac0a8e09|202–225,295–319|IMEX pipe limit|
|2411.07496|QuadraticConvergence.lean|c26b70a100b47582f9f2896dcc9762d5a3cec02d|608–635,824–850|constrained proximal|
|2404.06834|RbfFdPod.lean|d397508c66aa62b223bc7a18ec0c358711c01186|1456–1480|POD/SVD orthonormal|
|2404.00832|FaceGenerated.lean|1018d321c2c736cf85076cc6d227dba1b2f23d18|164–192,574–598|active-face tests|
|2404.00390|ModelsAndSmoothTV.lean|a24cbf1610dd76b395cc314db76a7de83d032a94|575–630|adjoint gradient|
|2403.18171|LinearReduction.lean|238a58feb885618549ad1101c4c419fc51d86a9c|1348–1373,1420–1450|LLE/PCA|
|2403.16882|FluxError.lean|fcd73cbc4735b1812ba302c9f4a8ff98e18263e6|115–160,1017–1066|inverse LUT|
|2403.06342|FastMomentsAndDecay.lean|24c01a636b6000fbcac41978b85cf8fb64dfd60d|58–90,823–845|low-rank kinetics|
|2402.17884|TriangleGeometry.lean|2e6f17092b2c771049da6dce59986761d8af9ee4|113–152|dot/cross|
|2402.15787|ParabolaSpeedBounds.lean|20444b43fea6785fd847b180952103217537308e|721–768|restricted grid peeling|
|2402.12371|PlanarAlgorithm.lean|2361253b78112b6b8d51d45f3c758f6319e69a4a|970–990|hull robust statistics|
|2402.04747|TheoremA.lean|9656d9dc2e06c3b44224e6378892651677ecc1e2|415–458|Euclidean projection|
|2401.15962|HenckyPadeAnalysis.lean|6bc0f5e55304170efca9ec93443183d112599ab9|1174–1282|restricted matrix log|
|2401.11517|ClenshawSolver.lean|aac96a5ab8c1175846786be2a24089a1fa03ec7b|136–155,1135–1157|Clenshaw/LUT|
|2401.08814|MultiInterfaceConservation.lean|df45fabc220fe76d43d7f1d57c2017c5611f67ac|1304–1342|conservative Burgers flux|
|2410.03388|IntersectionProperties.lean|091cecd27a0f84bbfff58b958d695b21eea9d262|985–1013|occupancy/topology|
|2410.03144|OscillationSpace.lean|5161a8a09054418a5d9c702e050d5aad86e29aed|1385–1419|variation/spectral metric|
|2409.08519|TreeEditBound.lean|2aca13809e9dba66d99ed31d0b69c91e04a7454e|956–982,1200–1218|canonical hash|
|2408.13553|ModelSchemes.lean|9cee0e8c32720cbf0b96b4167507eb1ad246e60e|238–266,1361–1397|Strang/implicit|
|2407.13459|Contraction.lean|35fe16b2c00668a5cf76f325275b66d67eed19dd|492–550,617–650|special poroelastic|
|2308.07887|SpectralFilters.lean|942c37d81096e778c552f83b08c87f124c469d7b|1460–1473|Tikhonov|
|2308.01753|PlanarPerimeter.lean|fdf3f09c0d9c216f2e4b67b67afdbf3e282da30a|169–207,611–636|support quadrature|
|2307.09722|SwitchDerivative.lean|621aaa80fbeb4731bf5e1b7281abd8f638d6c89a|1065–1101|event integration|
|2307.00296|GlobalConvergence.lean|80ce34f7ce673d299cd162fcac61bd87c7fa1696|516–545|preconditioned primal-dual|
|2603.12982|UzawaFramework.lean|d202073b2ecd2774079dd7951dec9a3ea857cb62|921–952|exact metric costly|
|2602.23859|GrayScott.lean|11619af1f171aa3b0952f3ecefc061e23a4ab134|1413–1475|direct reaction diffusion|
|2602.18440|GluingFormulas.lean|2801a354ab6605f6ea2ed3b5e74b37ae85e7fbfa|236–259,428–454|geometry degeneracy|
|2602.01176|SampleSavings.lean|c3e397b96e011c80761fec9d7982d4390f79d0aa|556–582,612–642|control variate|
|2601.22751|StabilityBounds.lean|eef48712cbeeb2886e820fc629f89f75c26d303a|1044–1094|constrained least squares|
|2607.06788|OrderConditions.lean|72d0f65707a6386753b7138e79c64ea015b43acd|1409–1464|RK4/FSAL|

Supporting same-work ComposedMethods.lean blob a3e675c9f432959e33d6807d1d6deb36474990a6 L89–158,324–354. All HOLD; no new synthetic witness.
