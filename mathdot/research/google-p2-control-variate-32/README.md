# Google P2 next 32 — multifidelity control variates and light sampling
32 distinct actual source works,29,314 lines, proposed3609/11003, zero overlap vs3577, sorted-line ID fingerprint518b5cfb80e34699. Selected windows not proof verification.
Multivariate control variate optimum V-bᵀC^-1b; zero only for centered high-fidelity response in proxy span. Calculated one correlated proxy known mean, paired cost1+c, equal-budget break-even ρ²>c/(1+c); c=.2 requires |ρ|>.408. Proxy mean, independent pilot or equivalent unbiased estimation, occlusion, fit/overhead required. Ordinary control variates and MIS strong; actual lighting correlations unmeasured. Source LinearDecoder enriched time/parameter SVD counterexample error .9 ordinary vs .979–.981 decoder /1.255–1.265 projected state embedding, no graphic result; extra dimensions don't guarantee improved visual reconstruction. Standard clamped-cosine SH/SH completeness already strong for ordinary low-frequency transport. HOLD.
Public source google-deepmind/formal-papers-2026 @ f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 @ 2b76adaaed316373e74e4d8467083fc1f8d8b6c7; path arxiv/<ID>/Papers/arxiv_<ID with underscore>/<module>. ID|module|blob|lines|ordinary baseline.
```
2605.21922|LineSpacing.lean|cfdeef0fbe56f91e34db71afbfa5bbdc3a4668c3|647–664|stratified samples
2605.14499|Rounding.lean|f6027ac77a74ca3819747ace4a0c581c3bf7f854|974–1005|grid covering
2605.14157|TridiagEigenvalueBounds.lean|1347a7c0f87b141364a73e34dffe2051c989e49e|454–492|block preconditioning
2604.04097|StraightLinePerturb.lean|0954e6d7410f3a13b4d7e939fde1b3aecd9946e8|171–202|robust predicates
2603.22500|SingleTreeQueryTime.lean|e133f3bf1eb33bd9ba313a1a75f9a9d0a0ec009a|1405–1437|BVH
2603.17477|CayleyAndSpectral.lean|001c95e1753a74d8f718e2cfcad6d18e38b76118|1027–1048|A-stable integration
2608.07352|UpperBound.lean|05a2ad4b1b9ac6893df6187451ff52b10a58eea2|860–887|known-site construction
2607.22478|EuclideanForms3D.lean|be0757177c52cac67537192df1de72a334a61172|516–555|tangent vector algebra
2507.00747|BeamPDE.lean|a3216f9d47ade7ad4d10eb76e079cb74f2b0e779|501–538|dimensional checking
2506.19274|HermiteMemory.lean|984d3a180789fb2918dc0f4b167b53a74827e036|791–829|stable convolution
2506.10636|MultiControlVariate.lean|107a212038240d7855635175f41ffa4703c02a24|751–847|multifidelity CV
2506.02337|DiscreteExteriorCalculus.lean|14f887b5b146015e302e39e88347fd9b7a630306|328–356|conservative graph flow
2505.02373|Visibility.lean|10250a5d0acc88110696a0ba919afc38b4dae13f|1212–1241|horizon/BVH
2505.00944|WebbSimplexSlicing.lean|aebb31e22654aa22cb0a6eb88942e3305769c431|390–455|tet clip
2504.21329|StraightLine.lean|93b96d765949edf9d39d1179c4420bfd40d81c29|701–728|topology
2509.23249|SubspaceEmbedding.lean|551b473c93d1bc31fd032d5ae9e5f3b2a37f1ce6|643–673|PCA interpolation
2508.17323|ModalOperators.lean|fac050e8c182f041a69b4575c11686a14a6f9982|73–90,435–488|SH
2507.22007|InjectiveRounding.lean|913753026983a72eb39be841f0520e66ab5e84f7|615–646|quantization collision handling
2507.06477|Geometry.lean|0e8358fd272719a9285c58f6922651f3a9160a8e|1004–1025|polyline planning
2507.04170|SurfaceGraph.lean|ff49515d12a74a63722f1ff6f005603ae938a5c4|1102–1132|voxel flood fill
2503.12295|FftConvolution.lean|791831d8725af344c266a3b2b87743b492b21f72|115–135|FFT
2503.02599|LensCharacterization.lean|32d1bed20996f1ff1ee83a3bc7211bce6d3426db|986–1010|analytic lens
2502.17704|ConeFiltration.lean|6856ee6b60f41399d2164185332c781785cd93ba|1367–1398|persistent homology
2501.13522|Harmonics.lean|e76d4b447fabde1292417b922414dcc72736e2a0|889–922|SH
2501.09845|Optimality.lean|417bb62706bcd7faf723b6087d7192bda78c1039|1080–1104|regularized reconstruction
2501.03853|LinearDecoder.lean|5bceb0cd4a20a0b6f61df9da3f69da1fcfcbfbbc|1394–1435|rank-one SVD
2512.07839|Construction.lean|910bda340f6d8afd24c445a4a5c5af7c36b9e4dc|557–583|procedural motif
2511.13298|PerpBisectorConics.lean|eb5f1393228acf677e270a9bf5b7beaf144df127|1248–1280|conic geometry
2511.04238|BoxMorse.lean|b82e442a768c8940cda73b7aeafb595b3041d541|1298–1309|cubical topology
2510.22696|MainTheorem.lean|6e19494323af101703b43b62e58e1c56ad765cf6|733–777|Hausdorff/Chamfer
2510.17657|GodunovScheme.lean|e327b895ce5cb2046cd051d8288f7ff718d1037d|629–677|conservative crowd fields
2607.19754|PlaneTightening.lean|628b2fcf84388b00b8719d74a6655e578554a498|1333–1362|support queries
```
