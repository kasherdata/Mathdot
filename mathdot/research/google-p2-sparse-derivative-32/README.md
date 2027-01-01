# Google P2: sparse derivative recovery (round 26)
32 new canonical works, zero overlap; 27524 retrieved LF-split primary-module lines. Proposed3865/11003 after3833; sorted ID+LF fingerprint FNV1a64 1cb42f1454790655. Source screening, not proof verification.

2301.04869 KKTArrowhead describes Curtis–Powell–Reid sparse Jacobian coloring: recover exact J from J*seed if each row's supported columns have distinct colors. Calculated regular 3D seven-point stencil c=(x+2y+3z) mod7, seven groups independent of grid size; 27-point stencil c=(x mod3)+3(y mod3)+9(z mod3), 27 groups. N→7/27 directional sweeps only for fixed known sparsity; changing contact support invalidates fixed coloring. Existing local analytic derivative or sparse AD standard baseline. HOLD. 2610.35206 CN interior second-order but one-sample boundary derivative only first-order; f=x³ zero boundary slope/value gives inferred f''=2h instead of0; ordinary two-sample/finite-volume flux stronger. 2109.01901 phase-space volume preservation is not mesh volume proof; ordinary determinant constraints. 2209.03535 ordinary ellipsoid support a·c+sqrt(aᵀQa)≤b, linear transform KQKᵀ. Other radial material bounds only with specified scalar stretch restrictions, Fourier velocity energy conventional. Source/calculated results only, no engine/visual/GPU claim.

google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/ID/Papers/arxiv_ID_underscore/module.
```
2610.35206 CrankNicolson.lean 295–325,450–497 aa2972229eebbd7cc8e058d8319df4fe1aa90870
2610.27042 Hodograph.lean 803–830 8de634c5b18406e20ce2e2df056727bd98405c83
2512.23946 DifferenceEnergy.lean 167–195 183b0c68c61f9618e85b7ded65e836c3fcfa5a67
2510.24489 WarpedResolvent.lean 95–124 37f470252fe621f19a65ab56e069be54d6b28026
2510.03360 ChannelFlow.lean 141–171 da1e9585acb8f3f75b9f29b2933372484e3d419b
2509.12943 CertifiedOrbits/Spectral.lean 71–99 01324ea428fda1ceac9e18b5400a704a8678b03d
2407.05215 Integration.lean 150–177 5b3a894c29149ecab239a7b87bcc7ab39fc26fca
2406.05846 TraceBoundsAndErrata.lean 524–571 c5b62ead65e05535f77ec07521facd9e72bb54b9
2405.12831 CylindricalCurvature.lean 92–113,147–174 a5220837950d4aef6e224511fb5d18e14469fde3
2404.04451 StaggeredPipe.lean 303–349 77a24137e00c594ad1893eb73e205583c157c920
2401.05150 JumpConditions.lean 281–304 d0f7f3c4d399dc8ed26f811956a3f0a82963a3a3
2312.09892 BasicLocalModels.lean 329–359 e5e333b04b577b7f9be05fc8b8c7894f8acf126e
2311.11180 ObjectiveGap.lean 40–90 dd759795f474048efcf343182e1eeed8e1511647
2309.00660 SpreadingKernel.lean 448–466 6d198a03f6c9b191d461c65ba50527a2f07ad454
2306.16502 DriftProperties.lean 137–169 484f5f0e7ff42083e1ac0ea746a6a527d6b63e54
2304.02882 AnisotropicBoxes.lean 228–257 5fc1eea605cc674efdd2ee564c64572a2e2cf06f
2303.06265 C11Boundary.lean 873–910 276f12f937af75bc00efabc2ff5b6c5c777cf958
2301.04869 KKTArrowhead.lean 28–70,1000–1058 601112966c63db29d06bed48daa9b82c98064b6a
2209.03535 Ellipsoids.lean 239–266 7bf5012b08e46cfa2d78074c1b56916ae02f58f0
2208.11242 KirchhoffMagnetic.lean 724–751 2f0920e226d5f555102239dc126ea70962c6b867
2207.04334 PolyhedralGainConditions.lean 893–916 9d6615b72bfcf8b1c60061ec644f765e47caff81
2207.02499 TravellingWaveODE.lean 438–456 29ac98bdab27fc6e768b2782304176d7a48ea63b
2206.03728 ExactSolution.lean 132–191 677fdf6a2d8760be85882489a9b61d4632899e74
2205.01093 DescentMethod.lean 182–213 bd9840b64f72a15f8e57bddf530d4e937d6aa71f
2204.07766 BoundedOutputOscillatorDynamics.lean 613–660 accfc84837250f00c9080d20e41c30809f4c4265
2204.03908 OperatorProperties.lean 481–500 38bafacc9bcc7af38870fab46cb016507b2e7680
2203.04527 PerturbedMethod.lean 89–116 9a08dd3830259732d6b1622316cd05a49779854d
2202.09804 ConsensusAndSmoothness.lean 199–220 1ba13602b54f98663b10388a7e97c759911db4fd
2202.00351 RadiationIntegral.lean 1125–1140 0fcd1193aa1b9e6a550eaeb9812e0b53a4a6c40b
2109.01901 VolumePreservation.lean 317–382,429–450 0de2cf3561561ea1fdb088cfbc36a4e0e72d6e90
2104.11131 MaterialBounds.lean 292–317,334–348,411–435 084b23d161c01d9773e282aa48bc147f451719e0
2101.07916 SolitonODESystem.lean 255–279 2a3e97c98bfc0642b5974962ee13b7f49cfe7eba
```
