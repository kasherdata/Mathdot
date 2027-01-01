# Google P2: guarded radial log footprint (round38)
32 distinct canonical members,31973 primary source lines selected anchors; cumulative4249/11003 sorted ID+LF FNV1a64 4ccad003b4707ce2. All google-deepmind/formal-papers-2026@f9d1bd914e884d4f49573abc7aa3f2ba82fec413, paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2602.08419 LogPrimitive.lean 5df75b295291df81e17680694793897f5cdc6b7b L959–970,1047–1064,1075–1090
- 2602.14480 ProximalCalculus.lean aa2a08fc2a63860196583c3fc4507dafec7dff42 L758–769
- 2601.20697 Certificates.lean bdf3eb3b03d0b3d6f6c3a1adc6712abbd0537a9c L1369–1379
- 2603.14962 CoronaDistance.lean 157ccded796370a85f34b2229b364b967458559e L1240–1250
- 2603.13587 APriori.lean 3a6b20ec5989fbbe292f95851fabe175d07b1a32 L716–725
- 2603.04994 LinearGaussianExactness.lean a10e1c5042223d8e46218bc74e473b0074f4674f L613–629
- 2602.22643 TimeReparameterization.lean a84c5147f62eca4ad3ea9c8a7a2bbcb6a0c82005 L1365–1375
- 2602.21429 QpControlAndDiscrete.lean e29310c777f01ec2c2ddaad067727e67d0a4a1bb L1030–1045
- 2602.19657 Grids.lean f5bbacc0c257faafbed840274e946c992f988707 L397–407
- 2602.08385 JacobianRank.lean cd32ca5601ba206a37484d244843bfae92f1a427 L950–961
- 2602.07563 VarianceLimit.lean eac1a73f7f14961956a3b1f2a17d9b1e2f34d895 L1178–1188
- 2602.05680 FloquetJordan.lean 3bb80a185bba354301ba93e2a572637e87986987 L1358–1370
- 2602.05020 MainTheorem.lean 6c0b3a935320b2172fd42ee25a3badb07d14cf40 L649–668
- 2602.00693 ConservationLaws.lean b4f6e1bbfda73d5a55dc121237e0618cb29b4a0c L1436–1447
- 2601.21470 FiniteCondVar.lean ca6dc5aa987d95deff8a90fde56303a65a76e8c3 L763–773
- 2601.20039 TypicalVariance.lean 186717ee54cb8fb6be7828b90e893eb01d2efded L635–645
- 2601.16576 MinkowskiGauge.lean 9e209bbe738fbe1cca31719486d111c92f80f900 L706–716
- 2601.09577 PermMatch.lean 7b212d7e84a1e2c45eb96b14def46da8635b5a90 L440–449
- 2601.01502 WassersteinTraj.lean 89ed0a0c2b7cbc76816e73544760f587ed79122b L962–976
- 2605.19089 KinematicsAndExamples.lean ee730bf0605be187c5e68e3227608d1f9d2a11a7 L1276–1290
- 2605.17966 Deterministic.lean 4150300c70d37b5d84c3aba242db7362d71749a1 L424–435
- 2605.17394 DirectionalClip.lean 1a746a2f864953b8066331a09b6084b321dcba76 L838–850
- 2605.13074 LinearUltrabubbles.lean 7a27a21d49b5491f82a902844b30ea79667d550f L712–724
- 2605.09732 DPCore.lean 8f9d50288e3b67bd47cbe48a7d71893599b65274 L796–806
- 2605.08292 Routing.lean 5f306f2fc8362c29ed5b82a35ff4114d072e7ebb L330–340
- 2604.27548 DynamicTree.lean ab0230a9960fa1aac2610c4ecfd40e250630b7df L1010–1021
- 2604.12370 IncrementalFastPath.lean 1757a686ecd64ae0f04cb8d85719dc8a0c3e72c5 L333–344
- 2604.04186 PlanarSeparator.lean 4bf1a0b0cada5b14d3c14b611f20fd47d5dbdb0c L837–847
- 2604.21526 LocalConvergence1DHighOrder.lean 12e123b94a1b7835b22ca21ec865a8f40e37eaa3 L1253–1263,1280 onward
- 2603.20935 DynkinLowDegree.lean 9ab019c13c1150fbe35dda395f34de1f6118cf2f L408–419
- 2603.17105 NormBounds.lean 66b541ed01c1b420c0616813b47f159fbb0c6688 L633–644
- 2607.14516 ControllerSaturation.lean a44859d83dcd698ea249dcb9ad4eb0bced11a250 L442–453

2602.08419 radial log representation: ordinary log exact. For authored pure logarithmic potential prior to nonlinear tonemap, rectangle primitive F=sgn(xy)/2[ab log(a²+b²)−3ab+a² atan2(b,a)+b² atan2(a,b)] for a=|x| b=|y|, axis0. Four-corner inclusion/exclusion / area. Reference integrate y analytically G=.5y log(x²+y²)−y+|x|atan2(y,|x|), adaptive Simpson x split0 tol1e−11×area. 1280 synthetic queries256 each16/64/256/1024/4096px, dx,dy=(.5+2rand)/px, center even ±dx/dy or odd±.9, LCG seed246813579. At1024 RMS midpoint.24743,2² GL .0736619,4² .0170132,8² .00601565, F64 exact2.87e−11 max1.44e−10. At4096 normalized separated-rounded F32 primitive far cancellation RMS.251626 max1.56299. Hybrid midpoint if Taylor bound (dx²+dy²)/(24rmin²)≤1e−4, else normalized FP32 primitive. RMS16/64/256/1024/4096=4.52e−6/1.66e−5/6.36e−6/9.81e−7/2.09e−7, max.00009214, midpoint445/1280 no observed ideal bound violations. Transcendentals rounded from JS double, no real GPU, no universal cancellation guarantee. Ordinary exact primitive or authored prefiltered log texture strongest; HOLD pure unbounded log specialist (not clamped/inverse-square/tonemapped radiance). No proof or visible result.
