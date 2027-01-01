# GLn r48 — paired shadow prototype compression (REJECT)
Pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 distinct selected modules, 1273 lines, canonical4252 unchanged. FiniteRankKernel L57–62, Frames L35–48 suggest convex paired mask prototypes. Calculated static shadow visibility with changing aperture weights: 4 synthetic64² receiver scenes (rect/slat/disc/mixed),8² aperture,32 held-out Gaussian aperture weights:16 broad .5–1.2,16 narrow .12–.4;524288 weighted values. Two of64 farthest-point binary mask prototypes,6+6+8bit weight minimizing Hamming squared nearest8,10752B vs exact bitsets32768B. Ordinary equal-memory one-index704 prototypes with10-bit index10752B. Simple exact dictionary211 masks5784B, pair RMS .017216 vs 0; other broad RMS pair .023143/.066998/.074158 vs ordinary .011817/.035350/.040880; narrow pair .060092/.118230/.142389 vs ordinary .029060/.075336/.093119. Ordinary dictionary wins; fixed uniform light ordinary scalar cheaper. No renderer/GPU/visual claim; selected source not proof-verified.
Exact paths relative GaussianModel/FiniteCovers:
ApproximateModules/BlindFiniteForm.lean 4e17c5f57ccc6a4298f7883e5cfe985596b984ec 1–120
ApproximateModules/EigenvalueBound.lean bd16dedf00ff7c0e7db777e39ea58c9f682132a0 1–120
ApproximateModules/ExchangeableArrays.lean 9143da0235ce286723e554505e396d947536e184 1–112
ApproximateModules/ExchangeableArrays/Copies.lean 47cdaff64f5a22c35b053d938782fb7d39bf5cfb 1–97
ApproximateModules/ExchangeableArrays/FiniteRankKernel.lean 5afdf6ff2e683b6c551050dd4025b7915b6fe91a 1–90
ApproximateModules/ExchangeableArrays/Frames.lean 762630a7b35d59eab3f6a40dcf71d3ecd5a05bb6 1–111
ApproximateModules/ExchangeableArrays/InvariantSubspaceLaw.lean 8bcb30395608d8cfbc8ed40880dc308aa800085f 1–32
ApproximateModules/ExchangeableArrays/Vectors.lean 2ec48c681969c19c2bf28b74837c9baa738d1acb 1–111
ApproximateModules/LimitModule.lean 3fd7b2841516e7cbecddc82801f10003cee12017 1–120
ApproximateModules/MarginalPieces.lean d9f2bdb2f88a0351db559b85e360bdc6f145e64f 1–120
ApproximateModules/Marginals.lean 03a493645f6e6650ad2063a067a58293dda5ebae 1–120
ApproximateModules/SubmoduleSpace.lean 05915ada5a72de9a3ad80923b2ed1c463174522d 1–120
