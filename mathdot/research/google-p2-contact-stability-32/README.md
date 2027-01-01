# Google P2: further 32 geometry, contact and numerical source screens

Proposed canonical intake 3449 / 11003, from 3417. No overlap reported by the source lane, sorted newline-delimited ID fingerprint FNV1a64 ed42f572f8e1bc65. 30,896 primary Lean source lines retrieved plus 1,249 supporting; inspected selected arguments, not proof verification. No PC, renderer/engine tests, or measured gains. Source repos google-deepmind/formal-papers-2026 pinned f9d1bd914e884d4f49573abc7aa3f2ba82fec413 and formal-papers-2025 pinned 2b76adaaed316373e74e4d8467083fc1f8d8b6c7. Paths arxiv/ID/Papers/arxiv_ID_with_underscore/module, repo year from ID prefix.

Strongest: 2512.02989 well-balanced two-canal hydrostatic reconstruction, exactly preserves state h+z constant and q=0 under stated conditions. Strict CFL<1 plus wave speeds >= |u|+sqrt(gh) for recurring dry-cell invariant. Source counterexample: ordinary non-well-balanced scheme with unit CFL leaves dry cell q=-1/16 at first step, then adjacent h=-1/96 at second step despite positive-cell wave-speed guard. Strong ordinary method is hydrostatic reconstruction/HLL positivity-preserving finite volume. RETAIN explicit counterexample for future canal QA, HOLD new implementation. Approximate projection errors depend on exact squared-distance certificate; no arbitrary mesh guarantee. Unitary rational exp, mesh contact and membrane references likewise ordinary first. No engine changes.

|ID|module|blob SHA1|selected lines|disposition|
|---|---|---|---|---|
|2605.25413|ErrorPropagation.lean|a520e514b43763e9fe149abcf0507c36f819b4ea|113–166|stable time integration|
|2605.09211|ErrorBounds.lean|770c17d1572540d7a4f26b60ac70f2c77216b816|339–380|QR/SVD residual|
|2603.28352|Classification.lean|9bc5da3653379dc3ca406bdedf63a7f106138108|825–845|Sturm/bracket|
|2603.17143|Laplace1DAcceleration.lean|62371b7bade2daec84d484a21886b650515d264b|584–615|scalar restricted Anderson|
|2608.04781|ChordCriterion.lean|bae1a4ecc55ce2ceb7cf73cfb96767490ccacceb|640–664,768–818|sign-definite traction|
|2504.14308|LCPErrorBound.lean|538ab95311674f030bec7b340492ff56664ffa12|565–605,1153–1180|special B1 matrices only|
|2504.10062|ErrorSandwich.lean|7e5a50d0a698d8bbd8d8655156476f29d327792c|595–667|ordinary Padé/Cayley|
|2509.19888|ADMMSubproblems.lean|3d75fdc1f30bdc0f91367d9c517c57c7e1469e95|179–223,1024–1066|offline ADMM/SIMP|
|2508.19306|Recreate.lean|6dc8655bea83cf8ab89d9b5c5faa50241afca28e|70–102,130–170|MaxRects|
|2508.06981|WhitneyComplex.lean|3e07cb1d422736d49ec825033d6a1b802cfa86c7|65–115,1244–1284|ordinary FE exterior calculus|
|2508.02392|IntersectionLemmas.lean|295cb09f58f2ffaa7e7a794fdc52a2625c72ccb1|1038–1109|robust predicates and BVH|
|2507.13836|InextensibleRod.lean|cf3bf87833256db91194b9902665f068696a1e09|116–220|discrete elastic rods|
|2503.04024|VariationalPG.lean|7bade686c650c51a33da4490203780a2436cc684|1403–1441|exact adjoint assumption|
|2501.04781|ApproxProjection.lean|429912f0f3f3cea20cacb96935bc903d0b277d02|551–585,648–676|sqrt epsilon proximity; ordinary BVH|
|2512.02989|WellBalanced.lean|672eec3a54ad3fcf80ef22acd462098564d420fe|246–273,326–420|hydrostatic reconstruction|
|2511.12855|ProjectorSchemes.lean|68a1cd5aeb8e63bf37ba77346e6cd9d2db26134c|1396–1424|cached QR/SVD|
|2511.11874|ErrorAnalysis.lean|53c07ac022a030bfcaf88ca8739380cfc65d7229|414–505|restricted channels|
|2511.10452|SimplifiedFlows.lean|821329e5acbb585e9850365b55a7315d9848591d|726–766,842–865|positive viscosity|
|2511.03353|PeriodicEnergy.lean|cb1fe42dfa548aa70c84456b2245a55b2f65c8aa|1224–1263|ordinary blue-noise|
|2510.25949|MaxwellEllipse.lean|b5322375cd6cc569976b9f4602d636a68455c8bb|611–655|IFS culling|
|2510.08134|CentralScheme.lean|ed17b05c13457dfd84de4e72cdd738d18690c622|78–133,989–1031|TVD/IMEX|
|2510.03510|RationalProny.lean|d9d5b1dfe3a3c43e6307a2961d8088ae96ccdc63|135–174,984–1010|IIR/modal fit|
|2510.03505|BedVariation.lean|01dd38fcde1c7e2de96fd767bf1a3dfd607010c4|64–113|terrain finite differences|
|2602.24076|SphericalPotentials.lean|7e3787c48b37c2e8cb9cbf4aa860699a7478cf68|62–75,196–216,299–318|r^-6 sphere integral microscopic|
|2602.18248|TaylorSeparability.lean|4a498c0a0f844cade995ff600beac761e53eb23c|137–163,236–281|FMM/HSS|
|2602.05124|ErrorComplexity.lean|60425828ca7003b4ef36a451133ca4cf5e6b77da|154–188|fast marching|
|2601.20978|CharacteristicLoss.lean|6f10e1faf7571ba4c4abc2946e58b66bbe0692f4|140–167,719–751|semi-Lagrangian|
|2601.07760|Kernels.lean|41c29f2a74a2fe4d4cf82b5d9a6ecd679678fb59|641–703|ordinary RBF|
|2601.01405|RangeQuery.lean|b570f03d2a03f4608c565e3ff1b92b6ab4a817e6|619–670|spatial index SIMD|
|2607.10070|EuclideanEquilibrium.lean|f2f710a878c978c27e1676ffe86aba2d07053864|804–837,872–925|degenerate matching only|
|2609.26435|BlockTriangular.lean|a29532688c046c767aa76f8d0d6706e2eaa18fad|563–599|restricted Markov recovery|
|2609.24623|TilingProperties.lean|012bb0ea24ceea143a69be75e60f8f6a39cd6162|109–180,568–596|Wang/procedural tiling|

Support 2512.02989 SchemePositivity.lean blob5f8adef8e5d8bef19766e26d63d16352c6b88a50, L994–1049 and1161–1249; not extra ID. Failed retrieval 2510.22696 excluded. All 32 source-only HOLD.
