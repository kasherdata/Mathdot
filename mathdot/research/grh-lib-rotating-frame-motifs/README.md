# GRH round 47 — ordered rotating-frame transforms (HOLD)

lsernau/grh-lean@72fead102f663d5c7a407964a13dc0cf9d977207, 8 distinct selected Lib modules, 1982 returned lines, total390/495. Not proof verification. Ordered twisted norm motivates product of Q^i D Q^-i=(D Q)^n Q^-n for invertible noncommutative transforms. Ordinary analytic rigid transform/pivot and sin half-angle geometric sum are strong baseline for 2D. 128 seeded cases each n4,64,1024, rotation alpha/beta ±.4 rad, translation ±1m; separate-rounded F32 explicit vs collapsed binary powering vs ignoring Q, compared analytic double complex-affine sum. n1024 RMS explicit .276mm max2.215mm, collapsed .658mm max6.112mm; ignoring Q 102m max962m. n64 17.21µm vs32.22µm. Random-access O(log n) only, all-copy generation O(n); normal double authored placement wins. No native/visual/GPU or physics claim.

Exact relative paths grh/src/Lib:
- GaloisRep/BaseChange/CongruenceLevelMatching.lean d1c799dd6b0d9e2139b7f5573dfd0cab6347dff0 L52–100,136–181
- GaloisRep/BaseChange/Defs.lean 80e4a1c48eed6f51a62ac1a90f4b76d66b064405 L51–53,83–117
- GaloisRep/BaseChange/GlobalRoot.lean 6df4fbfbe2d818d7a3dd00f01d94851faac05343 L54–118,134–250
- GaloisRep/BaseChange/PrimeDegreeTransfer.lean 6562ac0946077ceb1e2eb1fa40b471eb82862d8a L60–99,196–209
- GaloisRep/BaseChange/ShintaniLift.lean c2cba274166782b15801cafda74dfef3f3f3901c L126–169,213–244
- GaloisRep/BaseChange/StepMatchingPairs.lean 9e12118bc587500e849b7df828bdad700fde4b71 L58–147,213–246
- GaloisRep/Hilbert90/TameActions.lean 96617ae3036915a92e36ff2e72ce16d90bf3d5e3 L48–90,124–141
- GaloisRep/Hilbert90/UnitaryGroups.lean f86e31791a1297c0637fc398906ab037c33f6864 L53–104,120–171
