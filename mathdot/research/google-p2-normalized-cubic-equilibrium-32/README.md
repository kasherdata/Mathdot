# Google P2: normalized monotone cubic equilibrium (round41)
32 distinct canonical members,23616 primary lines selected, cumulative4345/11003 sorted ID+LF FNV1a64 9bce36943f6eed41. google-deepmind/formal-papers-YYYY pins 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413; 2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2103.00756 ContinuumModelAndWaveS1.lean c22901344de5f2ee5b504c4d1546cecb7a6c32ee L1406–1415
- 2102.09804 AdamJacobian.lean cb08ea99cb41b3a82e519e6fa0633f3144084790 L1008–1017
- 2102.05834 BernsteinGraphs.lean 612360d296098660c934e5c00892c02c6f837eca L738–741
- 2101.03739 Stability.lean 134c2c9fdbaee539e669c979876580d4e7bf418a L433–441
- 2101.00053 IntervalDynamics.lean 32149b75e73dce38d5831da6ae5d7c8af63977c5 L525–530
- 2211.11459 Defs.lean 0d024e81f57e652b9ce131e89cd10aaa0169d06c L530–534
- 2211.00079 FiniteDimDual.lean 90fb0ba4ab182768f231ab6d6218c55cdeaac11f L995–1004
- 2210.12751 TodaLattice.lean da728050a58ce2e31224b5b180f4188ec3a18929 L753–757
- 2210.01978 TriangularDcp.lean e9cd8733279734f111bfdf1c237197da2bdb742b L620–629
- 2210.01454 ControlAndTriggering.lean 141943a5269a3319f4c6477ece7682383e2bbbae L735–743
- 2209.14715 CanalEngine.lean 2b905d198a8326b4f32c16ccac7068afa4668630 L495–503
- 2209.04619 GreenKernels.lean b10f7ffff1629cd6e38a525ec1b2243772142181 L547–555
- 2209.02137 ConjugationMap.lean 4fce6b9a634e02ed196a1d594c28b3c192f058de L465–473
- 2305.19448 RecursiveFeasibility.lean 2fc711189d11f6d553e32e573644d879c3e1be15 L234–243
- 2305.18237 SurfaceCurvature.lean bbef03fb95b812867dbef6163c8a835ac143399c L464–473
- 2305.06010 LiftedLQR.lean cce85933b7e3c1488adb7d2d8510a13cff6c83bf L693–702
- 2305.04378 ContigIntervals.lean 183156335fbc1650c63798e4d3c9c376d9d4d0ee L350–359
- 2304.11198 Controller.lean 45fbce687767a54792448c2fce8ffacf94a27df0 L565–574
- 2304.00459 DriftBounds.lean 1a854576aa8213055bdab314f15f7e937bec1708 L578–587
- 2303.18030 ClassicalStreets.lean 7a03f4c9b6734c399f267252a4591e1442d4f1bb L692–694
- 2303.15992 SingleBlock.lean 6b9d2a46d1604d3fb7f49261c5c50888f55ee11b L607–616
- 2309.07889 NumericalSchemes.lean faf1d68da98fc846288f3e9d1da772ef807efead L703–707
- 2308.09269 GenLyapunov.lean 05e6d558bd2dcbf06eb37b5b0564a81501e3bd1d L256–265
- 2308.01364 OptimalDispersal.lean 8c3acbfb3d3ff0d65d170bc60bd57b0f57cc8bbf L1028–1037
- 2307.13873 HigherRoots.lean 4c8bc8c4f06031bfb155ae426fbe31477e70935f L740–749
- 2307.05418 Stability.lean 5e9479620ed5feedd6cd21433e8068b216919e8f L383–392
- 2307.03100 BergerMetric.lean 5389340653ca903d2790dcc4cbaa206c32f3af16 L979–988
- 2404.01436 RMSPropStep.lean d9133517712fe79222dc8b4878ff1dad8ab8d1f0 L564–573
- 2403.11526 EulerianInterpolation.lean a820e2979b85b78003b46c4f38a4d34bd584e264 L463–472
- 2403.15958 CardanoFormula.lean aa160044c4d8a83130de9e8cfd46686501dbda29 L159–173
- 2401.08416 PotentialFlowsAndColeHopf.lean 9c78da5b2e2f4ae71b2293016356011704d6985b L437–446
- 2409.12392 PenaltySpectrum.lean ba42daa204dd3fc8d958ff70901a715de6fcd1f6 L1208–1217

2403.15958 controller-specific discriminant decomposition motivates standard positive cubic ax³+bx=f test, independent 8192 F32 log-uniform a,b,f∈[1e−9,1e9], LCG9820147, F64 normalized bisection60 reference. Naive Cardano3327 failures rel≥1e−5,832 zero317 nonfinite, max finite1.75e16. Rational raw317 nonfinite. Normalized ratio plus rationalized Cardano and linear guard A<1e−7 zero failures max2.606e−7, guard3089. Ordinary normalized Newton from y=1:3 iterations28 failures max1.732e−5;4 iterations zero failures max1.692e−7. s=min(f/b,cbrt(f/a)), A=(s/cbrt(f/a))³,B=s/(f/b), solve Ay³+By=1. Cardano u=cbrt(q/2+sqrt((q/2)²+p³/27)),v=p/(3u), root=q/(u²+uv+v²),p=B/A,q=1/A; ordinary Newton y−(Ay³+By−1)/(3Ay²+B). HOLD actual source audited positive scalar cubic only, prefer standard normalized Newton; no signed/multivariate, no measured timing/GPU/proof claim.
