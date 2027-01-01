# Google P2 round 47 — analytic affine positive-part filtering (HOLD)

32 new canonical IDs, zero overlap, 4537/11003; sorted canonical ID+LF FNV1a64 0c38d0a1ff26119d, 27770 selected module lines. Source passage screen, not proof verification. Smoothing L304–313 and L562–575 motivate ordinary analytic 2D pixel-box integration of max(0,c+au+bv), u,v∈[-1,1]. A=max(|a|,|b|), B=min, m=|c|, U=A+B−m. Mean=max(c,0)+(0 when U≤0; U³/(24AB) when 0<U≤2B; ((A−m)²+B²/3)/(4A) otherwise). B=0 use central branch, A=0 point. 

8192 F32 regimes LCG184901, A=10^(−4+4r), B=A*10^(−8+8r), c=(r−.5)3(A+B). Ordinary baseline RMS divided by A+B: midpoint .08845, 4/16/64 supersamples .02183/.005334/.001349, variance-matched 1D box .000850, fwidth total-width1D .010762; naive cubic difference .24565; stable F32 .00000001065 worst5.38e−8, no >1e−5 vs naive3843. Stronger nonlinear normal-gradient Lambert 2048 footprints n=normalize(x0+axu+bxv,y0+ayu+byv,1), x0/y0[-1,1], slope scale10^(−3+2.7U), vectors independent uniform components, center light dot ±scale and random tangent, seed182005; reference64×64. RMS point/affine/4/16/64 taps/variance1D: small<.02 (982) .00047949/.00000374/.00010663/.00002374/.00000548/.00002379; mid .02–.12 (550) .003919/.00021572/.000801/.00018086/.00004305/.00029995; high≥.12 (516) .014906/.003927/.003179/.00072257/.00017116/.003834. Tiny curvature only, likely barely visible; refuse high curvature. No actual shader/GPU/visual/timing, no specular/occlusion. Ordinary analytic filtering known. HOLD.

Exact receipts (canonical ID, filename, blob SHA, selected argument lines):
2604.18533 Contraction.lean f1ab04b5e3b79884c76ff65ce11304875f402548 L684–693
2604.17686 SteadyState.lean b5c6dfa21eb30b1e3d218145b1a030479202c3c8 L839–847
2604.15416 StochasticSign.lean ef83662f289998f1081e75e19295dbc449bfa0c1 L729–738
2604.14798 KickedTopEquivalence.lean 785292ce10e222d70f8bf9709496a89626463a25 L1005–1014
2604.05913 SensitivityWeighting.lean 0ddbcf7f9685fd96f7ce571d85d4fc2f4e355022 L933–942
2604.00871 ToPhaseLogistic.lean fcd491b60205b94e595fabbf0669c75a575671b0 L1015–1024
2604.00226 Smoothing.lean d3938744e10516fa0fdca54de85aec61423a55b3 L304–313,562–575
2603.19465 MonotonicAscent.lean 8b2a03898d8192079f3f766f7cfaa2e681171161 L485–494
2603.18903 IsingKawasaki.lean 19c4a908dc8cb4aeec2a387d9c7522afe7054f10 L831–835
2603.17727 GraphCurvature.lean c1f2dbc2545bcbb103baef1efccb8b31b50fec55 L1206–1215
2603.16304 Abelian.lean f54ce60a68478188b26a7a0f7a8e0e70ae9a7996 L553–562
2607.17495 PhaseRetrieval.lean bf9a48b6ebb5eb08b994ad2a4ed33a302361c04b L177–186
2607.15949 GaussianBehaviors.lean cc3a0914c0374824d5da10cc3f283aee97decad8 L1430–1439
2607.12623 Properties.lean 477f5be8916d6b1df0f68bb98297fb80e9ee8a23 L1252–1261
2607.11460 GradientEstimatorVariance.lean f9ccdb790dfc4230104411aa8779c8c15dc8998c L894–903
2607.10119 PathVariance.lean 4bc7814dc85fe999af613104a1e08da9769683e6 L127–136
2607.08566 PatternMatching.lean b9f2255628edbb04ab412f686eb840609ea89750 L1031–1040
2607.02683 BetaBinomialMixtures.lean aff4931ca7bbe753af8941df3d90524a24d6e807 L785–790
2607.01215 Model.lean 73350fb69d40207231fbb27fc3fe6d0abcb1e480 L805–809
2606.27260 MatrixCalculus.lean b780606d2233e4a4d8d04113ce6d61e82b78d458 L640–647
2606.26077 BregmanComposite.lean d98b4231be18e3d077e95d2bfc766ce7fffac165 L1299–1308
2606.24880 CesaroJordan.lean bc24eacdc5337b3c75c3292d89eca0cc7286b0e4 L337–346
2606.23162 RAMSort.lean ae0c527004b3007ff55b6cebcc0b3752199cec97 L1166–1175
2606.18807 AnalyticBounds.lean 194141c5f561425851f29cbfbdac6fd7eaee091e L1074–1081
2606.08161 NormalizedLaplacianLoss.lean 77508bccc1929e5c077fec6eb741825c157d4d11 L363–372
2606.06756 Trajectories.lean c9ce83ebc0d435497feff0e635d47a912459a5f3 L780–789
2606.06157 SpectralComparison.lean 076e1d050103566d1bd85b77f1f09e34cf9f442f L305–314
2606.00539 BudgetAndMemory.lean 721af49bad32c14d6ed0a3c3f96b492e3c79b73a L573–582
2605.29635 MoreauWeakConvex.lean d3edde9adece3b3c0ec6123e097f5d944cf7c753 L651–655
2609.12992 SchurComplement.lean 47ee91c345235d2210e75d0365adfff0d02ed8f0 L852–861
2608.15086 RadialFourier.lean 427e6397cf4d0e8a792f675175ef43a95795dc4f L1464–1473
2608.09565 QuadraticStreaming.lean 018d4589654d8b9c967bcbc68eecfe77f614b884 L748–757
