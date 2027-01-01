# Google P2 32: eye motion, Gaussian edge and transform techniques
32 actual distinct source modules, 32,109 primary lines +1,300 supporting; zero overlap with prior3545, proposed3577/11003 (32.51%), sorted-line-ID FNV-1a64 7cfa4ff072fee353. Selected source windows, not proof verification. No engine/GPU work.
The strongest visible transfer is Listing-law eye orientation for ideal head-fixed saccades, 2306.15074: a quaternion geodesic q(t)=exp(tψΩ)a between valid endpoint orientations remains on prescribed Listing hemisphere and maps to a circle of gaze directions. Ordinary quaternion SLERP **with correctly authored endpoints** already matches; generic look-at may miss torsion. QA candidate for close-up animation, not a new renderer, no full vestibular/head-turn/pathology inference. Supporting Saccades.lean blob492006a793d521067807ddcb999cc2ff8e6abda7 L426–460,626–703,977–1015. LoG exact zero DC, DCT-IV midpoint orthogonality, analytic Gaussian products already ordinary filtering; no new benchmark. HOLD.
Source repos google-deepmind/formal-papers-<year>, pins: 2026 f9d1bd914e884d4f49573abc7aa3f2ba82fec413;2025 2b76adaaed316373e74e4d8467083fc1f8d8b6c7;2024 386f845dce130a8604f86e8df99303918c544a9f;2023 b88130070ffb844bc77a5c0ce553e87c8954dea7;2022 3945eb921d3385b07ded8c4eca6bd2645f624f10;2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc;2020 de9e00702beb677229bd1134aabfdf49be910caf;2009 948a0a9e502f2f70d6493f6c5a2176995f72893c. Paths arxiv/<ID>/Papers/arxiv_<ID with underscore>/<module>. ID|module|blob|inspected lines|ordinary baseline.
```
2605.13010|GaussianBridge.lean|16107a40b95a30de0be397766a574f088dd51fbe|473–502|HJB control
2604.27355|SmoothLinearization.lean|790ea1983dec0cab5265c1d996f1faf54e05d42d|1030–1076|Taylor trust region
2604.13483|AimingCounterexample.lean|9c2a384b29ded9a00afc2eb5750e051028e8a2e4|906–941|multistart
2609.14519|TransportationRounding.lean|d5772b32790229e1cd433545ee136e198c4a67c5|893–925|bounded Sinkhorn
2505.15369|ProximalGrowth.lean|8ea7b1d81d3f35c049fce354a31ed1c93f065e09|792–820|augmented Lagrangian
2504.05026|ProjectedRichardson.lean|275d7e6557b138e720a3efb8408f5920dd1c8575|719–753|projected solver
2508.21427|SubcellBlending.lean|fd07ade9f18e3886533051f4a8f5fb6158ddf127|558–582,599–625|bounded limiter
2508.18412|CharacteristicSplitting.lean|667e795ee0ce2ff6565beb42d9bc98a4c60229d4|845–852|CFL
2507.22390|GlobalDescent.lean|ba4d1466f081a81b6fa4e2232b6e107fcbbdc147|1149–1176|Pareto/multistart
2507.18434|StructuredBoundLinearization.lean|1c59bf1c5578805be591c95d22bc871de40f324e|1295–1315|root bracketing
2507.16640|StrongMonotone.lean|b04075398ab2b39c985d96278f9b04d734ccfa04|628–659|proximal splitting
2507.07525|Asymptotics.lean|8919709a1286fe1c8a9691ea27e908033ef2c9f9|1342–1364|telegraph density
2502.19746|Rigidity.lean|eae9808d48caa087a84964bbbc3952b691caaa4b|555–573|no practical compression
2501.08757|AmplificationBounds.lean|f3c90a2ba33f8ef4fd9bc4cb0242390caafa8934|1301–1340|eigenmode
2510.10080|QuotientMetric.lean|dc3545f13235c149fbb7d5fce8c9bfa3cbe3b4f8|782–794|distance collapse witness
2510.03072|UpperBounds.lean|f5a7d1276c3adac42af8199d9a1d11c9161d8274|1308–1342|robust optimizer
2501.01854|HomogeneousPolynomials.lean|bd3edfdbfeac4b027b0f9c6377dd641131701911|1421–1463|convexity certificate
2412.06005|GaussImage.lean|613d29195d9d8189b958c7ee342f4eb9cdc25777|405–425|normal distribution filtering
2412.02020|CostStability.lean|4834dcef6edc6c40d0aaf29e8890f25a5f53d528|1371–1404|Hausdorff
2412.01022|TopologicalProperties.lean|1e4d22918d4528b0373571f18c7f9db60b2a60d2|628–640|no generic visibility
2404.02635|LocalConvergenceRate.lean|32b955b6f762390c96bcad4f8b4f42ee0ba628b5|985–1019|Newton
2403.14398|SubproblemSolver.lean|027d3fc33634cf36f08af5bc0ba21a48fcae57d0|855–886|proximal solver
2403.02433|BranchedTransport.lean|d695cfaa2e64115e80e8d237134f7fe1dc8820d8|1459–1480|1D mixing bound
2408.01071|CoordinateTheorem.lean|1d6101532272b1db08dcc211ce60857d6d5c6611|667–711|2D tangent predicates
2306.15074|HopfListing.lean|7563cbf33f26fee9335e8b60f9c155112c9a67ce|1268–1300,1334–1347|Listing endpoints+SLERP
2603.09735|Optimality.lean|e547f357d612fc46345e29514b720d8b96d5bf42|1440–1474|Wiener filter
2602.18329|GaussianKernels.lean|e8e9f954e4f7bf0f81c637637d9ca9745999330c|698–760|LoG
2210.14129|DiscreteTransforms.lean|2ab76f9cd17624aaa326d54e87827cd8b9a10832|578–647|DCT-IV
2208.12578|TypeIForms.lean|1e4018703fe9096dc7b8870bffcd66558086875a|575–608|Lorentzian geometry not Euclidean shading
2101.06429|OrderComplexEuler.lean|01be533585243e7ea09e3e4d409dc75cd5ec5175|487–520|topology
2012.06797|DiscreteShadowing.lean|5f25349b89b7588b7eb967f67de97669d0e3c7a6|1069–1100|stability analysis
0905.2181|StateSpaceAndGaussianFusion.lean|2c7ee534ac507b000d89d1011a94e8be2b3b06cd|1325–1362,1376–1408|Gaussian filtering
```
