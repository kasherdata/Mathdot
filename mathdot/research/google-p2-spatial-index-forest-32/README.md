# Google P2: logarithmic spatial-index forest (round39)
32 distinct canonical members,28924 primary lines, selected passages only; cumulative4281/11003 fingerprint43dfdd22cef93c61 sorted ID+LF FNV1a64. All google-deepmind/formal-papers-2026@f9d1bd914e884d4f49573abc7aa3f2ba82fec413, paths arxiv/ID/Papers/arxiv_ID_underscore/module:
- 2607.22764 LogKdTree.lean a7bd1b4ce0d8f77ad9ee286d23667bd8417719af L608–620,661–700
- 2608.19538 PBSAlgorithm.lean a0bceececa5190ff24f593501632ca2c298fa82f L908–918
- 2605.28333 Rebalancing.lean fdcbfe2ee4fe9358523248f3106ec2c57b4f3572 L656–666
- 2609.12125 CoreReduction.lean cd2557ee64cc8cb84f35aa6766973e7cb3138c47 L1102–1109
- 2606.05045 FeedbackLinearization.lean 14f5eed67578cc4df30b7d4ef0070481c88be4d6 L448–458
- 2606.04946 MatroidConsistency.lean 32ad7d3b52d4d9bc97e66f8396d74e6d77eb5a6d L1004–1014
- 2608.08344 Landscapes.lean 0ee7268e4bf9257cd1e85690d5102563f72e8199 L636–646
- 2608.27263 PathContraction.lean 9bba5cbfab55098e90d530c83d47868529671ca8 L1396–1410
- 2607.26489 StringAveraging.lean 76c2523fc5ede71db7d0edbcfe822876820803eb L1385–1397
- 2607.25223 PeriodicAveraging.lean ea9e64de1f7a0be2a7013140e80a034493b90730 L590–602
- 2609.33206 JacobianConditioning.lean b3918dcd985e6af2004a27c57e0acb33db76e0d5 L660–671
- 2609.19079 TangentSpace.lean 783d00dfda29d27f3153168bf12221261ec436a9 L386–395
- 2609.20316 DualityGap.lean b92317b7d6c3450ab7aa49af2753a530786bc59d L480–495
- 2609.23279 Counterexample.lean c96840f99a218b2ce9602350ecb0ee7e55f93a53 L741–751
- 2609.22058 UniqueEquilibrium.lean 4f2ffc459eab99ea176737c1adb16c012708def7 L1297–1307
- 2610.06739 DefectHierarchy.lean aacee7cf7dde6e5a7efdf4cc544e981851404bce L928–938
- 2610.06066 TransportContraction.lean e1d7b2ed799f1c0f6f22e99ef6f4dfe07cf8baae L280–302
- 2610.02199 Selector.lean 0dc1811e78f3218aaedf592f58505690a27230ae L743–753
- 2610.00657 Extinction.lean 9b3a070123d862d77e8633ac21c6510b062431fe L234–244
- 2609.39269 TimeExpandedGraph.lean feb33f39c4ed89624450546c5ddbc05d44b11e6c L1291–1301
- 2609.35631 PointwiseFailure.lean a7490dbd5c8f4d2efd52fd944f54545ed431af5c L882–898
- 2608.18288 GapKernels.lean ac33350b29a280f41410d31f5e4acc608888eb2d L1221–1231
- 2608.28313 ApproxMinCut.lean 3a16ca26d815fd1fc367d01dba5e7208431587a9 L1020–1030
- 2608.29418 CanonicalSlots.lean 3af31703f5e141dc26d786d4da89f2702cdea0a1 L74–84
- 2607.27159 TrimmedConv.lean 1afb1da8cb139ee37a23e1a8868529f5b231c935 L599–610
- 2610.09565 DynamicColoring.lean 3de1df3b97d248c5e25b5229044e08d35ac11201 L971–981
- 2609.30354 ConnectedDomination.lean 5cb47edb2a9ec821359d5f092be3113996bdf55f L119–129
- 2609.13074 WanderingFootprint.lean 6b7f4ec620b9faa18d4e32a7d6c2c954135f1892 L658–668
- 2609.05368 CycleTorusSpectra.lean d6c8d52275295582227c85337f714b0d5ac47cde L504–514
- 2607.24595 DiscreteBounds.lean 2046b32d82e923d55877ac9faa961138dbea4ff7 L1374–1388
- 2611.20957 SpectralBounds.lean b9a82661eefa88688a5c168270d2df55c9ae2a63 L1000–1013
- 2609.23751 OptimalityAndEnvelope.lean ae137e88b19fbe67b11998306ca9e94b770bb765 L548–558

2607.22764 active static tree bound log₂(total)+3 under hypotheses. Simplified insertion-only binary merge forest (not source deletion implementation), 3 streams8192 inserts each, radius queries every8 (3072), radius cycles .02/.06/.12 uniform/x-ordered/8 clusters. Seed987123 LCG1664525/1013904223; cluster p=center+(R−.5)*.08, half queries near clusters±.05. Brute exact vs forest, ordinary dynamic kd rebalance child>75% n≥16, hashed grids .02/.04/.06/.12, optional crowded-bucket kd >32. 0 mismatches. Forest query nodes115044/62755/196234 vs ordinary65070/49208/176158; rebuilt tuple389119 each vs20565/250682/17139, dynamic insert paths100200/109117/99816. Grid .06 probes53429/53476/53341, distances38921/38427/224763, AABB reject28000/27456/214944. .02 clustered167321 tests but875690 probes. .06 bucket hybrid sparse unchanged, cluster157478 distances,150303 kd visits,53341 probes,16182 build tuples. Ordinary dynamic kd/grid stronger; only clustered hybrid profiling HOLD, no measured performance, deletion/motion/real asset or proof claim.
